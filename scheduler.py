"""Lịch gửi mới: kho đề lớn theo chương trình, đóng ZIP theo môn, gửi từng cái.

Mỗi chu kỳ (mặc định 2 giờ):
1. Xác định học kỳ + loại đề từ ngày hiện tại (hoặc biến môi trường ghi đè).
2. Gom kho đề: ngân hàng local + kho chương trình lớp 7 (tham số hoá,
   sinh hàng trăm biến thể mới) + nguồn ngoài nếu bật.
3. Chọn đề mới chưa gửi theo từng môn (cân bằng độ khó), đóng 1 ZIP/môn.
4. (Tuỳ chọn) Tải ZIP lên Google Drive một thư mục duy nhất.
5. Gửi TỪNG ZIP vào nhóm kèm chú thích; nếu có Drive thì kèm link xem trực tiếp.
"""
import os
from collections import Counter
from datetime import datetime
from pathlib import Path

from config import (
    BATCH_SIZE, DATABASE_PATH, DIFFICULTIES, ENABLE_OPEN_SOURCES,
    FONT_PATH, OUTPUT_DIR, QUESTION_BANK, SUBJECT_PLAN,
)
from database import Database
from duplicate_checker import fingerprint
from packager import make_subject_zip
from question_engine import SUBJECTS, build_sets, load_bank


def current_term(now=None):
    """Suy ra học kỳ + loại đề theo ngày. Ghi đè bằng EXAM_MODE nếu muốn.

    EXAM_MODE hợp lệ: auto | on_tap | giuaky_hk1 | cuoiky_hk1 | giuaky_hk2 | cuoiky_hk2
    Lịch năm học VN (gần đúng):
      - Tháng 9-11: HK1 ôn tập/giữa kỳ (t10-11: giuaky_hk1)
      - Tháng 12-1: cuoiky_hk1
      - Tháng 2-4: HK2 ôn tập/giữa kỳ (t3-4: giuaky_hk2)
      - Tháng 5-6: cuoiky_hk2
      - Tháng 7-8: ôn tập HK1 (nghỉ hè ôn lại)
    """
    mode = os.getenv("EXAM_MODE", "auto").strip().lower()
    mapping = {
        "giuaky_hk1": ("HK1", "giuaky"), "cuoiky_hk1": ("HK1", "cuoiky"),
        "giuaky_hk2": ("HK2", "giuaky"), "cuoiky_hk2": ("HK2", "cuoiky"),
        "on_tap": ("HK1", "on_tap"),
    }
    if mode in mapping:
        return mapping[mode]
    now = now or datetime.now()
    m = now.month
    if m in (10, 11):
        return "HK1", "giuaky"
    if m in (12, 1):
        return "HK1", "cuoiky"
    if m in (3, 4):
        return "HK2", "giuaky"
    if m in (5, 6):
        return "HK2", "cuoiky"
    if m in (2, 7, 8):
        return "HK1", "on_tap"
    return "HK1", "on_tap"  # tháng 9


def _count_usable(bank, db, semester, exam_type):
    counts = Counter()
    seen = set()
    for item in bank:
        if not all(item.get(k) for k in ("subject", "difficulty", "question", "answer")):
            continue
        if item["subject"] not in SUBJECTS:
            continue
        if item.get("semester", "HK1") != semester or item.get("exam_type", "on_tap") != exam_type:
            continue
        fp = fingerprint(item)
        if fp in seen or db.seen(fp):
            continue
        seen.add(fp)
        counts[item["subject"]] += 1
    return counts


def gather_bank(db, semester, exam_type):
    """Gom kho đề lớn: local + chương trình lớp 7 + nguồn ngoài (nếu bật)."""
    try:
        bank = load_bank(QUESTION_BANK)
    except FileNotFoundError:
        bank = []
    print(f"[gather] Ngân hàng local: {len(bank)} câu", flush=True)

    if ENABLE_OPEN_SOURCES:
        try:
            from question_sources import collect_external_questions, save_pool_cache
            external = collect_external_questions()
            save_pool_cache(external)
            bank = bank + external
            print(f"[gather] Sau khi lấy từ các nguồn API mở: {len(bank)} câu", flush=True)
        except Exception as exc:
            print(f"[gather] Lỗi khi lấy nguồn ngoài (vẫn chạy tiếp): {exc}", flush=True)

    # Kho đề chương trình: sinh đủ lớn để luôn có đề mới cho đợt hiện tại.
    # Số lượng tính theo nhu cầu: mỗi môn cần tối đa per_subject câu mới.
    from curriculum_bank import generate_pool
    per_subject = max(5, BATCH_SIZE // max(1, len(SUBJECTS)) + 2)
    pool = generate_pool(SUBJECTS, DIFFICULTIES, semester, exam_type,
                         per_subject=max(120, per_subject * 12))
    bank = bank + pool
    counts = _count_usable(bank, db, semester, exam_type)
    print(f"[gather] Kho chương trình {semester}/{exam_type}: tổng {len(bank)} câu; "
          f"đề mới theo môn: {dict(counts)}", flush=True)
    return bank


def run_cycle():
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    semester, exam_type = current_term()
    exam_label = {"on_tap": "Ôn tập", "giuaky": "Giữa kỳ", "cuoiky": "Cuối kỳ"}[exam_type]
    term_label = "Học kỳ 1" if semester == "HK1" else "Học kỳ 2"
    print(f"[cycle] Đợt gửi: {exam_label} {term_label} ({semester}/{exam_type})", flush=True)

    db = Database(DATABASE_PATH)
    sent_files = []
    try:
        bank = gather_bank(db, semester, exam_type)
        per_subject = max(5, BATCH_SIZE // len(SUBJECTS))
        # phân bổ theo SUBJECT_PLAN nếu có (tổng = BATCH_SIZE), chia đều cho 8 môn
        plan = {}
        base = BATCH_SIZE // len(SUBJECTS)
        for s in SUBJECTS:
            plan[s] = base
        # bù phần lẻ vào các môn đầu
        for s in SUBJECTS[: BATCH_SIZE - base * len(SUBJECTS)]:
            plan[s] += 1

        chosen_by_subject = build_sets(bank, db, SUBJECTS, semester, exam_type,
                                       per_subject=per_subject, difficulties=DIFFICULTIES)
        # nếu môn nào thiếu (hiếm khi xảy ra vì kho chương trình sinh dư), ghi log
        for subject in SUBJECTS:
            need = plan[subject]
            got = len(chosen_by_subject.get(subject, []))
            if got < need:
                print(f"[cycle] Môn {subject}: cần {need}, kho mới có {got} (sẽ gửi từng đó)", flush=True)

        from zalo_api import ZaloBot
        from config import ZALO_BOT_TOKEN, ZALO_GROUP_CHAT_ID
        zalo = ZaloBot(ZALO_BOT_TOKEN, ZALO_GROUP_CHAT_ID)

        import google_drive
        drive_on = google_drive.drive_enabled()
        folder_link = google_drive.folder_link() if drive_on else ""

        total_sent_items = 0
        for subject in SUBJECTS:
            items = chosen_by_subject.get(subject, [])
            if not items:
                continue
            zip_path = make_subject_zip(subject, semester, items, OUTPUT_DIR, FONT_PATH)
            size_mb = Path(zip_path).stat().st_size / (1024 * 1024)
            if size_mb > 50:
                raise RuntimeError(f"ZIP {subject} {size_mb:.2f} MB vượt giới hạn 50MB.")
            caption = (
                f"📚 {subject.upper()} — {exam_label} {term_label} (lớp 7)\n"
                f"Gồm {len(items)} bộ đề + file đáp án riêng trong ZIP.\n"
                f"Nguồn: Kho đề Zalo Study Bot"
            )
            drive_link = google_drive.upload_file(zip_path) if drive_on else None
            if drive_link:
                caption += f"\n🔗 Xem/tải trên Google Drive: {drive_link}"
            zalo.send_file(zip_path, caption)
            db.mark_sent(items, started)
            total_sent_items += len(items)
            sent_files.append(zip_path)
            print(f"[cycle] Đã gửi ZIP {subject}: {len(items)} bộ ({zip_path})", flush=True)

        if drive_on and folder_link:
            try:
                zalo.send_text(
                    f"🗂️ Toàn bộ kho đề {exam_label} {term_label} lớp 7 được lưu tại Google Drive:\n{folder_link}\n"
                    "Mở link để xem trực tiếp hoặc tải về từng môn.")
            except Exception as exc:
                print(f"[cycle] Gửi link thư mục Drive lỗi (bỏ qua): {exc}", flush=True)

        db.log_run(started, ";".join(sent_files), "success",
                   f"{exam_label} {term_label}: {total_sent_items} bộ đề, {len(sent_files)} ZIP")
        print(f"[{started}] Đã gửi {len(sent_files)} ZIP ({total_sent_items} bộ đề) {exam_label} {term_label}.", flush=True)
    except Exception as exc:
        db.log_run(started, ";".join(sent_files), "error", repr(exc))
        print(f"[{started}] LỖI: {exc}", flush=True)
        raise

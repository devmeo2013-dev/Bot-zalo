"""Mô hình Drive-only (theo yêu cầu mới):

Mỗi chu kỳ:
1. LẤY ĐỀ TỪ MẠNG (API mở + URL JSON tự thêm) cho đợt học kỳ hiện tại.
   Đề lấy được đồng thời lưu vào KHO DỰ PHÒNG (reserve_pool) để phòng khi
   chu kỳ sau lỗi mạng/API.
2. Nếu mạng không đủ đề cho môn nào: bổ sung từ kho dự phòng đã tải trước.
   (Không dùng đề tự sinh sẵn nữa; kho dự phòng rỗng thì môn đó tạm trống
   và sẽ báo lên nhóm ở bước 5 nếu toàn bộ chu kỳ thất bại.)
3. Đóng 1 ZIP cho MỖI MÔN (nhiều đề cùng môn trong 1 file .zip).
4. Tải ZIP lên GOOGLE DRIVE đúng thư mục: Môn/Học kỳ (tự tạo nếu chưa có).
5. Chỉ BÁO LÊN NHÓM bằng tin nhắn văn bản chứa link Drive của từng môn +
   link thư mục gốc. KHÔNG gửi file trực tiếp vào nhóm nữa.
6. Nếu có lỗi nghiêm trọng (Drive chưa cấu hình, mạng hỏng + kho dự phòng
   trống...): gửi đề dự phòng thay thế nếu còn; nếu không còn gì để gửi
   thì báo lỗi lên nhóm bắt đầu bằng '@all' và ghi log.

Đợt học kỳ tự suy theo tháng (hoặc ép bằng EXAM_MODE):
  10-11 Giữa kỳ HK1 | 12-1 Cuối kỳ HK1 | 3-4 Giữa kỳ HK2 | 5-6 Cuối kỳ HK2
"""
import os
from datetime import datetime
from pathlib import Path

from config import (
    BATCH_SIZE, DATABASE_PATH, DIFFICULTIES, FONT_PATH, OUTPUT_DIR, QUESTION_BANK,
)
from database import Database
from duplicate_checker import fingerprint
from packager import make_subject_zip
from question_engine import SUBJECTS, build_sets, load_bank


def current_term(now=None):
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
    return "HK1", "on_tap"


def _plan_per_subject():
    base = max(1, BATCH_SIZE // len(SUBJECTS))
    plan = {s: base for s in SUBJECTS}
    for s in SUBJECTS[: BATCH_SIZE - base * len(SUBJECTS)]:
        plan[s] += 1
    return plan


def gather_network_bank(db, semester, exam_type):
    """Lấy đề từ mạng + ngân hàng local, lưu bản sao vào kho dự phòng."""
    try:
        bank = load_bank(QUESTION_BANK)
    except FileNotFoundError:
        bank = []
    print(f"[gather] Ngân hàng local: {len(bank)} câu", flush=True)

    network = []
    try:
        from question_sources import collect_network_questions, save_pool_cache
        network = collect_network_questions(semester, exam_type)
        save_pool_cache(network)
    except Exception as exc:
        print(f"[gather] Lỗi khi lấy đề từ mạng (sẽ dùng kho dự phòng): {exc}", flush=True)

    if network:
        try:
            import reserve_pool
            added = reserve_pool.add_items(network)
            print(f"[gather] Đã lưu {added} câu từ mạng vào kho dự phòng "
                  f"(tổng kho: {reserve_pool.size()}).", flush=True)
        except Exception as exc:
            print(f"[gather] Lưu kho dự phòng lỗi (bỏ qua): {exc}", flush=True)

    return bank + network


def _top_up_from_reserve(db, chosen_by_subject, semester, exam_type, plan):
    """Môn nào thiếu đề từ mạng thì lấy thêm từ kho dự phòng đã tải trước."""
    import reserve_pool
    topped = []
    for subject in SUBJECTS:
        need = plan[subject] - len(chosen_by_subject.get(subject, []))
        if need <= 0:
            continue
        exclude = {it["fingerprint"] for items in chosen_by_subject.values() for it in items}
        extra = reserve_pool.take(subject, semester, exam_type, need, exclude)
        for it in extra:
            it["fingerprint"] = fingerprint(it)
            chosen_by_subject.setdefault(subject, []).append(it)
        if extra:
            topped.append(f"{subject}: +{len(extra)} từ kho dự phòng")
    return topped


def run_cycle():
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    semester, exam_type = current_term()
    exam_label = {"on_tap": "Ôn tập", "giuaky": "Giữa kỳ", "cuoiky": "Cuối kỳ"}[exam_type]
    term_label = "Học kỳ 1" if semester == "HK1" else "Học kỳ 2"
    print(f"[cycle] Đợt: {exam_label} {term_label} ({semester}/{exam_type})", flush=True)

    db = Database(DATABASE_PATH)
    uploaded = []  # (subject, zip_path, drive_link, n_items)
    errors = []

    from zalo_api import ZaloBot
    from config import ZALO_BOT_TOKEN, ZALO_GROUP_CHAT_ID
    zalo = ZaloBot(ZALO_BOT_TOKEN, ZALO_GROUP_CHAT_ID)

    try:
        plan = _plan_per_subject()
        bank = gather_network_bank(db, semester, exam_type)
        chosen = build_sets(bank, db, SUBJECTS, semester, exam_type,
                            per_subject=max(plan.values()), difficulties=DIFFICULTIES)
        # cắt đúng số lượng kế hoạch cho từng môn
        for subject in SUBJECTS:
            chosen[subject] = chosen.get(subject, [])[: plan[subject]]

        topped = _top_up_from_reserve(db, chosen, semester, exam_type, plan)
        if topped:
            print("[cycle] Bổ sung dự phòng: " + "; ".join(topped), flush=True)

        import google_drive
        if not google_drive.drive_enabled():
            raise RuntimeError(
                "Google Drive chưa được cấu hình (cần GOOGLE_DRIVE_ENABLED=true, "
                "GOOGLE_DRIVE_FOLDER_ID và GOOGLE_SERVICE_ACCOUNT_JSON trên Render).")

        for subject in SUBJECTS:
            items = chosen.get(subject, [])
            if not items:
                errors.append(f"Môn {subject}: chưa có đề từ mạng và kho dự phòng đang trống")
                continue
            zip_path = make_subject_zip(subject, semester, items, OUTPUT_DIR, FONT_PATH)
            link = google_drive.upload_file(zip_path, subject, semester, exam_type)
            if not link:
                raise RuntimeError(f"Không tải được ZIP môn {subject} lên Google Drive.")
            db.mark_sent(items, started)
            uploaded.append((subject, zip_path, link, len(items)))
            print(f"[cycle] Drive: {subject} -> {link}", flush=True)

        if not uploaded:
            raise RuntimeError("Không môn nào có đề để tải lên Drive trong chu kỳ này.")

        # Báo lên nhóm bằng LINK (không gửi file trực tiếp)
        lines = [
            f"📚 Đề {exam_label} {term_label} lớp 7 — đã cập nhật trên Google Drive",
            "Mỗi môn là 1 file ZIP (gồm nhiều đề + đáp án). Bấm link để xem/tải:",
        ]
        for subject, _zp, link, n in uploaded:
            lines.append(f"• {subject} ({n} đề): {link}")
        root = google_drive.root_folder_link()
        if root:
            lines.append(f"🗂️ Kho đề đầy đủ theo môn/học kỳ: {root}")
        if errors:
            lines.append("⚠️ Lưu ý: " + "; ".join(errors))
        zalo.send_text("\n".join(lines)[:2000])

        db.log_run(started, ";".join(z for _s, z, _l, _n in uploaded), "success",
                   f"{exam_label} {term_label}: {sum(n for *_x, n in uploaded)} đề, {len(uploaded)} ZIP lên Drive")
        print(f"[{started}] Đã tải {len(uploaded)} ZIP lên Drive và báo link vào nhóm.", flush=True)

    except Exception as exc:
        msg = repr(exc)
        print(f"[{started}] LỖI chu kỳ: {exc}", flush=True)
        errors.append(msg)
        # Thử gửi đề DỰ PHÒNG đã tải trước (chỉ khi lỗi không phải do Drive
        # chưa cấu hình thì vẫn tải được lên Drive). Nếu Drive hỏng thì báo @all.
        recovered = _try_reserve_cycle(db, zalo, semester, exam_type, exam_label, term_label, started)
        if not recovered:
            try:
                zalo.send_alert(
                    f"Bot không gửi được đề đợt {exam_label} {term_label} lớp 7.\n"
                    f"Lỗi: {msg}\n"
                    "Vui lòng kiểm tra lại cấu hình Google Drive/mạng trên Render. "
                    "Bot sẽ tự thử lại ở chu kỳ sau.")
            except Exception as alert_exc:
                print(f"[cycle] Gửi tin báo lỗi @all cũng lỗi: {alert_exc}", flush=True)
        db.log_run(started, ";".join(z for _s, z, _l, _n in uploaded), "error", msg)
        raise


def _try_reserve_cycle(db, zalo, semester, exam_type, exam_label, term_label, started):
    """Khi chu kỳ chính lỗi: đóng ZIP từ kho dự phòng và tải lên Drive."""
    try:
        import google_drive
        if not google_drive.drive_enabled():
            return False
        import reserve_pool
        plan = _plan_per_subject()
        sent_any = False
        lines = [
            f"📚 Đề {exam_label} {term_label} lớp 7 (từ kho dự phòng đã tải trước)",
            "Chu kỳ này mạng/Drive gặp sự cố nên bot gửi đề dự phòng:",
        ]
        for subject in SUBJECTS:
            items = reserve_pool.take(subject, semester, exam_type, plan[subject], set())
            # bỏ qua đề đã từng gửi
            items = [it for it in items if not db.seen(fingerprint(it))]
            if not items:
                continue
            for it in items:
                it["fingerprint"] = fingerprint(it)
            zip_path = make_subject_zip(subject, semester, items, OUTPUT_DIR, FONT_PATH)
            link = google_drive.upload_file(zip_path, subject, semester, exam_type)
            if not link:
                continue
            db.mark_sent(items, started)
            lines.append(f"• {subject} ({len(items)} đề): {link}")
            sent_any = True
        if sent_any:
            zalo.send_text("\n".join(lines)[:2000])
            print("[cycle] Đã gửi đề dự phòng thay thế lên Drive.", flush=True)
        return sent_any
    except Exception as exc:
        print(f"[cycle] Gửi đề dự phòng cũng lỗi: {exc}", flush=True)
        return False

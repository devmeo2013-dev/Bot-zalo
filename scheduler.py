from datetime import datetime
from pathlib import Path
from question_engine import load_bank, build_batch
from pdf_generator import create_pdf
from zalo_api import ZaloOA
from database import Database
from config import (
    ZALO_ACCESS_TOKEN, ZALO_USER_ID, SUBJECT_PLAN, DIFFICULTIES,
    BATCH_SIZE, OUTPUT_DIR, DATABASE_PATH, QUESTION_BANK, FONT_PATH,
    ENABLE_OPEN_SOURCES, GENERATE_FALLBACK
)
from duplicate_checker import fingerprint


def _count_usable(bank, db):
    """Đếm số câu mới (chưa gửi) theo từng môn để biết còn thiếu môn nào."""
    from collections import Counter
    seen_fps = set()
    counts = Counter()
    for item in bank:
        if not all(item.get(k) for k in ("subject", "difficulty", "question", "answer")):
            continue
        if item["subject"] not in SUBJECT_PLAN or item["difficulty"] not in DIFFICULTIES:
            continue
        fp = fingerprint(item)
        if fp in seen_fps or db.seen(fp):
            continue
        seen_fps.add(fp)
        counts[item["subject"]] += 1
    return counts


def gather_bank(db):
    """Gom đề từ: ngân hàng local + nhiều nguồn API mở + sinh đề dự phòng."""
    bank = load_bank(QUESTION_BANK)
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

    # Sinh đề tự biên soạn lớp 7 cho các môn còn thiếu (đảm bảo đủ 40 bộ)
    if GENERATE_FALLBACK:
        counts = _count_usable(bank, db)
        from generated_questions import generate_for
        extra = []
        for subject, need in SUBJECT_PLAN.items():
            missing = need - counts.get(subject, 0)
            if missing > 0:
                # sinh dư một ít để bù trùng lặp/chọn lọc
                for d in DIFFICULTIES:
                    extra.extend(generate_for(subject, d, max(1, missing)))
        if extra:
            bank = bank + extra
            print(f"[gather] Đã sinh thêm {len(extra)} câu dự phòng lớp 7. Tổng: {len(bank)} câu", flush=True)
    return bank

def run_cycle():
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    db = Database(DATABASE_PATH)
    pdf_path = None
    try:
        bank = gather_bank(db)
        batch = build_batch(bank, db, SUBJECT_PLAN, DIFFICULTIES, BATCH_SIZE)
        pdf_path = create_pdf(batch, OUTPUT_DIR, FONT_PATH)

        # Zalo OA upload file giới hạn 5 MB theo tài liệu hiện hành.
        size_mb = Path(pdf_path).stat().st_size / (1024 * 1024)
        if size_mb > 5:
            raise RuntimeError(f"PDF {size_mb:.2f} MB vượt giới hạn upload 5 MB của OA.")

        zalo = ZaloOA(ZALO_ACCESS_TOKEN, ZALO_USER_ID)
        file_token = zalo.upload_pdf(pdf_path)
        result = zalo.send_file(
            file_token,
            "📚 ZALO STUDY BOT | 40 BỘ ĐỀ LỚP 7\n"
            "Toán • Văn • Anh • KHTN • Sử & Địa • Tin học • Công nghệ • GDCD\n"
            "Có 4 mức độ: Dễ, Khá, Khó, Siêu khó.\n"
            "📎 Mở tệp PDF đính kèm để làm bài và xem đáp án."
        )
        db.mark_sent(batch, started)
        db.log_run(started, pdf_path, "success", str(result))
        print(f"[{started}] Đã gửi PDF: {pdf_path}")
    except Exception as exc:
        db.log_run(started, pdf_path, "error", repr(exc))
        print(f"[{started}] LỖI: {exc}")
        raise

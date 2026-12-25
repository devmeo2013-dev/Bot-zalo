from datetime import datetime
from pathlib import Path
from question_engine import load_bank, build_batch
from pdf_generator import create_pdf
from zalo_api import ZaloOA
from database import Database
from config import (
    ZALO_ACCESS_TOKEN, ZALO_USER_ID, SUBJECT_PLAN, DIFFICULTIES,
    BATCH_SIZE, OUTPUT_DIR, DATABASE_PATH, QUESTION_BANK, FONT_PATH
)

def run_cycle():
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    db = Database(DATABASE_PATH)
    pdf_path = None
    try:
        bank = load_bank(QUESTION_BANK)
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

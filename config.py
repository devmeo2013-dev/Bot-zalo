import os
from dotenv import load_dotenv

load_dotenv()

# Zalo Bot Platform (bot tạo từ tiện ích Zalo Bot Creator/Manager, KHÔNG phải Zalo OA)
# ZALO_BOT_TOKEN dạng "<số>:<chuỗi bí mật>"; ZALO_GROUP_CHAT_ID là chat_id của nhóm.
ZALO_BOT_TOKEN = os.getenv("ZALO_BOT_TOKEN", "").strip()
ZALO_GROUP_CHAT_ID = os.getenv("ZALO_GROUP_CHAT_ID", "").strip()
# Secret Token của Webhook Zalo Bot Creator/Manager. Giá trị này phải khớp
# hệt với Secret Token đã cấu hình ở phía Zalo. Chỉ lưu trên Render
# Environment, tuyệt đối không commit vào Git hay ghi vào log.
ZALO_WEBHOOK_SECRET_TOKEN = os.getenv("ZALO_WEBHOOK_SECRET_TOKEN", "").strip()
# Tên cũ (để tương thích ngược nếu còn .env cũ): coi ZALO_ACCESS_TOKEN là bot token.
ZALO_ACCESS_TOKEN = ZALO_BOT_TOKEN or os.getenv("ZALO_ACCESS_TOKEN", "").strip()
ZALO_USER_ID = os.getenv("ZALO_USER_ID", "").strip()
INTERVAL_HOURS = int(os.getenv("INTERVAL_HOURS", "2"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "40"))
SEND_ON_START = os.getenv("SEND_ON_START", "false").lower() == "true"
FONT_PATH = os.getenv("FONT_PATH", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "output")
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/bot.sqlite3")
QUESTION_BANK = os.getenv("QUESTION_BANK", "data/questions.json")

# Nguồn lấy đề bên ngoài (API mở). Mặc định TẮT vì các nguồn trivia tiếng Anh
# hay trả 429/lỗi SSL và không bám chương trình lớp 7; nguồn chính là kho đề
# tự biên soạn theo chương trình (curriculum_bank.py). Bật lại bằng
# ENABLE_OPEN_SOURCES=true trên Render nếu muốn bổ sung đề mở rộng.
ENABLE_OPEN_SOURCES = os.getenv("ENABLE_OPEN_SOURCES", "false").lower() == "true"
FETCH_TIMEOUT = int(os.getenv("FETCH_TIMEOUT", "15"))
EXTRA_SOURCE_URLS = os.getenv("EXTRA_SOURCE_URLS", "")
QUIZAPI_KEY = os.getenv("QUIZAPI_KEY", "")
GENERATE_FALLBACK = os.getenv("GENERATE_FALLBACK", "true").lower() == "true"
# Đợt kiểm tra: auto (theo ngày) | on_tap | giuaky_hk1 | cuoiky_hk1 | giuaky_hk2 | cuoiky_hk2
EXAM_MODE = os.getenv("EXAM_MODE", "auto").strip().lower()
# Google Drive (một thư mục duy nhất): bật bằng GOOGLE_DRIVE_ENABLED=true và
# điền GOOGLE_DRIVE_FOLDER_ID. Xem google_drive.py để biết cách lấy ID thư mục.
GOOGLE_DRIVE_ENABLED = os.getenv("GOOGLE_DRIVE_ENABLED", "false").lower() == "true"
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "").strip()

# Số bộ đề trong mỗi chu kỳ. Tổng phải bằng BATCH_SIZE.
SUBJECT_PLAN = {
    "Toán": 8,
    "Ngữ văn": 8,
    "Tiếng Anh": 8,
    "Khoa học tự nhiên": 6,
    "Lịch sử và Địa lý": 4,
    "Tin học": 2,
    "Công nghệ": 2,
    "GDCD": 2,
}

DIFFICULTIES = ["Dễ", "Khá", "Khó", "Siêu khó"]

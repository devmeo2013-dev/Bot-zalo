import os
from dotenv import load_dotenv

load_dotenv()

ZALO_ACCESS_TOKEN = os.getenv("ZALO_ACCESS_TOKEN", "").strip()
ZALO_USER_ID = os.getenv("ZALO_USER_ID", "").strip()
INTERVAL_HOURS = int(os.getenv("INTERVAL_HOURS", "2"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "40"))
SEND_ON_START = os.getenv("SEND_ON_START", "false").lower() == "true"
FONT_PATH = os.getenv("FONT_PATH", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "output")
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/bot.sqlite3")
QUESTION_BANK = os.getenv("QUESTION_BANK", "data/questions.json")

# Nguồn lấy đề bên ngoài (API mở, đã cài sẵn trong question_sources.py)
ENABLE_OPEN_SOURCES = os.getenv("ENABLE_OPEN_SOURCES", "true").lower() == "true"
FETCH_TIMEOUT = int(os.getenv("FETCH_TIMEOUT", "15"))
EXTRA_SOURCE_URLS = os.getenv("EXTRA_SOURCE_URLS", "")
QUIZAPI_KEY = os.getenv("QUIZAPI_KEY", "")
GENERATE_FALLBACK = os.getenv("GENERATE_FALLBACK", "true").lower() == "true"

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

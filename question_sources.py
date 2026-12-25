"""Thu thập câu hỏi trắc nghiệm lớp 7 từ NHIỀU nguồn API mở (đã cài sẵn).

Nguyên tắc bản quyền:
- Chỉ dùng các API công khai cho phép truy cập qua API (Open Trivia DB,
  The Trivia API, JService, QuizAPI khi có key). Mỗi câu đều ghi rõ `source`.
- Không scrape website cần đăng nhập/CAPTCHA, không vượt rào chặn bot.
- Nguồn tự biên soạn theo chương trình GDPT 2018 lớp 7 là nguồn dự phòng
  chính (offline, không vướng bản quyền) để luôn đủ 40 bộ/chu kỳ.

Cấu trúc mỗi câu trả về:
{subject, difficulty, question, options[4], answer, explanation, solution, source}
"""
import html
import json
import os
import random
import time

import requests

# ---------------------------------------------------------------------------
# Cấu hình nguồn (điểm tiện lợi để thêm/bớt nguồn)
# ---------------------------------------------------------------------------
ENABLE_OPEN_SOURCES = os.getenv("ENABLE_OPEN_SOURCES", "true").lower() == "true"
FETCH_TIMEOUT = int(os.getenv("FETCH_TIMEOUT", "15"))
EXTRA_SOURCE_URLS = [u.strip() for u in os.getenv("EXTRA_SOURCE_URLS", "").split(",") if u.strip()]
USER_AGENT = "ZaloStudyBot/2.0 (+https://github.com/devmeo2013-dev/Bot-zalo)"
HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}

# Ánh xạ category của OpenTDB -> môn lớp 7 gần nhất
OPENTDB_CATEGORY_MAP = {
    17: "Khoa học tự nhiên",   # Science & Nature
    18: "Tin học",             # Computers
    19: "Toán",                # Mathematics
    23: "Lịch sử và Địa lý",  # History
    22: "Lịch sử và Địa lý",  # Geography
    10: "Ngữ văn",             # Books
    11: "Ngữ văn",             # Film
    12: "Ngữ văn",             # Music
    9: "Khoa học tự nhiên",   # General Knowledge
    21: "Tin học",             # Sports? -> giữ Tin học nhẹ
    25: "Ngữ văn",             # Art
    27: "Lịch sử và Địa lý",  # Animals
    31: "Ngữ văn",             # Anime
}
# The Trivia API categories -> môn lớp 7
TRIVIA_CATEGORY_MAP = {
    "science": "Khoa học tự nhiên",
    "history": "Lịch sử và Địa lý",
    "geography": "Lịch sử và Địa lý",
    "general_knowledge": "Khoa học tự nhiên",
    "arts_and_literature": "Ngữ văn",
    "film_and_tv": "Ngữ văn",
    "music": "Ngữ văn",
    "society_and_culture": "GDCD",
    "food_and_drink": "Công nghệ",
    "sport_and_leisure": "Lịch sử và Địa lý",
}


def _clean(text):
    return html.unescape(str(text or "")).replace("&quot;", '"').strip()


def _shuffle_options(correct, incorrects):
    options = [_clean(correct)] + [_clean(x) for x in incorrects]
    # Loại trùng/lỗng
    seen, uniq = set(), []
    for o in options:
        k = o.lower()
        if o and k not in seen:
            seen.add(k)
            uniq.append(o)
    random.shuffle(uniq)
    while len(uniq) < 4:
        uniq.append("Không có đáp án nào khác")
    return uniq[:4], uniq


def _answer_text(options, correct):
    correct = _clean(correct)
    for i, o in enumerate(options):
        if o.lower() == correct.lower():
            return f"{chr(65 + i)}. {o}"
    return correct


def _get_json(url, params=None):
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=FETCH_TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception as exc:  # một nguồn lỗi không làm hỏng cả chu kỳ
        print(f"[sources] Bỏ qua nguồn lỗi {url}: {exc}", flush=True)
        return None


# ---------------------------------------------------------------------------
# Nguồn 1: Open Trivia DB (opentdb.com) — API mở, miễn phí, không cần key
# ---------------------------------------------------------------------------
def fetch_opentdb(amount=50):
    out = []
    data = _get_json("https://opentdb.com/api.php", {"amount": amount, "type": "multiple"})
    if not data or data.get("response_code") != 0:
        return out
    name_map = {
        "science": "Khoa học tự nhiên", "nature": "Khoa học tự nhiên",
        "computer": "Tin học", "mathematics": "Toán",
        "history": "Lịch sử và Địa lý", "geography": "Lịch sử và Địa lý",
        "book": "Ngữ văn", "film": "Ngữ văn", "music": "Ngữ văn",
        "art": "Ngữ văn", "animal": "Khoa học tự nhiên",
        "general knowledge": "Khoa học tự nhiên", "sport": "Lịch sử và Địa lý",
        "politic": "GDCD", "celebrit": "Ngữ văn",
    }
    for q in data.get("results", []):
        cat = (q.get("category") or "").lower()
        subject = "Khoa học tự nhiên"
        for key, subj in name_map.items():
            if key in cat:
                subject = subj
                break
        options, uniq = _shuffle_options(q.get("correct_answer"), q.get("incorrect_answers", []))
        out.append({
            "subject": subject,
            "difficulty": {"easy": "Dễ", "medium": "Khá", "hard": "Khó"}.get(q.get("difficulty"), "Khá"),
            "question": _clean(q.get("question")),
            "options": options,
            "answer": _answer_text(options, q.get("correct_answer")),
            "explanation": "",
            "solution": f"Đáp án đúng: {_clean(q.get('correct_answer'))} (nguồn: {_clean(q.get('category'))}).",
            "source": "Open Trivia DB (opentdb.com)",
        })
    return out


def fetch_opentdb_by_category(category_id, subject, difficulty=None, amount=20):
    out = []
    diff_map = {"Dễ": "easy", "Khá": "medium", "Khó": "hard"}
    params = {"amount": amount, "type": "multiple", "category": category_id}
    if difficulty in diff_map:
        params["difficulty"] = diff_map[difficulty]
    data = _get_json("https://opentdb.com/api.php", params)
    if not data or data.get("response_code") != 0:
        return out
    for q in data.get("results", []):
        options, _ = _shuffle_options(q.get("correct_answer"), q.get("incorrect_answers", []))
        out.append({
            "subject": subject,
            "difficulty": difficulty or {"easy": "Dễ", "medium": "Khá", "hard": "Khó"}.get(q.get("difficulty"), "Khá"),
            "question": _clean(q.get("question")),
            "options": options,
            "answer": _answer_text(options, q.get("correct_answer")),
            "explanation": "",
            "solution": f"Đáp án đúng: {_clean(q.get('correct_answer'))}.",
            "source": "Open Trivia DB (opentdb.com)",
        })
    return out


# ---------------------------------------------------------------------------
# Nguồn 2: The Trivia API (the-trivia-api.com) — API mở
# ---------------------------------------------------------------------------
def fetch_the_trivia_api(limit=30):
    out = []
    data = _get_json("https://the-trivia-api.com/v2/questions", {"limit": limit})
    if not data:
        return out
    for q in data:
        cats = q.get("categories") or []
        if q.get("category"):
            cats = [q.get("category")]
        if isinstance(cats, str):
            cats = [cats]
        subject = "Khoa học tự nhiên"
        for c in cats:
            if c in TRIVIA_CATEGORY_MAP:
                subject = TRIVIA_CATEGORY_MAP[c]
                break
        ca = q.get("correctAnswer") or ""
        correct = ca.get("text", "") if isinstance(ca, dict) else str(ca)
        incorrects = [x if isinstance(x, str) else x.get("text", "") for x in (q.get("incorrectAnswers") or [])]
        options, _ = _shuffle_options(correct, incorrects)
        qtext = q.get("question") or ""
        qtext = qtext.get("text", "") if isinstance(qtext, dict) else str(qtext)
        out.append({
            "subject": subject,
            "difficulty": {"easy": "Dễ", "medium": "Khá", "hard": "Khó"}.get(q.get("difficulty"), "Khá"),
            "question": _clean(qtext),
            "options": options,
            "answer": _answer_text(options, correct),
            "explanation": _clean(q.get("explanation", "")),
            "solution": f"Đáp án đúng: {_clean(correct)}.",
            "source": "The Trivia API (the-trivia-api.com)",
        })
    return out


# ---------------------------------------------------------------------------
# Nguồn 3: JService (jservice.io) — kho Jeopardy mở
# ---------------------------------------------------------------------------
def fetch_jservice(count=30):
    out = []
    data = _get_json("https://jservice.io/api/random", {"count": count})
    if not data:
        return out
    for q in data:
        correct = _clean(q.get("answer", ""))
        if not correct or len(correct) > 120:
            continue
        distractors = ["Không phải đáp án này", "Chưa đủ dữ kiện", "Cần xem lại đề"]
        # Tạo phương án nhiễu từ các câu khác trong cùng đợt
        others = [x.get("answer", "") for x in data if x is not q and x.get("answer")]
        random.shuffle(others)
        distractors = [_clean(x) for x in others[:3]] or distractors
        options, _ = _shuffle_options(correct, distractors)
        out.append({
            "subject": "Ngữ văn",
            "difficulty": "Khó",
            "question": _clean(q.get("question", "")),
            "options": options,
            "answer": _answer_text(options, correct),
            "explanation": "",
            "solution": f"Đáp án: {correct}.",
            "source": "JService (jservice.io)",
        })
    return out


# ---------------------------------------------------------------------------
# Nguồn 4: QuizAPI (quizapi.io) — cần key (biến QUIZAPI_KEY), tự bỏ qua nếu trống
# ---------------------------------------------------------------------------
def fetch_quizapi(limit=20):
    key = os.getenv("QUIZAPI_KEY", "").strip()
    if not key:
        return []
    out = []
    try:
        r = requests.get(
            "https://quizapi.io/api/v1/questions",
            params={"limit": limit},
            headers={**HEADERS, "X-Api-Key": key},
            timeout=FETCH_TIMEOUT,
        )
        r.raise_for_status()
        data = r.json()
    except Exception as exc:
        print(f"[sources] Bỏ qua QuizAPI: {exc}", flush=True)
        return out
    for q in data:
        answers = q.get("answers") or {}
        correct_flags = q.get("correct_answers") or {}
        opts, correct_text = [], ""
        for k in sorted(answers.keys()):
            v = answers.get(k)
            if v:
                opts.append(_clean(v))
                if str(correct_flags.get(f"{k}_correct", "")).lower() == "true":
                    correct_text = _clean(v)
        if not correct_text or len(opts) < 2:
            continue
        while len(opts) < 4:
            opts.append("Không có đáp án nào khác")
        random.shuffle(opts)
        out.append({
            "subject": "Tin học",
            "difficulty": "Khá",
            "question": _clean(q.get("question", "")),
            "options": opts[:4],
            "answer": _answer_text(opts[:4], correct_text),
            "explanation": _clean(q.get("explanation", "")),
            "solution": f"Đáp án đúng: {correct_text}.",
            "source": "QuizAPI (quizapi.io)",
        })
    return out


# ---------------------------------------------------------------------------
# Nguồn 5+: URL JSON tự thêm qua biến EXTRA_SOURCE_URLS (định dạng giống
# data/questions.json). Đây là cơ chế mở rộng: dán thêm link JSON là bot
# tự lấy thêm nguồn đó, không cần sửa code.
# ---------------------------------------------------------------------------
def fetch_extra_urls():
    out = []
    for url in EXTRA_SOURCE_URLS:
        data = _get_json(url)
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and item.get("question") and item.get("answer"):
                    item = dict(item)
                    item.setdefault("source", url)
                    out.append(item)
        time.sleep(0.3)  # rate-limit nhẹ, tôn trọng máy chủ nguồn
    return out


def collect_external_questions():
    """Gom câu hỏi từ mọi nguồn API đang bật. Nguồn nào lỗi thì bỏ qua."""
    if not ENABLE_OPEN_SOURCES:
        return []
    pool = []
    for fn in (fetch_opentdb, fetch_the_trivia_api, fetch_jservice, fetch_quizapi, fetch_extra_urls):
        try:
            got = fn()
            print(f"[sources] {fn.__name__}: {len(got)} câu", flush=True)
            pool.extend(got)
        except Exception as exc:
            print(f"[sources] Lỗi {fn.__name__}: {exc}", flush=True)
    # Lấy thêm theo từng môn từ OpenTDB để phủ Toán/KHTN/Tin/Sử-Địa
    for cid, subj in [(19, "Toán"), (17, "Khoa học tự nhiên"), (18, "Tin học"), (23, "Lịch sử và Địa lý"), (22, "Lịch sử và Địa lý")]:
        try:
            got = fetch_opentdb_by_category(cid, subj, None, amount=15)
            print(f"[sources] opentdb category {cid} ({subj}): {len(got)} câu", flush=True)
            pool.extend(got)
            time.sleep(0.3)
        except Exception as exc:
            print(f"[sources] Lỗi category {cid}: {exc}", flush=True)
    return pool


def save_pool_cache(pool, path="data/fetched_questions.json"):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(pool, f, ensure_ascii=False, indent=1)
    except Exception as exc:
        print(f"[sources] Không lưu được cache: {exc}", flush=True)

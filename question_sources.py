"""Thu thập câu hỏi bổ sung từ API mở (tuỳ chọn, mặc định TẮT).

Lý do mặc định tắt: các nguồn trivia tiếng Anh (OpenTDB/The Trivia API)
thường trả 429 Too Many Requests và JService lỗi SSL trên Render, đồng thời
chất lượng không bám chương trình lớp 7 Việt Nam. Nguồn chính của bot là
kho đề tự biên soạn theo chương trình (curriculum_bank.py).

Khi bật ENABLE_OPEN_SOURCES=true, module vẫn tôn trọng máy chủ nguồn:
- OpenTDB: tối đa 1 request tổng hợp (amount=10), KHÔNG gọi theo category
  liên tục (đây là nguyên nhân 429 trong log cũ).
- The Trivia API: 1 request duy nhất, limit nhỏ.
- JService: đã BỎ vì lỗi SSL lặp lại.
- QuizAPI: chỉ gọi khi có QUIZAPI_KEY.
- EXTRA_SOURCE_URLS: URL JSON tự thêm (định dạng giống data/questions.json).
Mọi lỗi nguồn đều bị bỏ qua yên lặng, không làm hỏng chu kỳ gửi.
"""
import html
import json
import os
import random
import time

import requests

ENABLE_OPEN_SOURCES = os.getenv("ENABLE_OPEN_SOURCES", "false").lower() == "true"
FETCH_TIMEOUT = int(os.getenv("FETCH_TIMEOUT", "15"))
EXTRA_SOURCE_URLS = [u.strip() for u in os.getenv("EXTRA_SOURCE_URLS", "").split(",") if u.strip()]
USER_AGENT = "ZaloStudyBot/3.0 (+https://github.com/devmeo2013-dev/Bot-zalo)"
HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}


def _clean(text):
    return html.unescape(str(text or "")).replace("&quot;", '"').strip()


def _shuffle_options(correct, incorrects):
    options = [_clean(correct)] + [_clean(x) for x in incorrects]
    seen, uniq = set(), []
    for o in options:
        k = o.lower()
        if o and k not in seen:
            seen.add(k)
            uniq.append(o)
    random.shuffle(uniq)
    while len(uniq) < 4:
        uniq.append("Không có đáp án nào khác")
    return uniq[:4]


def _answer_text(options, correct):
    correct = _clean(correct)
    for i, o in enumerate(options):
        if o.lower() == correct.lower():
            return f"{chr(65 + i)}. {o}"
    return correct


def _get_json(url, params=None):
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=FETCH_TIMEOUT)
        if r.status_code == 429:
            print(f"[sources] Nguồn {url} trả 429, bỏ qua chu kỳ này.", flush=True)
            return None
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        print(f"[sources] Bỏ qua nguồn lỗi {url}: {exc}", flush=True)
        return None


def fetch_opentdb(amount=10):
    """Chỉ 1 request duy nhất để tránh 429 (nguyên nhân lỗi cũ)."""
    out = []
    data = _get_json("https://opentdb.com/api.php", {"amount": amount, "type": "multiple"})
    if not data or data.get("response_code") != 0:
        return out
    name_map = [
        ("mathematics", "Toán"), ("science", "Khoa học tự nhiên"),
        ("nature", "Khoa học tự nhiên"), ("computer", "Tin học"),
        ("history", "Lịch sử và Địa lý"), ("geography", "Lịch sử và Địa lý"),
        ("book", "Ngữ văn"), ("film", "Ngữ văn"), ("music", "Ngữ văn"),
        ("politic", "GDCD"), ("sport", "Lịch sử và Địa lý"),
    ]
    for q in data.get("results", []):
        cat = (q.get("category") or "").lower()
        subject = "Khoa học tự nhiên"
        for key, subj in name_map:
            if key in cat:
                subject = subj
                break
        options = _shuffle_options(q.get("correct_answer"), q.get("incorrect_answers", []))
        out.append({
            "subject": subject,
            "difficulty": {"easy": "Dễ", "medium": "Khá", "hard": "Khó"}.get(q.get("difficulty"), "Khá"),
            "semester": "HK1", "exam_type": "on_tap", "topic": "Trắc nghiệm mở rộng",
            "question": _clean(q.get("question")),
            "options": options,
            "answer": _answer_text(options, q.get("correct_answer")),
            "explanation": "",
            "solution": f"Đáp án đúng: {_clean(q.get('correct_answer'))} (nguồn: {_clean(q.get('category'))}).",
            "source": "Open Trivia DB (opentdb.com)",
        })
    return out


def fetch_the_trivia_api(limit=10):
    out = []
    data = _get_json("https://the-trivia-api.com/v2/questions", {"limit": limit})
    if not isinstance(data, list):
        return out
    cat_map = {
        "science": "Khoa học tự nhiên", "history": "Lịch sử và Địa lý",
        "geography": "Lịch sử và Địa lý", "general_knowledge": "Khoa học tự nhiên",
        "arts_and_literature": "Ngữ văn", "society_and_culture": "GDCD",
        "food_and_drink": "Công nghệ",
    }
    for q in data:
        cats = q.get("categories") or ([q.get("category")] if q.get("category") else [])
        if isinstance(cats, str):
            cats = [cats]
        subject = "Khoa học tự nhiên"
        for c in cats:
            if c in cat_map:
                subject = cat_map[c]
                break
        ca = q.get("correctAnswer") or ""
        correct = ca.get("text", "") if isinstance(ca, dict) else str(ca)
        incorrects = [x if isinstance(x, str) else x.get("text", "") for x in (q.get("incorrectAnswers") or [])]
        options = _shuffle_options(correct, incorrects)
        qtext = q.get("question") or ""
        qtext = qtext.get("text", "") if isinstance(qtext, dict) else str(qtext)
        out.append({
            "subject": subject,
            "difficulty": {"easy": "Dễ", "medium": "Khá", "hard": "Khó"}.get(q.get("difficulty"), "Khá"),
            "semester": "HK1", "exam_type": "on_tap", "topic": "Trắc nghiệm mở rộng",
            "question": _clean(qtext),
            "options": options,
            "answer": _answer_text(options, correct),
            "explanation": _clean(q.get("explanation", "")),
            "solution": f"Đáp án đúng: {_clean(correct)}.",
            "source": "The Trivia API (the-trivia-api.com)",
        })
    return out


def fetch_quizapi(limit=10):
    key = os.getenv("QUIZAPI_KEY", "").strip()
    if not key:
        return []
    out = []
    try:
        r = requests.get("https://quizapi.io/api/v1/questions",
                         params={"limit": limit},
                         headers={**HEADERS, "X-Api-Key": key}, timeout=FETCH_TIMEOUT)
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
            "subject": "Tin học", "difficulty": "Khá",
            "semester": "HK1", "exam_type": "on_tap", "topic": "Tin học mở rộng",
            "question": _clean(q.get("question", "")),
            "options": opts[:4],
            "answer": _answer_text(opts[:4], correct_text),
            "explanation": _clean(q.get("explanation", "")),
            "solution": f"Đáp án đúng: {correct_text}.",
            "source": "QuizAPI (quizapi.io)",
        })
    return out


def fetch_extra_urls():
    out = []
    for url in EXTRA_SOURCE_URLS:
        data = _get_json(url)
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and item.get("question") and item.get("answer"):
                    item = dict(item)
                    item.setdefault("source", url)
                    item.setdefault("semester", "HK1")
                    item.setdefault("exam_type", "on_tap")
                    item.setdefault("topic", item.get("title", "Đề bổ sung"))
                    out.append(item)
        time.sleep(0.5)
    return out


def collect_external_questions():
    if not ENABLE_OPEN_SOURCES:
        print("[sources] Nguồn ngoài đang TẮT (ENABLE_OPEN_SOURCES=false); dùng kho đề chương trình.", flush=True)
        return []
    pool = []
    for fn in (fetch_opentdb, fetch_the_trivia_api, fetch_quizapi, fetch_extra_urls):
        try:
            got = fn()
            print(f"[sources] {fn.__name__}: {len(got)} câu", flush=True)
            pool.extend(got)
        except Exception as exc:
            print(f"[sources] Lỗi {fn.__name__}: {exc}", flush=True)
    return pool


def save_pool_cache(pool, path="data/fetched_questions.json"):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(pool, f, ensure_ascii=False, indent=1)
    except Exception as exc:
        print(f"[sources] Không lưu được cache: {exc}", flush=True)

"""Lấy đề TỪ MẠNG — nguồn chính theo yêu cầu mới (Drive-only).

Nguyên tắc:
- Chỉ dùng API công khai được phép truy cập (Open Trivia DB, The Trivia API,
  QuizAPI khi có key, và URL JSON tự thêm qua EXTRA_SOURCE_URLS). Không
  scrape trang cần đăng nhập/CAPTCHA, không vượt rào chặn bot.
- Chống 429: mỗi nguồn tối đa 1 request/chu kỳ với amount nhỏ, có nghỉ
  giữa các request. Lỗi từng nguồn bị bỏ qua yên lặng (đã ghi log).
- Mỗi câu được phân loại theo môn gần nhất + học kỳ/loại đề của chu kỳ
  hiện tại để đóng ZIP đúng thư mục Drive.
- Kết quả được scheduler lưu vào kho dự phòng (reserve_pool.py) để dùng
  khi chu kỳ sau lỗi.

Biến môi trường:
- ENABLE_OPEN_SOURCES=true  : bật lấy đề từ mạng (mặc định true ở bản này).
- FETCH_TIMEOUT=15
- EXTRA_SOURCE_URLS=link1,link2 : thêm nguồn JSON riêng (định dạng giống
  data/questions.json) — cách thêm đề thật từ mạng không cần sửa code.
- QUIZAPI_KEY= : khoá QuizAPI (tuỳ chọn).
"""
import html
import json
import os
import random
import time

import requests

ENABLE_OPEN_SOURCES = os.getenv("ENABLE_OPEN_SOURCES", "true").lower() == "true"
FETCH_TIMEOUT = int(os.getenv("FETCH_TIMEOUT", "15"))
EXTRA_SOURCE_URLS = [u.strip() for u in os.getenv("EXTRA_SOURCE_URLS", "").split(",") if u.strip()]
USER_AGENT = "ZaloStudyBot/4.0 (+https://github.com/devmeo2013-dev/Bot-zalo)"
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


def _classify(subject, semester, exam_type, topic, question, options, answer,
              explanation, solution, source):
    return {
        "subject": subject, "difficulty": "Khá",
        "semester": semester, "exam_type": exam_type, "topic": topic,
        "question": question, "options": options, "answer": answer,
        "explanation": explanation, "solution": solution, "source": source,
    }


def fetch_opentdb(semester, exam_type, amount=10):
    """1 request duy nhất/chu kỳ để tránh 429 (lỗi cũ do gọi theo category)."""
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
        out.append(_classify(
            subject, semester, exam_type, "Trắc nghiệm mở rộng (mạng)",
            _clean(q.get("question")), options,
            _answer_text(options, q.get("correct_answer")), "",
            f"Đáp án đúng: {_clean(q.get('correct_answer'))} (nguồn: {_clean(q.get('category'))}).",
            "Open Trivia DB (opentdb.com)"))
    return out


def fetch_the_trivia_api(semester, exam_type, limit=10):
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
        out.append(_classify(
            subject, semester, exam_type, "Trắc nghiệm mở rộng (mạng)",
            _clean(qtext), options, _answer_text(options, correct),
            _clean(q.get("explanation", "")), f"Đáp án đúng: {_clean(correct)}.",
            "The Trivia API (the-trivia-api.com)"))
    return out


def fetch_quizapi(semester, exam_type, limit=10):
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
        out.append(_classify(
            "Tin học", semester, exam_type, "Tin học mở rộng (mạng)",
            _clean(q.get("question", "")), opts[:4],
            _answer_text(opts[:4], correct_text), _clean(q.get("explanation", "")),
            f"Đáp án đúng: {correct_text}.", "QuizAPI (quizapi.io)"))
    return out


def fetch_extra_urls(semester, exam_type):
    """URL JSON tự thêm: cách nạp đề thật từ mạng không cần sửa code."""
    out = []
    for url in EXTRA_SOURCE_URLS:
        data = _get_json(url)
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and item.get("question") and item.get("answer"):
                    item = dict(item)
                    item.setdefault("source", url)
                    item.setdefault("semester", semester)
                    item.setdefault("exam_type", exam_type)
                    item.setdefault("topic", item.get("title", "Đề tải từ mạng"))
                    item.setdefault("difficulty", "Khá")
                    out.append(item)
        time.sleep(0.5)
    return out


def collect_network_questions(semester, exam_type):
    """Gom đề từ mạng cho chu kỳ hiện tại. Nguồn nào lỗi thì bỏ qua."""
    if not ENABLE_OPEN_SOURCES:
        print("[sources] Lấy đề từ mạng đang TẮT (ENABLE_OPEN_SOURCES=false).", flush=True)
        return []
    pool = []
    for fn in (fetch_opentdb, fetch_the_trivia_api, fetch_quizapi, fetch_extra_urls):
        try:
            got = fn(semester, exam_type)
            print(f"[sources] {fn.__name__}: {len(got)} câu", flush=True)
            pool.extend(got)
        except Exception as exc:
            print(f"[sources] Lỗi {fn.__name__}: {exc}", flush=True)
        time.sleep(0.4)
    return pool


def save_pool_cache(pool, path="data/fetched_questions.json"):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(pool, f, ensure_ascii=False, indent=1)
    except Exception as exc:
        print(f"[sources] Không lưu được cache: {exc}", flush=True)

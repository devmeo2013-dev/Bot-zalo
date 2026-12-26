"""Kho dự phòng OFFLINE: đề đã tải từ mạng trước đó, dùng khi có lỗi.

Nguyên tắc đúng yêu cầu:
- Mỗi chu kỳ bình thường, bot lấy đề từ mạng (question_sources) và TỰ ĐỘNG
  lưu thêm một bản sao vào kho dự phòng này (reserve_pool.json + SQLite).
- Khi chu kỳ hiện tại lỗi (mạng/API/Drive...), bot lấy đề từ kho dự phòng
  này để gửi thay thế — đây là đề đã tải trước, KHÔNG phải đề tự sinh.
- Kho dự phòng không dùng fingerprint đã gửi để tránh trùng với các đợt
  trước; nếu kho trống thì mới báo lỗi lên nhóm.

Dữ liệu lưu ở data/reserve_pool.json (đọc/ghi an toàn, chịu được restart).
"""
import json
import os
import threading

from duplicate_checker import fingerprint

POOL_PATH = os.getenv("RESERVE_POOL_PATH", "data/reserve_pool.json")
_LOCK = threading.Lock()


def _load():
    try:
        with open(POOL_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except FileNotFoundError:
        return []
    except Exception:
        return []


def _save(items):
    os.makedirs(os.path.dirname(POOL_PATH) or ".", exist_ok=True)
    tmp = POOL_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)
    os.replace(tmp, POOL_PATH)


def add_items(items):
    """Thêm đề mới lấy từ mạng vào kho dự phòng (khử trùng theo fingerprint)."""
    if not items:
        return 0
    with _LOCK:
        pool = _load()
        have = set()
        for it in pool:
            try:
                have.add(fingerprint(it))
            except Exception:
                pass
        added = 0
        for it in items:
            if not all(it.get(k) for k in ("subject", "difficulty", "question", "answer")):
                continue
            fp = fingerprint(it)
            if fp in have:
                continue
            have.add(fp)
            pool.append(dict(it))
            added += 1
        if added:
            _save(pool)
        return added


def take(subject, semester, exam_type, count, exclude_fps):
    """Lấy tối đa `count` đề dự phòng đúng môn/học kỳ/loại, chưa từng gửi."""
    with _LOCK:
        pool = _load()
        picked = []
        for it in pool:
            if len(picked) >= count:
                break
            if it.get("subject") != subject:
                continue
            if it.get("semester", "HK1") != semester:
                continue
            if it.get("exam_type", "on_tap") != exam_type:
                continue
            if fingerprint(it) in exclude_fps:
                continue
            picked.append(dict(it))
        return picked


def size():
    with _LOCK:
        return len(_load())

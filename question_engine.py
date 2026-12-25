import json
import random
from collections import defaultdict

from duplicate_checker import fingerprint

SUBJECTS = [
    "Toán", "Ngữ văn", "Tiếng Anh", "Khoa học tự nhiên",
    "Lịch sử và Địa lý", "Tin học", "Công nghệ", "GDCD",
]
SEMESTERS = ("HK1", "HK2")
EXAM_TYPES = ("on_tap", "giuaky", "cuoiky")


def load_bank(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("questions.json phải là một danh sách JSON.")
    return data


def _normalize_item(item):
    item = dict(item)
    item.setdefault("semester", "HK1")
    item.setdefault("exam_type", "on_tap")
    item.setdefault("topic", item.get("title", "Ôn tập"))
    item.setdefault("title", item.get("topic", "Bộ đề"))
    return item


def build_sets(bank, db, subjects, semester, exam_type, per_subject=5,
               difficulties=("Dễ", "Khá", "Khó", "Siêu khó")):
    """Chọn đề MỚI (chưa gửi) theo môn + học kỳ + loại đề, cân bằng độ khó.

    Trả về dict {subject: [items]}. Môn nào thiếu đề mới sẽ có danh sách
    ngắn hơn thay vì làm hỏng cả chu kỳ; phần sinh dự phòng ở scheduler
    sẽ bù thêm từ kho đề chương trình.
    """
    pools = defaultdict(list)
    seen_local = set()
    for raw in bank:
        if not all(raw.get(k) for k in ("subject", "difficulty", "question", "answer")):
            continue
        item = _normalize_item(raw)
        if item["subject"] not in subjects:
            continue
        if item.get("semester") != semester:
            continue
        if item.get("exam_type") != exam_type:
            continue
        if item["difficulty"] not in difficulties:
            continue
        item["fingerprint"] = fingerprint(item)
        if item["fingerprint"] in seen_local or db.seen(item["fingerprint"]):
            continue
        seen_local.add(item["fingerprint"])
        pools[item["subject"]].append(item)

    result = {}
    for subject in subjects:
        candidates = pools[subject][:]
        random.shuffle(candidates)
        chosen = []
        # cân bằng độ khó: mỗi mức ít nhất một câu trước, rồi lấp đầy
        for difficulty in difficulties:
            same = [x for x in candidates if x["difficulty"] == difficulty]
            if same and len(chosen) < per_subject:
                pick = same.pop()
                chosen.append(pick)
                candidates.remove(pick)
        while candidates and len(chosen) < per_subject:
            chosen.append(candidates.pop())
        result[subject] = chosen
    return result


def build_batch(bank, db, subject_plan, difficulties, total):
    """Giữ tương thích ngược: chọn theo SUBJECT_PLAN cũ (mọi học kỳ)."""
    if sum(subject_plan.values()) != total:
        raise ValueError("Tổng SUBJECT_PLAN phải bằng BATCH_SIZE.")
    pools = defaultdict(list)
    for raw in bank:
        if not all(raw.get(k) for k in ("subject", "difficulty", "question", "answer")):
            continue
        item = _normalize_item(raw)
        if item["subject"] not in subject_plan or item["difficulty"] not in difficulties:
            continue
        item["fingerprint"] = fingerprint(item)
        if not db.seen(item["fingerprint"]):
            pools[item["subject"]].append(item)
    selected, shortages = [], []
    for subject, count in subject_plan.items():
        candidates = pools[subject][:]
        random.shuffle(candidates)
        chosen = []
        for difficulty in difficulties:
            same = [x for x in candidates if x["difficulty"] == difficulty]
            if same and len(chosen) < count:
                pick = same.pop()
                chosen.append(pick)
                candidates.remove(pick)
        while candidates and len(chosen) < count:
            chosen.append(candidates.pop())
        if len(chosen) < count:
            shortages.append(f"{subject}: cần {count}, hiện chỉ có {len(chosen)} đề mới")
        selected.extend(chosen)
    if shortages:
        raise RuntimeError("Chưa đủ đề mới để gửi đủ 40 bộ. " + "; ".join(shortages))
    random.shuffle(selected)
    return selected

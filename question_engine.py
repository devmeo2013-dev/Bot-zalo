import json
import random
from collections import defaultdict
from duplicate_checker import fingerprint

def load_bank(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("questions.json phải là một danh sách JSON.")
    return data

def build_batch(bank, db, subject_plan, difficulties, total):
    if sum(subject_plan.values()) != total:
        raise ValueError("Tổng SUBJECT_PLAN phải bằng BATCH_SIZE.")

    pools = defaultdict(list)
    for item in bank:
        required = ("subject", "difficulty", "question", "answer")
        if not all(item.get(k) for k in required):
            continue
        if item["subject"] not in subject_plan or item["difficulty"] not in difficulties:
            continue
        item = dict(item)
        item["fingerprint"] = fingerprint(item)
        if not db.seen(item["fingerprint"]):
            pools[item["subject"]].append(item)

    selected = []
    shortages = []
    for subject, count in subject_plan.items():
        candidates = pools[subject][:]
        random.shuffle(candidates)

        # Cân bằng độ khó trong từng môn, không để một cấp độ chiếm toàn bộ.
        chosen = []
        for difficulty in difficulties:
            same_level = [x for x in candidates if x["difficulty"] == difficulty]
            if same_level and len(chosen) < count:
                chosen.append(same_level.pop())
                candidates.remove(chosen[-1])

        while candidates and len(chosen) < count:
            chosen.append(candidates.pop())

        if len(chosen) < count:
            shortages.append(f"{subject}: cần {count}, hiện chỉ có {len(chosen)} đề mới")
        selected.extend(chosen)

    if shortages:
        raise RuntimeError(
            "Chưa đủ đề mới để gửi đủ 40 bộ. " + "; ".join(shortages) +
            ". Hãy bổ sung ngân hàng đề; bot sẽ không gửi đề trùng để lấp chỗ trống."
        )
    random.shuffle(selected)
    return selected

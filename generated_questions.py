"""Sinh đề tự biên soạn theo chương trình GDPT 2018 lớp 7 (offline).

Đây là nguồn dự phòng chính: tham số hoá bằng số liệu/ngân hàng từ vựng
nội bộ nên mỗi lần sinh ra câu hỏi mới (khác fingerprint), không vướng
bản quyền, chạy được cả khi mạng/nguồn ngoài lỗi.
"""
import random
from fractions import Fraction

DIFFS = ["Dễ", "Khá", "Khó", "Siêu khó"]


def _opts(correct, distractors):
    opts = [str(correct)] + [str(x) for x in distractors]
    # khử trùng lặp, giữ đáp án đúng
    seen, uniq = set(), []
    for o in opts:
        k = o.lower()
        if k not in seen:
            seen.add(k); uniq.append(o)
    random.shuffle(uniq)
    while len(uniq) < 4:
        uniq.append("Không có phương án nào khác")
    ans = f"{chr(65 + uniq.index(str(correct)))}. {correct}"
    return uniq[:4], ans


def _item(subject, difficulty, title, question, correct, distractors, explanation="", solution=""):
    options, answer = _opts(correct, distractors)
    return {
        "subject": subject, "difficulty": difficulty, "title": title,
        "question": question, "options": options, "answer": answer,
        "explanation": explanation, "solution": solution or f"Đáp án đúng: {correct}.",
        "source": "Tự biên soạn theo chương trình lớp 7 (Zalo Study Bot)",
    }


def _scale(difficulty):
    return {"Dễ": 1, "Khá": 2, "Khó": 3, "Siêu khó": 4}.get(difficulty, 2)


# ---------------- Toán ----------------
def gen_math(difficulty):
    s = _scale(difficulty)
    kind = random.choice(["frac_add", "frac_mul", "percent", "power", "equation", "angle", "mean"])
    if kind == "frac_add":
        d = random.randint(2, 6 + 4 * s)
        a, b = random.randint(1, 9 * s), random.randint(1, 9 * s)
        val = Fraction(a, d) + Fraction(b, d)
        txt = f"{val.numerator}/{val.denominator}" if val.denominator != 1 else str(val.numerator)
        return _item("Toán", difficulty, "Số hữu tỉ",
                     f"Tính: {a}/{d} + {b}/{d} = ? (kết quả rút gọn)", txt,
                     [f"{a+b}/{d}", f"{a*b}/{d}", f"{a}/{d}"],
                     "Cộng hai phân số cùng mẫu: cộng tử số, giữ mẫu số.",
                     f"{a}/{d} + {b}/{d} = {a+b}/{d} = {txt}.")
    if kind == "frac_mul":
        a, b = random.randint(2, 9 * s), random.randint(2, 9 * s)
        c, d = random.randint(2, 9), random.randint(2, 9)
        val = Fraction(a, c) * Fraction(b, d)
        txt = f"{val.numerator}/{val.denominator}" if val.denominator != 1 else str(val.numerator)
        return _item("Toán", difficulty, "Số hữu tỉ",
                     f"Tính: {a}/{c} × {b}/{d} = ? (kết quả rút gọn)", txt,
                     [f"{a*b}/{c+d}", f"{a+b}/{c*d}", f"{a*b}/{c}"],
                     "Nhân phân số: tử nhân tử, mẫu nhân mẫu rồi rút gọn.")
    if kind == "percent":
        total = random.choice([50, 80, 100, 120, 200, 250, 400])
        p = random.choice([10, 20, 25, 40, 50, 60, 75, 80]) if s < 3 else random.choice([15, 35, 45, 65, 85])
        val = total * p // 100
        return _item("Toán", difficulty, "Phần trăm",
                     f"Một lớp có {total} học sinh, trong đó {p}% là học sinh nữ. Số học sinh nữ là:",
                     f"{val}", [f"{total-val}", f"{val+10}", f"{p}"],
                     f"Lấy {total} × {p}/100.")
    if kind == "power":
        a = random.randint(2, 5 + 3 * s); n = random.randint(2, 3 + s)
        return _item("Toán", difficulty, "Luỹ thừa",
                     f"Giá trị của {a}^{n} là:", f"{a**n}",
                     [f"{a*n}", f"{a**(n-1) if n>1 else a+1}", f"{a**n+ a}"])
    if kind == "equation":
        x = random.randint(2, 9 + 5 * s); a = random.randint(2, 9); b = random.randint(1, 20)
        c = a * x + b
        return _item("Toán", difficulty, "Phương trình đơn giản",
                     f"Giải phương trình: {a}x + {b} = {c}. Nghiệm x là:", f"{x}",
                     [f"{x+1}", f"{x-1}", f"{c//a if a else x}"],
                     f"Chuyển vế: {a}x = {c} − {b} = {c-b}.")
    if kind == "angle":
        base = random.choice([90, 180, 360])
        part = random.randint(10, 170)
        other = base - part
        name = {90: "vuông", 180: "bẹt", 360: "đầy đủ vòng tròn"}[base]
        return _item("Toán", difficulty, "Góc",
                     f"Hai góc kề bù có tổng bằng 180°. Một góc bằng {part}°, góc còn lại là:",
                     f"{180-part}°", [f"{part}°", f"{90-part}°" if part < 90 else f"{part+20}°", f"{360-part}°"],
                     "Hai góc kề bù cộng lại bằng 180°.")
    # mean
    nums = [random.randint(2, 20 * s) for _ in range(5)]
    mean = sum(nums) / 5
    mean_txt = str(int(mean)) if mean == int(mean) else f"{mean:.1f}"
    return _item("Toán", difficulty, "Số trung bình cộng",
                 f"Điểm kiểm tra 5 bài: {', '.join(map(str, nums))}. Điểm trung bình cộng là:",
                 mean_txt, [str(int(mean)+1), str(int(mean)-1), f"{sum(nums)}"],
                 "Cộng tất cả rồi chia cho số bài (5).")


# ---------------- Ngữ văn ----------------
_VAN_PAIRS = [
    ("“khẩn trương”", "nhanh chóng, gấp gáp", ["chậm chạp", "thong thả", "lề mề"]),
    ("“giữ gìn”", "bảo vệ, không để hư hỏng", ["phá hoại", "bỏ mặc", "lãng phí"]),
    ("“dũng cảm”", "không sợ nguy hiểm", ["nhút nhát", "sợ sệt", "rụt rè"]),
    ("“khiêm tốn”", "không khoe khoang, tự cao", ["kiêu ngạo", "hống hách", "phô trương"]),
    ("“đoàn kết”", "sát cánh, chung sức cùng nhau", ["chia rẽ", "mâu thuẫn", "tách biệt"]),
]
_VAN_FIGURES = [
    ("“Mặt trời xuống biển như hòn lửa”", "so sánh", ["nhân hóa", "ẩn dụ", "hoán dụ"]),
    ("“Cây dừa nghiêng mình soi bóng”", "nhân hóa", ["so sánh", "ẩn dụ", "điệp ngữ"]),
    ("“Thuyền ta lái gió với buồm trăng”", "ẩn dụ", ["so sánh", "nhân hóa", "hoán dụ"]),
    ("“Ăn quả nhớ kẻ trồng cây”", "ẩn dụ", ["so sánh", "nhân hóa", "điệp ngữ"]),
]


def gen_literature(difficulty):
    if random.random() < 0.5:
        word, meaning, wrong = random.choice(_VAN_PAIRS)
        return _item("Ngữ văn", difficulty, "Từ ngữ",
                     f"Từ {word} có nghĩa là:", meaning, wrong,
                     "Tra nghĩa của từ trong câu cảnh để chọn phương án đúng nhất.")
    sent, fig, wrong = random.choice(_VAN_FIGURES)
    return _item("Ngữ văn", difficulty, "Biện pháp tu từ",
                 f"Trong câu {sent}, biện pháp tu từ nổi bật là gì?", fig, wrong,
                 "Dấu hiệu “như” thường gợi so sánh; hình ảnh được gọi bằng tên sự vật khác gợi ẩn dụ; sự vật được gán hành động của người gợi nhân hóa.")


# ---------------- Tiếng Anh ----------------
_EN_WORDS = [
    ("apple", "quả táo", ["quả chuối", "quả cam", "quả nho"]),
    ("book", "quyển sách", ["cây bút", "cái bàn", "cái ghế"]),
    ("school", "trường học", ["bệnh viện", "chợ", "thư viện"]),
    ("happy", "vui vẻ", ["buồn bã", "tức giận", "mệt mỏi"]),
    ("big", "to lớn", ["nhỏ bé", "hẹp", "ngắn"]),
    ("run", "chạy", ["đi bộ", "nhảy", "bơi"]),
]
_EN_GRAMMAR = [
    ("She ___ to school every day.", "goes", ["go", "going", "gone"], "Chủ ngữ số ít ngôi thứ ba + động từ thường chia ở hiện tại đơn thêm -s/-es."),
    ("They ___ playing football now.", "are", ["is", "am", "be"], "Hiện tại tiếp diễn: They + are + V-ing."),
    ("I have lived here ___ 2020.", "since", ["for", "from", "at"], "“since” + mốc thời gian; “for” + khoảng thời gian."),
    ("This book is ___ than that one.", "more interesting", ["interestinger", "most interesting", "interest"], "So sánh hơn với tính từ dài: more + adj."),
]


def gen_english(difficulty):
    if random.random() < 0.5:
        en, vn, wrong = random.choice(_EN_WORDS)
        return _item("Tiếng Anh", difficulty, "Từ vựng",
                     f"Từ tiếng Anh “{en}” có nghĩa là gì?", vn, wrong)
    q, correct, wrong, expl = random.choice(_EN_GRAMMAR)
    return _item("Tiếng Anh", difficulty, "Ngữ pháp",
                 f"Điền từ thích hợp vào chỗ trống: {q}", correct, wrong, expl)


# ---------------- KHTN ----------------
_KHTN = [
    ("Kí hiệu hoá học của nguyên tử oxygen là:", "O", ["Ox", "O2", "Og"], "Oxygen có kí hiệu là O."),
    ("Đơn vị đo khối lượng trong hệ SI là:", "kilôgam (kg)", ["gam (g)", "tấn", "yến"], "Đơn vị SI của khối lượng là kilôgam."),
    ("Nước ở thể lỏng khi tăng nhiệt độ sẽ:", "bay hơi thành hơi nước", ["đông đặc", "ngưng tụ ngay", "không đổi"], "Khi đủ nóng, nước lỏng chuyển thành hơi (bay hơi)."),
    ("Kim loại nào sau đây dẫn điện tốt và thường dùng làm dây điện?", "Đồng", ["Gỗ", "Nhựa", "Cao su"], "Đồng dẫn điện tốt, giá thành hợp lí."),
    ("Lực là nguyên nhân làm vật:", "thay đổi vận tốc hoặc biến dạng", ["tự đứng yên mãi", "mất khối lượng", "đổi màu"], "Lực tác dụng làm vật thay đổi chuyển động hoặc biến dạng."),
]


def gen_science(difficulty):
    if random.random() < 0.4:
        # chuyển đổi đơn vị có tham số
        km = random.choice([2, 3, 5, 8, 12])
        unit = random.choice([("m", 1000, "kilômét sang mét"), ("cm", 100000, "kilômét sang xentimét")])
        return _item("Khoa học tự nhiên", difficulty, "Đơn vị đo",
                     f"Đổi {km} km ra {unit[0]}: được bao nhiêu {unit[0]}?",
                     f"{km*unit[1]}", [f"{km*100}", f"{km}", f"{km*unit[1]+1000}"],
                     f"1 km = {unit[1]} {unit[0]}.")
    q, correct, wrong, expl = random.choice(_KHTN)
    return _item("Khoa học tự nhiên", difficulty, "Kiến thức khoa học", q, correct, wrong, expl)


# ---------------- Sử & Địa ----------------
_HISTORY_GEO = [
    ("Thủ đô của Việt Nam là:", "Hà Nội", ["Huế", "Đà Nẵng", "TP. Hồ Chí Minh"]),
    ("Châu lục lớn nhất thế giới theo diện tích là:", "Châu Á", ["Châu Phi", "Châu Âu", "Châu Mỹ"]),
    ("Việt Nam nằm ở khu vực nào của châu Á?", "Đông Nam Á", ["Nam Á", "Tây Á", "Đông Á"]),
    ("Đại dương lớn nhất thế giới là:", "Thái Bình Dương", ["Đại Tây Dương", "Ấn Độ Dương", "Bắc Băng Dương"]),
    ("Nhà nước Văn Lang ra đời vào khoảng thời gian nào?", "Thế kỉ VII trước Công nguyên", ["Thế kỉ X sau Công nguyên", "Thế kỉ I", "Thế kỉ XIX"]),
    ("Thủ đô của nước Pháp là:", "Paris", ["London", "Berlin", "Rome"]),
]


def gen_history_geo(difficulty):
    q, correct, wrong = random.choice(_HISTORY_GEO)
    return _item("Lịch sử và Địa lý", difficulty, "Lịch sử – Địa lý", q, correct, wrong)


# ---------------- Tin học ----------------
def gen_it(difficulty):
    kind = random.choice(["binary", "bytes", "file"])
    if kind == "binary":
        n = random.randint(3, 15 * _scale(difficulty))
        return _item("Tin học", difficulty, "Hệ nhị phân",
                     f"Số thập phân {n} đổi sang hệ nhị phân là:", bin(n)[2:],
                     [bin(n+1)[2:], bin(n-1)[2:] if n > 1 else "0", bin(n*2)[2:]],
                     "Chia liên tiếp cho 2 và đọc phần dư ngược lại.")
    if kind == "bytes":
        n = random.choice([2, 4, 8, 16, 32])
        return _item("Tin học", difficulty, "Đơn vị lưu trữ",
                     f"{n} KB bằng bao nhiêu byte (1 KB = 1024 byte)?", f"{n*1024}",
                     [f"{n*1000}", f"{n*512}", f"{n*2048}"])
    ext, name = random.choice([(".docx", "tài liệu văn bản"), (".xlsx", "bảng tính"), (".png", "hình ảnh"), (".mp3", "âm thanh")])
    return _item("Tin học", difficulty, "Tập tin",
                 f"Phần mở rộng “{ext}” thường dùng cho loại tập tin nào?", name,
                 ["chương trình chạy", "nén dữ liệu", "phông chữ"])


# ---------------- Công nghệ ----------------
_TECH = [
    ("Dụng cụ nào dùng để đo chiều dài trong gia đình/xưởng?", "Thước dây", ["Búa", "Kìm", "Tua vít"]),
    ("Vật liệu nào sau đây có nguồn gốc từ thực vật?", "Gỗ", ["Thép", "Nhựa", "Thủy tinh"]),
    ("Để tiết kiệm điện, việc làm nào hợp lí nhất?", "Tắt thiết bị khi không sử dụng", ["Bật đèn cả ngày", "Để tủ lạnh mở cửa", "Sạc pin liên tục"]),
    ("Biện pháp an toàn khi dùng dao trong bếp là:", "Cắt xa tay, để dao nơi an toàn sau khi dùng", ["Vung dao khi đùa giỡn", "Để dao ở mép bàn", "Giặt dao bằng tay khi đang sắc"]),
]


def gen_tech(difficulty):
    q, correct, wrong = random.choice(_TECH)
    return _item("Công nghệ", difficulty, "Công nghệ đời sống", q, correct, wrong)


# ---------------- GDCD ----------------
_CIVIC = [
    ("Quyền cơ bản của công dân được thể hiện ở:", "Hiến pháp", ["Nội quy lớp học", "Thông báo của trường", "Tin nhắn cá nhân"], "Hiến pháp là luật cơ bản của Nhà nước."),
    ("Học sinh có nghĩa vụ nào sau đây?", "Học tập và rèn luyện", ["Nghỉ học tùy ý", "Không cần làm bài tập", "Chỉ chơi mà không học"], "Luật Giáo dục quy định người học phải học tập, rèn luyện."),
    ("Hành vi nào thể hiện tôn trọng quyền người khác?", "Lắng nghe ý kiến của bạn khi thảo luận", ["Ngắt lời liên tục", "Áp đặt ý kiến của mình", "Chế giễu bạn"], "Tôn trọng quyền được phát biểu ý kiến của người khác."),
    ("Khi thấy bạn bị bắt nạt, em nên:", "Báo cho thầy cô/người lớn để can thiệp an toàn", ["Đứng nhìn và quay phim", "Tham gia bắt nạt", "Bỏ mặc"], "Bảo vệ bạn bè bằng cách báo người lớn."),
]


def gen_civic(difficulty):
    q, correct, wrong, expl = random.choice(_CIVIC)
    return _item("GDCD", difficulty, "GDCD lớp 7", q, correct, wrong, expl)


GENERATORS = {
    "Toán": gen_math,
    "Ngữ văn": gen_literature,
    "Tiếng Anh": gen_english,
    "Khoa học tự nhiên": gen_science,
    "Lịch sử và Địa lý": gen_history_geo,
    "Tin học": gen_it,
    "Công nghệ": gen_tech,
    "GDCD": gen_civic,
}


def generate_for(subject, difficulty, count):
    fn = GENERATORS.get(subject)
    if not fn:
        return []
    return [fn(difficulty) for _ in range(count)]

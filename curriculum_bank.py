"""Kho đề lớp 7 tự biên soạn theo chương trình GDPT 2018.

Thiết kế để tạo KHO ĐỀ SIÊU LỚN mà không vướng bản quyền:
- Câu hỏi tham số hoá (số liệu, từ vựng, tên gọi thay đổi theo lượt sinh)
  nên mỗi lần sinh ra biến thể mới, fingerprint khác nhau, không trùng.
- Câu hỏi tĩnh (kiến thức Sử/Địa/GDCD/KHTN...) biên soạn sẵn theo chủ đề.
- Mỗi câu gắn semester (HK1/HK2), exam_type (on_tap/giuaky/cuoiky) và topic
  để bot lọc đúng đợt kiểm tra: giữa kỳ 1, cuối kỳ 1, giữa kỳ 2, cuối kỳ 2.

 exam_type: "on_tap" (ôn tập thường), "giuaky" (giữa kỳ), "cuoiky" (cuối kỳ).
"""
import random
from fractions import Fraction

DIFFS = ["Dễ", "Khá", "Khó", "Siêu khó"]


def _scale(difficulty):
    return {"Dễ": 1, "Khá": 2, "Khó": 3, "Siêu khó": 4}.get(difficulty, 2)


def _opts(correct, distractors):
    correct = str(correct)
    opts = [correct] + [str(x) for x in distractors]
    seen, uniq = set(), []
    for o in opts:
        k = o.strip().lower()
        if k and k not in seen:
            seen.add(k)
            uniq.append(o)
    random.shuffle(uniq)
    while len(uniq) < 4:
        uniq.append("Không có phương án nào khác")
    uniq = uniq[:4]
    # đảm bảo đáp án đúng luôn nằm trong 4 phương án
    if correct not in uniq:
        uniq[-1] = correct
        random.shuffle(uniq)
    ans = f"{chr(65 + uniq.index(correct))}. {correct}"
    return uniq, ans


def _item(subject, difficulty, semester, exam_type, topic, question, correct,
          distractors, explanation="", solution=""):
    options, answer = _opts(correct, distractors)
    return {
        "subject": subject, "difficulty": difficulty,
        "semester": semester, "exam_type": exam_type, "topic": topic,
        "title": f"{topic} ({semester})",
        "question": question, "options": options, "answer": answer,
        "explanation": explanation,
        "solution": solution or f"Đáp án đúng: {correct}.",
        "source": "Kho đề tự biên soạn theo chương trình lớp 7 (Zalo Study Bot)",
    }


# =====================================================================
# TOÁN
# =====================================================================
def gen_math(difficulty, semester, exam_type):
    s = _scale(difficulty)
    if semester == "HK2":
        kinds = ["frac_mix", "decimal", "percent2", "ratio", "prob_coin",
                 "prob_dice", "volume_box", "surface_box", "mean2", "power2"]
    else:
        kinds = ["frac_add", "frac_sub", "frac_mul", "frac_div", "power",
                 "abs", "ratio_x", "sqrt", "angle_sup", "triangle_angle",
                 "mean", "percent1", "int_ops"]
    kind = random.choice(kinds)

    if kind == "frac_add":
        d = random.randint(3, 6 + 4 * s); a, b = random.randint(1, 9 * s), random.randint(1, 9 * s)
        v = Fraction(a, d) + Fraction(b, d)
        t = f"{v.numerator}/{v.denominator}" if v.denominator != 1 else str(v.numerator)
        return _item("Toán", difficulty, semester, exam_type, "Số hữu tỉ",
                     f"Tính {a}/{d} + {b}/{d} (rút gọn):", t,
                     [f"{a+b}/{d}", f"{a*b}/{d}", f"{a}/{d}"],
                     "Cộng hai phân số cùng mẫu: cộng tử, giữ mẫu rồi rút gọn.",
                     f"{a}/{d} + {b}/{d} = {a+b}/{d} = {t}.")
    if kind == "frac_sub":
        d = random.randint(4, 9 + 3 * s); a = random.randint(5, 15 * s); b = random.randint(1, a - 1)
        v = Fraction(a, d) - Fraction(b, d)
        t = f"{v.numerator}/{v.denominator}" if v.denominator != 1 else str(v.numerator)
        return _item("Toán", difficulty, semester, exam_type, "Số hữu tỉ",
                     f"Tính {a}/{d} − {b}/{d} (rút gọn):", t,
                     [f"{a+b}/{d}", f"{a-b}", f"{b}/{d}"],
                     "Trừ hai phân số cùng mẫu: trừ tử số, giữ mẫu.")
    if kind == "frac_mul":
        a, b = random.randint(2, 9 * s), random.randint(2, 9 * s)
        c, d = random.randint(2, 9), random.randint(2, 9)
        v = Fraction(a, c) * Fraction(b, d)
        t = f"{v.numerator}/{v.denominator}" if v.denominator != 1 else str(v.numerator)
        return _item("Toán", difficulty, semester, exam_type, "Số hữu tỉ",
                     f"Tính {a}/{c} × {b}/{d} (rút gọn):", t,
                     [f"{a*b}/{c+d}", f"{a+b}/{c*d}", f"{a*b}/{c}"],
                     "Nhân phân số: tử nhân tử, mẫu nhân mẫu rồi rút gọn.")
    if kind == "frac_div":
        a, b = random.randint(2, 9 * s), random.randint(2, 9 * s)
        c, d = random.randint(2, 9), random.randint(2, 9)
        v = Fraction(a, c) / Fraction(b, d)
        t = f"{v.numerator}/{v.denominator}" if v.denominator != 1 else str(v.numerator)
        return _item("Toán", difficulty, semester, exam_type, "Số hữu tỉ",
                     f"Tính ({a}/{c}) : ({b}/{d}) (rút gọn):", t,
                     [f"{a*b}/{c*d}", f"{a}/{c}×{d}/{b}", f"{a*d}/{c*b}"] if False else
                     [f"{a*b}/{c*d}", f"{a*d}/{b}", f"{a}/{c*d}"],
                     "Chia phân số: nhân với phân số nghịch đảo.",
                     f"({a}/{c}):({b}/{d}) = {a}/{c} × {d}/{b} = {t}.")
    if kind == "frac_mix":
        whole = random.randint(1, 5); a = random.randint(1, 8); d = random.randint(2, 9)
        b = random.randint(1, 8); e = random.randint(2, 9)
        v = Fraction(whole * d + a, d) + Fraction(b, e)
        t = f"{v.numerator}/{v.denominator}" if v.denominator != 1 else str(v.numerator)
        return _item("Toán", difficulty, semester, exam_type, "Phân số",
                     f"Tính {whole} {a}/{d} + {b}/{e} (rút gọn):", t,
                     [f"{whole + a + b}", f"{v.numerator + 1}/{v.denominator}", f"{v.numerator}/{v.denominator + 1}"],
                     "Đổi hỗn số ra phân số rồi cộng hai phân số khác mẫu.")
    if kind == "decimal":
        a = random.randint(12, 99 * s); b = random.randint(12, 99 * s)
        v = a / 10 + b / 100
        t = (f"{v:.2f}".rstrip("0").rstrip("."))
        return _item("Toán", difficulty, semester, exam_type, "Số thập phân",
                     f"Tính {a/10} + {b/100} =", t,
                     [f"{(a+b)/10:.1f}", f"{a/10 + b/10:.2f}".rstrip("0"), f"{(a+b)/100:.2f}"],
                     "Cộng số thập phân: đặt thẳng cột theo dấu phẩy.")
    if kind in ("percent1", "percent2"):
        total = random.choice([50, 80, 100, 120, 150, 200, 250, 400, 500])
        p = random.choice([10, 15, 20, 25, 30, 40, 50, 60, 75, 80]) if s < 3 else random.choice([15, 35, 45, 65, 85, 12, 18])
        val = total * p // 100
        topic = "Phần trăm" if semester == "HK2" else "Tỉ lệ thức – phần trăm"
        return _item("Toán", difficulty, semester, exam_type, topic,
                     f"Một lớp có {total} học sinh, {p}% là học sinh nữ. Số học sinh nữ là:",
                     f"{val}", [f"{total-val}", f"{val+10}", f"{p}"],
                     f"Lấy {total} × {p}/100 = {val}.")
    if kind == "power":
        a = random.randint(2, 5 + 3 * s); n = random.randint(2, 3 + s)
        return _item("Toán", difficulty, semester, exam_type, "Luỹ thừa",
                     f"Giá trị của {a}^{n} là:", f"{a**n}",
                     [f"{a*n}", f"{a**(n-1) if n > 1 else a+1}", f"{a**n + a}"],
                     f"{a}^{n} là {a} nhân với chính nó {n} lần.")
    if kind == "power2":
        a = random.randint(2, 9); m = random.randint(2, 5); n = random.randint(1, 4)
        return _item("Toán", difficulty, semester, exam_type, "Luỹ thừa",
                     f"Viết {a}^{m} × {a}^{n} dưới dạng một luỹ thừa:", f"{a}^{m+n}",
                     [f"{a}^{m*n}", f"{a*a}^{m+n}", f"{a}^{m-n}"],
                     "Nhân hai luỹ thừa cùng cơ số: giữ cơ số, cộng số mũ.")
    if kind == "abs":
        a = random.randint(3, 20 * s)
        sign = random.choice([-1, 1])
        x = sign * a
        return _item("Toán", difficulty, semester, exam_type, "Số hữu tỉ",
                     f"Giá trị tuyệt đối |{x}| bằng:", f"{a}",
                     [f"{x}", f"0", f"{a+1}"],
                     "Giá trị tuyệt đối của một số là khoảng cách tới điểm 0, luôn không âm.")
    if kind == "ratio_x":
        a, b = random.randint(2, 9), random.randint(2, 9)
        while b == a:
            b = random.randint(2, 9)
        x = random.randint(2, 12 * s)
        d = b * x // a if (b * x) % a == 0 else None
        if d is None:
            x = a * random.randint(2, 6); d = b * x // a
        return _item("Toán", difficulty, semester, exam_type, "Tỉ lệ thức",
                     f"Tìm x biết {a}/{b} = {x}/{d}:", f"{x}",
                     [f"{d}", f"{x+1}", f"{a*b}"],
                     "Theo tính chất tỉ lệ thức: a×d = b×x nên x = a×d/b.",
                     f"x = {a}×{d}/{b} = {x}.")
    if kind == "ratio":
        a = random.randint(2, 9); b = random.randint(2, 9)
        total = (a + b) * random.randint(3, 15)
        part = total * a // (a + b)
        return _item("Toán", difficulty, semester, exam_type, "Tỉ số",
                     f"Chia {total} quyển vở theo tỉ lệ {a}:{b}. Phần thứ nhất có bao nhiêu quyển?",
                     f"{part}", [f"{total-part}", f"{part+5}", f"{total*a//100 if total*a//100 else part+2}"],
                     f"Tổng số phần là {a}+{b}={a+b}; một phần là {total}/{a+b}.")
    if kind == "sqrt":
        n = random.choice([4, 9, 16, 25, 36, 49, 64, 81, 100, 121, 144])
        r = int(n ** 0.5)
        return _item("Toán", difficulty, semester, exam_type, "Số vô tỉ – căn bậc hai",
                     f"Căn bậc hai số học của {n} là:", f"{r}",
                     [f"{n//2}", f"{r+1}", f"{r*r+1}"],
                     f"Số không âm mà bình phương bằng {n} là {r}.")
    if kind == "angle_sup":
        part = random.randint(15, 165)
        return _item("Toán", difficulty, semester, exam_type, "Góc",
                     f"Hai góc kề bù có tổng 180°. Một góc bằng {part}°, góc còn lại là:",
                     f"{180-part}°", [f"{part}°", f"{90-part}°" if part < 90 else f"{part+15}°", f"{360-part}°"],
                     "Hai góc kề bù cộng lại bằng 180°.")
    if kind == "triangle_angle":
        a = random.randint(30, 80); b = random.randint(30, 90)
        while a + b >= 170:
            b = random.randint(30, 70)
        c = 180 - a - b
        return _item("Toán", difficulty, semester, exam_type, "Tam giác",
                     f"Tam giác có hai góc lần lượt {a}° và {b}°. Góc thứ ba bằng:",
                     f"{c}°", [f"{a+b}°", f"{180-a}°", f"{c+10}°"],
                     "Tổng ba góc trong tam giác bằng 180°.")
    if kind == "prob_coin":
        return _item("Toán", difficulty, semester, exam_type, "Xác suất",
                     "Tung một đồng xu cân đối một lần. Xác suất xuất hiện mặt sấp là:",
                     "1/2", ["1/1", "1/4", "2/3"],
                     "Đồng xu có 2 mặt đều có khả năng như nhau.")
    if kind == "prob_dice":
        faces = random.choice([4, 6, 8, 12])
        return _item("Toán", difficulty, semester, exam_type, "Xác suất",
                     f"Gieo một con xúc xắc {faces} mặt cân đối. Xác suất xuất hiện mặt 1 là:",
                     f"1/{faces}", ["1/2", f"1/{faces-1}", f"{faces}/1"],
                     f"Có {faces} kết quả đồng khả năng, chỉ 1 kết quả thuận lợi.")
    if kind == "volume_box":
        a, b, c = random.randint(2, 12), random.randint(2, 12), random.randint(2, 12)
        return _item("Toán", difficulty, semester, exam_type, "Hình hộp chữ nhật",
                     f"Thể tích hình hộp chữ nhật có các cạnh {a} cm, {b} cm, {c} cm là:",
                     f"{a*b*c} cm³", [f"{2*(a*b+b*c+c*a)} cm³", f"{a*b*c+a} cm³", f"{a+b+c} cm³"],
                     "Thể tích hình hộp chữ nhật = dài × rộng × cao.")
    if kind == "surface_box":
        a, b, c = random.randint(2, 10), random.randint(2, 10), random.randint(2, 10)
        v = 2 * (a*b + b*c + c*a)
        return _item("Toán", difficulty, semester, exam_type, "Hình hộp chữ nhật",
                     f"Diện tích toàn phần hình hộp chữ nhật cạnh {a}, {b}, {c} là:",
                     f"{v}", [f"{a*b*c}", f"{2*(a+b+c)}", f"{v+10}"],
                     "Diện tích toàn phần = 2×(diện tích ba mặt kề nhau).")
    if kind == "int_ops":
        a = random.randint(3, 15 * s); b = random.randint(2, 12 * s); c = random.randint(2, 9)
        v = a + b * c
        return _item("Toán", difficulty, semester, exam_type, "Thứ tự thực hiện phép tính",
                     f"Giá trị của {a} + {b} × {c} là:", f"{v}",
                     [f"{(a+b)*c}", f"{v+5}", f"{a*b+c}"],
                     "Phép nhân, chia thực hiện trước phép cộng, trừ.")
    # mean / mean2
    n = random.choice([4, 5, 6])
    nums = [random.randint(2, 20 * s) for _ in range(n)]
    mean = sum(nums) / n
    mt = str(int(mean)) if mean == int(mean) else f"{mean:.1f}"
    return _item("Toán", difficulty, semester, exam_type, "Số trung bình cộng",
                 f"Điểm kiểm tra {n} bài: {', '.join(map(str, nums))}. Điểm trung bình cộng là:",
                 mt, [str(int(mean)+1), str(int(mean)-1) if mean >= 1 else "0", f"{sum(nums)}"],
                 f"Cộng tất cả ({sum(nums)}) rồi chia cho {n}.")


# =====================================================================
# NGỮ VĂN (kiến thức tiếng Việt + văn học lớp 7)
# =====================================================================
_VAN = {
    "HK1": [
        ("Từ ngữ", "Từ “khẩn trương” có nghĩa gần nhất với:", "nhanh chóng, gấp gáp", ["chậm chạp", "thong thả", "lề mề"], "“Khẩn trương” nghĩa là làm nhanh, gấp."),
        ("Từ ngữ", "Từ trái nghĩa với “hiền lành” là:", "dữ tợn", ["nhân hậu", "dịu dàng", "hiền hòa"], "Trái nghĩa của hiền lành là dữ tợn."),
        ("Từ ngữ", "Từ đồng nghĩa với “bảo vệ” là:", "giữ gìn", ["phá hoại", "bỏ mặc", "tàn phá"], "Giữ gìn ≈ bảo vệ."),
        ("Biện pháp tu từ", "Trong câu “Mặt trời xuống biển như hòn lửa”, biện pháp tu từ nổi bật là:", "so sánh", ["nhân hóa", "ẩn dụ", "hoán dụ"], "Dấu hiệu “như” gợi phép so sánh."),
        ("Biện pháp tu từ", "Trong câu “Cây dừa nghiêng mình soi bóng”, biện pháp tu từ nổi bật là:", "nhân hóa", ["so sánh", "ẩn dụ", "điệp ngữ"], "Cây dừa được gán hành động của người → nhân hóa."),
        ("Biện pháp tu từ", "“Ăn quả nhớ kẻ trồng cây” thuộc loại thành ngữ thể hiện:", "lòng biết ơn", ["sự lười biếng", "tính tham lam", "nỗi sợ hãi"], "Thành ngữ khuyên nhớ công ơn người đã giúp mình."),
        ("Từ ngữ", "Cặp từ đồng nghĩa là:", "to lớn – vĩ đại", ["to – nhỏ", "sáng – tối", "cao – thấp"], "“To lớn” và “vĩ đại” cùng chỉ kích thước lớn."),
        ("Ngữ pháp", "Cụm từ “học sinh giỏi” là một:", "cụm danh từ", ["cụm động từ", "cụm tính từ", "câu đơn"], "“Học sinh” là danh từ, “giỏi” bổ sung ý nghĩa → cụm danh từ."),
        ("Văn học", "Tác phẩm “Cô bé bán diêm” thuộc thể loại:", "truyện cổ tích hiện đại (truyện ngắn)", ["thơ trữ tình", "văn nghị luận", "kịch bản"], "Đây là truyện ngắn nổi tiếng của An-đéc-xen."),
        ("Văn học", "Nhân vật chính trong truyện “Cô bé bán diêm” là:", "một cô bé nghèo bán diêm trong đêm giao thừa", ["một hoàng tử", "một người thợ săn", "một bà tiên"], "Cô bé bán diêm sống trong cảnh nghèo khổ."),
        ("Từ ngữ", "Từ “dũng cảm” trái nghĩa với:", "nhút nhát", ["anh hùng", "gan dạ", "can trường"], "Dũng cảm ↔ nhút nhát."),
        ("Biện pháp tu từ", "Câu “Thuyền ta lái gió với buồm trăng” dùng biện pháp:", "ẩn dụ", ["so sánh", "nhân hóa", "điệp ngữ"], "“Buồm trăng” gọi cánh buồm bằng hình ảnh trăng → ẩn dụ."),
    ],
    "HK2": [
        ("Từ ngữ", "Từ “khiêm tốn” có nghĩa là:", "không khoe khoang, tự cao", ["kiêu ngạo", "hống hách", "phô trương"], "Khiêm tốn là đức tính không tự cao."),
        ("Từ ngữ", "Đồng nghĩa với “đoàn kết” là:", "sát cánh, chung sức", ["chia rẽ", "mâu thuẫn", "tách biệt"], "Đoàn kết nghĩa là cùng nhau chung sức."),
        ("Biện pháp tu từ", "Trong câu “Mặt trời đi qua trên lưng núi”, biện pháp nổi bật là:", "nhân hóa", ["so sánh", "ẩn dụ", "hoán dụ"], "Mặt trời được gán hành động đi → nhân hóa."),
        ("Ngữ pháp", "Câu “Học sinh lớp 7 chăm chỉ học tập.” thành phần chính gồm:", "chủ ngữ và vị ngữ", ["chỉ trạng ngữ", "chỉ bổ ngữ", "không có thành phần chính"], "Câu đơn có chủ ngữ “Học sinh lớp 7”, vị ngữ “chăm chỉ học tập”."),
        ("Văn học", "Thể loại của văn bản “Sống chết mặc bay” là:", "truyện ngắn", ["thơ tự do", "văn nghị luận", "truyền thuyết"], "Đây là truyện ngắn của Phạm Duy Tốn."),
        ("Từ ngữ", "Thành ngữ “một lòng một dạ” thể hiện:", "sự trung thành, đồng lòng", ["sự giả dối", "sự do dự", "sự ích kỷ"], "Một lòng một dạ = hết lòng, trung thành."),
        ("Ngữ pháp", "Từ “nhanh” trong câu “Bạn ấy chạy rất nhanh” là:", "tính từ (phó từ bổ nghĩa cho động từ)", ["danh từ", "động từ", "đại từ"], "“Nhanh” bổ nghĩa cho “chạy” → phó từ."),
        ("Văn học", "Tác giả của truyện “Chiếc lá cuối cùng” là:", "O. Henry", ["Nam Cao", "Nguyễn Du", "Tố Hữu"], "“Chiếc lá cuối cùng” của nhà văn Mỹ O. Henry."),
    ],
}

def gen_literature(difficulty, semester, exam_type):
    topic, q, correct, wrong, expl = random.choice(_VAN[semester])
    return _item("Ngữ văn", difficulty, semester, exam_type, topic, q, correct, wrong, expl)


# =====================================================================
# TIẾNG ANH
# =====================================================================
_EN_VOCAB = [
    ("apple", "quả táo", ["quả chuối", "quả cam", "quả nho"]),
    ("book", "quyển sách", ["cây bút", "cái bàn", "cái ghế"]),
    ("school", "trường học", ["bệnh viện", "chợ", "thư viện"]),
    ("happy", "vui vẻ", ["buồn bã", "tức giận", "mệt mỏi"]),
    ("big", "to lớn", ["nhỏ bé", "hẹp", "ngắn"]),
    ("river", "dòng sông", ["ngọn núi", "con đường", "cánh rừng"]),
    ("family", "gia đình", ["trường học", "bạn bè", "xóm làng"]),
    ("morning", "buổi sáng", ["buổi tối", "nửa đêm", "trưa nắng"]),
    ("teacher", "giáo viên", ["bác sĩ", "kĩ sư", "nông dân"]),
    ("garden", "khu vườn", ["công viên", "chợ", "siêu thị"]),
    ("window", "cửa sổ", ["cửa chính", "bức tường", "mái nhà"]),
    ("season", "mùa", ["ngày", "tuần", "tháng"]),
    ("weather", "thời tiết", ["khí hậu nóng", "mùa vụ", "địa hình"]),
    ("journey", "chuyến đi", ["nơi đến", "phương tiện", "hành lý"]),
    ("honest", "trung thực", ["gian dối", "nhút nhát", "hấp tấp"]),
]
_EN_GRAMMAR = [
    ("She ___ to school every day.", "goes", ["go", "going", "gone"], "Chủ ngữ số ít ngôi thứ ba số ít + động từ thường: thêm -s/-es ở hiện tại đơn."),
    ("They ___ playing football now.", "are", ["is", "am", "be"], "Hiện tại tiếp diễn: They + are + V-ing."),
    ("I have lived here ___ 2020.", "since", ["for", "from", "at"], "“since” + mốc thời gian; “for” + khoảng thời gian."),
    ("This book is ___ than that one.", "more interesting", ["interestinger", "most interesting", "interest"], "So sánh hơn với tính từ dài: more + adj + than."),
    ("You ___ brush your teeth twice a day.", "should", ["mustn't", "can't", "won't"], "should + V nguyên thể: đưa ra lời khuyên."),
    ("He ___ his homework yesterday.", "finished", ["finishes", "is finishing", "finish"], "“yesterday” → quá khứ đơn."),
    ("___ you like some tea?", "Would", ["Do", "Are", "Can"], "Would you like...? là cấu trúc mời lịch sự."),
    ("The cat is ___ the table.", "under", ["between", "behind of", "at"], "Con mèo ở dưới bàn → under."),
]

def gen_english(difficulty, semester, exam_type):
    if random.random() < 0.55:
        en, vn, wrong = random.choice(_EN_VOCAB)
        return _item("Tiếng Anh", difficulty, semester, exam_type, "Từ vựng",
                     f"Từ tiếng Anh “{en}” có nghĩa là gì?", vn, wrong,
                     f"Ghi nhớ nghĩa của từ “{en}”.")
    q, correct, wrong, expl = random.choice(_EN_GRAMMAR)
    return _item("Tiếng Anh", difficulty, semester, exam_type, "Ngữ pháp",
                 f"Điền từ thích hợp: {q}", correct, wrong, expl)


# =====================================================================
# KHOA HỌC TỰ NHIÊN
# =====================================================================
_KHTN_STATIC = {
    "HK1": [
        ("Hoá học", "Kí hiệu hoá học của nguyên tử oxygen là:", "O", ["Ox", "O2", "Og"], "Oxygen có kí hiệu là O."),
        ("Vật lý", "Đơn vị đo khối lượng trong hệ SI là:", "kilôgam (kg)", ["gam (g)", "tấn", "yến"], "Đơn vị SI của khối lượng là kilôgam."),
        ("Sinh học", "Đơn vị cấu tạo cơ bản của mọi cơ thể sống là:", "tế bào", ["mô", "cơ quan", "hệ cơ quan"], "Mọi cơ thể sống đều được cấu tạo từ tế bào."),
        ("Sinh học", "Bào quan chứa chất di truyền (DNA) trong tế bào nhân thực là:", "nhân tế bào", ["ti thể", "lục lạp", "không bào"], "Nhân chứa DNA điều khiển hoạt động sống."),
        ("Hoá học", "Nguyên tử gồm các hạt cơ bản:", "proton, neutron và electron", ["chỉ proton", "chỉ electron", "photon và neutron"], "Nguyên tử cấu tạo từ proton, neutron, electron."),
        ("Vật lý", "Dụng cụ dùng để đo tốc độ là:", "tốc kế", ["nhiệt kế", "lực kế", "am-pe kế"], "Tốc kế đo tốc độ chuyển động."),
        ("Sinh học", "Quá trình cây xanh chế tạo thức ăn nhờ ánh sáng mặt trời là:", "quang hợp", ["hô hấp", "thoát hơi nước", "tiêu hoá"], "Cây quang hợp để tổng hợp chất hữu cơ."),
    ],
    "HK2": [
        ("Vật lý", "Lực là nguyên nhân làm vật:", "thay đổi vận tốc hoặc biến dạng", ["tự đứng yên mãi", "mất khối lượng", "đổi màu"], "Lực tác dụng làm vật thay đổi chuyển động hoặc biến dạng."),
        ("Vật lý", "Đơn vị của lực trong hệ SI là:", "niutơn (N)", ["jun (J)", "oát (W)", "pascan (Pa)"], "Niutơn là đơn vị đo lực."),
        ("Sinh học", "Sinh vật nào sau đây là động vật ăn thịt?", "hổ", ["thỏ", "bò", "ngựa"], "Hổ săn mồi → động vật ăn thịt."),
        ("Hoá học", "Chất nào sau đây là đơn chất?", "khí oxygen (O₂)", ["nước (H₂O)", "khí carbon dioxide (CO₂)", "muối ăn (NaCl)"], "Đơn chất gồm một nguyên tố; hợp chất gồm từ hai nguyên tố."),
        ("Sinh học", "Môi trường sống của cá chép là:", "nước", ["đất", "không khí trên cạn", "trong thân cây"], "Cá chép sống trong nước."),
        ("Vật lý", "Khi tăng lực tác dụng lên vật đang trượt, vật sẽ:", "chuyển động nhanh dần (nếu lực cùng chiều chuyển động)", ["dừng lại ngay", "nhẹ đi", "đổi màu"], "Lực làm thay đổi vận tốc theo hướng của lực."),
    ],
}

def gen_science(difficulty, semester, exam_type):
    s = _scale(difficulty)
    roll = random.random()
    if roll < 0.35:
        # tốc độ = quãng đường / thời gian
        t = random.choice([2, 3, 4, 5, 6, 8, 10]) if s < 3 else random.choice([3, 4, 6, 8, 12, 15])
        v = random.randint(5, 20 * s)
        dist = v * t
        return _item("Khoa học tự nhiên", difficulty, semester, exam_type, "Tốc độ",
                     f"Một vật đi được {dist} m trong {t} s. Tốc độ của vật là:",
                     f"{v} m/s", [f"{dist+t} m/s", f"{dist//t + 5} m/s", f"{t} m/s"],
                     "Tốc độ = quãng đường ÷ thời gian.",
                     f"v = {dist}/{t} = {v} m/s.")
    if roll < 0.55:
        km = random.choice([2, 3, 5, 8, 12, 15])
        unit, mult, label = random.choice([("m", 1000, "kilômét sang mét"), ("cm", 100000, "kilômét sang xentimét")])
        return _item("Khoa học tự nhiên", difficulty, semester, exam_type, "Đơn vị đo",
                     f"Đổi {km} km ra {unit} ({label}):", f"{km*mult}",
                     [f"{km*100}", f"{km}", f"{km*mult+1000}"],
                     f"1 km = {mult} {unit}.")
    topic, q, correct, wrong, expl = random.choice(_KHTN_STATIC[semester])
    return _item("Khoa học tự nhiên", difficulty, semester, exam_type, topic, q, correct, wrong, expl)


# =====================================================================
# LỊCH SỬ VÀ ĐỊA LÝ
# =====================================================================
_SUDIA = {
    "HK1": [
        ("Lịch sử", "Nhà nước Văn Lang ra đời vào khoảng thời gian nào?", "Thế kỉ VII trước Công nguyên", ["Thế kỉ X sau Công nguyên", "Thế kỉ I", "Thế kỉ XIX"], "Văn Lang là nhà nước đầu tiên của người Việt cổ."),
        ("Lịch sử", "Ngô Quyền đánh bại quân Nam Hán trên sông Bạch Đằng vào năm:", "938", ["1010", "1288", "1789"], "Trận Bạch Đằng năm 938 mở đầu thời kỳ độc lập."),
        ("Lịch sử", "Lý Thái Tổ dời đô từ Hoa Lư ra Thăng Long vào năm:", "1010", ["938", "1225", "1802"], "Năm 1010, Lý Thái Tổ dời đô về Thăng Long."),
        ("Địa lý", "Thủ đô của Việt Nam là:", "Hà Nội", ["Huế", "Đà Nẵng", "TP. Hồ Chí Minh"], "Hà Nội là thủ đô của Việt Nam."),
        ("Địa lý", "Việt Nam nằm ở khu vực nào của châu Á?", "Đông Nam Á", ["Nam Á", "Tây Á", "Đông Á"], "Việt Nam thuộc Đông Nam Á."),
        ("Địa lý", "Châu lục lớn nhất thế giới theo diện tích là:", "Châu Á", ["Châu Phi", "Châu Âu", "Châu Mỹ"], "Châu Á lớn nhất cả về diện tích và dân số."),
        ("Địa lý", "Đại dương lớn nhất thế giới là:", "Thái Bình Dương", ["Đại Tây Dương", "Ấn Độ Dương", "Bắc Băng Dương"], "Thái Bình Dương là đại dương lớn nhất."),
    ],
    "HK2": [
        ("Địa lý", "Thủ đô của nước Pháp là:", "Paris", ["London", "Berlin", "Rome"], "Paris là thủ đô của Pháp."),
        ("Địa lý", "Dãy núi cao nhất thế giới nằm ở châu Á là:", "Himalaya", ["An-đét", "Alps", "Atlas"], "Himalaya có đỉnh Everest cao nhất thế giới."),
        ("Lịch sử", "Chiến thắng Điện Biên Phủ diễn ra vào năm:", "1954", ["1945", "1975", "1968"], "Chiến thắng Điện Biên Phủ năm 1954 kết thúc cuộc kháng chiến chống Pháp."),
        ("Lịch sử", "Cách mạng Tháng Tám thành công vào năm:", "1945", ["1954", "1975", "1930"], "Tháng 8/1945, Cách mạng Tháng Tám thành công."),
        ("Địa lý", "Sông dài nhất thế giới là:", "sông Nin (Nile)", ["sông Amazon", "sông Mê Kông", "sông Trường Giang"], "Sông Nin dài khoảng 6.650 km."),
        ("Địa lý", "Đồng bằng lớn nhất của Việt Nam ở miền Nam là:", "Đồng bằng sông Cửu Long", ["Đồng bằng sông Hồng", "Đồng bằng ven biển miền Trung", "Cao nguyên"], "Đồng bằng sông Cửu Long là vựa lúa lớn nhất nước."),
    ],
}

def gen_history_geo(difficulty, semester, exam_type):
    topic, q, correct, wrong, expl = random.choice(_SUDIA[semester])
    return _item("Lịch sử và Địa lý", difficulty, semester, exam_type, topic, q, correct, wrong, expl)


# =====================================================================
# TIN HỌC
# =====================================================================
def gen_it(difficulty, semester, exam_type):
    s = _scale(difficulty)
    kind = random.choice(["binary", "bytes", "file", "hardware", "algorithm"])
    if kind == "binary":
        n = random.randint(3, 15 * s)
        return _item("Tin học", difficulty, semester, exam_type, "Hệ nhị phân",
                     f"Số thập phân {n} đổi sang hệ nhị phân là:", bin(n)[2:],
                     [bin(n+1)[2:], bin(n-1)[2:] if n > 1 else "0", bin(n*2)[2:]],
                     "Chia liên tiếp cho 2, đọc phần dư ngược lại.")
    if kind == "bytes":
        n = random.choice([2, 4, 8, 16, 32, 64])
        return _item("Tin học", difficulty, semester, exam_type, "Đơn vị lưu trữ",
                     f"{n} KB bằng bao nhiêu byte (1 KB = 1024 byte)?", f"{n*1024}",
                     [f"{n*1000}", f"{n*512}", f"{n*2048}"])
    if kind == "file":
        ext, name = random.choice([(".docx", "tài liệu văn bản"), (".xlsx", "bảng tính"),
                                   (".png", "hình ảnh"), (".mp3", "âm thanh"), (".zip", "tập tin nén")])
        return _item("Tin học", difficulty, semester, exam_type, "Tập tin",
                     f"Phần mở rộng “{ext}” thường dùng cho loại tập tin nào?", name,
                     ["chương trình chạy", "nén dữ liệu", "phông chữ"])
    if kind == "hardware":
        q, correct, wrong = random.choice([
            ("Bộ phận nào được coi là “bộ não” của máy tính?", "CPU", ["RAM", "Ổ cứng", "Màn hình"]),
            ("Thiết bị nào dùng để nhập dữ liệu bằng giọng nói?", "microphone", ["máy in", "loa", "màn hình"]),
            ("RAM có đặc điểm nào?", "mất dữ liệu khi tắt nguồn", ["lưu trữ vĩnh viễn", "chỉ đọc", "tốc độ chậm nhất"]),
        ])
        return _item("Tin học", difficulty, semester, exam_type, "Phần cứng", q, correct, wrong)
    # thuật toán: tính tổng
    n = random.randint(5, 20 * s)
    total = n * (n + 1) // 2
    return _item("Tin học", difficulty, semester, exam_type, "Thuật toán",
                 f"Thuật toán cộng các số từ 1 đến {n} cho kết quả:", f"{total}",
                 [f"{total+n}", f"{n*n}", f"{total-5}"],
                 "Tổng 1+2+...+n = n×(n+1)/2.")


# =====================================================================
# CÔNG NGHỆ
# =====================================================================
_TECH = [
    ("Dụng cụ nào dùng để đo chiều dài trong gia đình/xưởng?", "Thước dây", ["Búa", "Kìm", "Tua vít"], "Thước dây dùng đo chiều dài."),
    ("Vật liệu nào có nguồn gốc từ thực vật?", "Gỗ", ["Thép", "Nhựa", "Thủy tinh"], "Gỗ lấy từ cây."),
    ("Để tiết kiệm điện, việc làm nào hợp lí nhất?", "Tắt thiết bị khi không sử dụng", ["Bật đèn cả ngày", "Để tủ lạnh mở cửa", "Sạc pin liên tục"], "Tắt thiết bị khi không dùng giúp tiết kiệm điện."),
    ("Biện pháp an toàn khi dùng dao trong bếp là:", "Cắt xa tay, để dao nơi an toàn sau khi dùng", ["Vung dao khi đùa giỡn", "Để dao ở mép bàn", "Đưa dao cho bạn bằng lưỡi dao"], "Dùng dao an toàn tránh xa cơ thể."),
    ("Loại phân nào cung cấp đạm cho cây trồng?", "phân đạm (urê)", ["phân lân", "phân kali", "vôi"], "Phân đạm bổ sung nitơ cho cây."),
    ("Đèn LED có ưu điểm nổi bật nào?", "tiết kiệm điện và bền", ["tốn điện hơn đèn sợi đốt", "sinh nhiều nhiệt", "ánh sáng yếu"], "LED tiết kiệm điện, tuổi thọ cao."),
]

def gen_tech(difficulty, semester, exam_type):
    q, correct, wrong, expl = random.choice(_TECH)
    return _item("Công nghệ", difficulty, semester, exam_type, "Công nghệ đời sống", q, correct, wrong, expl)


# =====================================================================
# GDCD
# =====================================================================
_CIVIC = {
    "HK1": [
        ("Quyền công dân", "Quyền cơ bản của công dân được quy định trong văn bản nào?", "Hiến pháp", ["Nội quy lớp học", "Thông báo của trường", "Tin nhắn cá nhân"], "Hiến pháp là luật cơ bản của Nhà nước."),
        ("Nghĩa vụ học tập", "Học sinh có nghĩa vụ nào sau đây?", "Học tập và rèn luyện", ["Nghỉ học tùy ý", "Không cần làm bài tập", "Chỉ chơi mà không học"], "Luật Giáo dục quy định người học phải học tập, rèn luyện."),
        ("Tôn trọng người khác", "Hành vi nào thể hiện tôn trọng quyền người khác?", "Lắng nghe ý kiến của bạn khi thảo luận", ["Ngắt lời liên tục", "Áp đặt ý kiến của mình", "Chế giễu bạn"], "Tôn trọng quyền phát biểu của người khác."),
    ],
    "HK2": [
        ("Ứng phó tình huống", "Khi thấy bạn bị bắt nạt, em nên:", "Báo cho thầy cô/người lớn để can thiệp an toàn", ["Đứng nhìn và quay phim", "Tham gia bắt nạt", "Bỏ mặc"], "Bảo vệ bạn bè bằng cách báo người lớn."),
        ("Hợp tác", "Hợp tác với bạn bè giúp em:", "hoàn thành công việc tốt hơn và học được nhiều điều", ["chỉ làm chậm tiến độ", "không có lợi gì", "mất thời gian vô ích"], "Hợp tác phát huy sức mạnh tập thể."),
        ("Quyền trẻ em", "Trẻ em có quyền nào sau đây?", "được học tập, vui chơi và được bảo vệ", ["phải lao động nặng nhọc", "không được đi học", "bị phân biệt đối xử"], "Công ước về quyền trẻ em bảo vệ các quyền này."),
    ],
}

def gen_civic(difficulty, semester, exam_type):
    topic, q, correct, wrong, expl = random.choice(_CIVIC[semester])
    return _item("GDCD", difficulty, semester, exam_type, topic, q, correct, wrong, expl)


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


def generate_for(subject, difficulty, semester, exam_type, count):
    fn = GENERATORS.get(subject)
    if not fn:
        return []
    return [fn(difficulty, semester, exam_type) for _ in range(count)]


def generate_pool(subjects, difficulties, semester, exam_type, per_subject=120):
    """Sinh một kho đề lớn theo môn/học kỳ/loại đề để lọc thành các bộ đề."""
    pool = []
    for subject in subjects:
        for _ in range(per_subject):
            difficulty = random.choice(difficulties)
            pool.extend(generate_for(subject, difficulty, semester, exam_type, 1))
    return pool

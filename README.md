# ZALO STUDY BOT – lớp 7

## Chức năng
- Chạy lịch mỗi 2 giờ (APScheduler).
- Chọn đủ 40 bộ theo cơ cấu môn trong `config.py`.
- Phân bổ cấp độ Dễ / Khá / Khó / Siêu khó.
- Chống trùng bằng SHA-256 và SQLite.
- Tạo một PDF tổng hợp 40 bộ đề, có mục lục, đáp án và lời giải.
- Upload PDF thật lên Zalo OA và gửi tệp đính kèm qua OA OpenAPI.
- Ghi lịch sử thành công/thất bại.

## Tự động lấy đề từ nhiều nguồn (đã cài sẵn)
Mỗi chu kỳ, bot tự gom đề theo thứ tự:
1. Ngân hàng local `data/questions.json` (đề bạn tự nhập).
2. Các API mở trong `question_sources.py`: Open Trivia DB (opentdb.com), The Trivia API (the-trivia-api.com), JService (jservice.io), QuizAPI (quizapi.io, cần `QUIZAPI_KEY`) và mọi URL JSON thêm qua biến `EXTRA_SOURCE_URLS` (cách nhau dấu phẩy, định dạng giống `questions.json`) — muốn thêm nguồn mới chỉ cần dán link JSON vào biến này, không sửa code.
3. Bộ sinh đề tự biên soạn theo chương trình lớp 7 (`generated_questions.py`) cho các môn còn thiếu, để luôn đủ 40 bộ.

Chỉ dùng API công khai được phép truy cập; mỗi câu đều ghi `source`. Không scrape website cần đăng nhập/CAPTCHA.
Biến cấu hình: `ENABLE_OPEN_SOURCES=true/false`, `GENERATE_FALLBACK=true/false`, `FETCH_TIMEOUT=15`, `EXTRA_SOURCE_URLS=`, `QUIZAPI_KEY=`.

## Quan trọng trước khi chạy
1. Đây là bản khung chạy bằng Zalo Official Account OpenAPI, không phải token tài khoản Zalo cá nhân.
2. Tạo OA/app, cấp quyền API nhắn tin và tải tệp; lấy access token theo hướng dẫn chính thức của Zalo.
3. Người nhận phải là người dùng mà OA được phép tương tác; tuân thủ điều kiện/quota gửi tin của Zalo.
4. Tạo `.env` từ `.env.example`, điền token và user ID được phép nhận.
5. Cài font DejaVu Sans trên Linux nếu chưa có: `sudo apt-get install fonts-dejavu-core`.
6. Cài thư viện: `pip install -r requirements.txt`.
7. Điền ngân hàng đề vào `data/questions.json` theo schema bên dưới.
8. Chạy thử thủ công trước: `python -c "from scheduler import run_cycle; run_cycle()"`.
9. Khi đã kiểm tra xong: `python main.py`.
10. Dùng systemd hoặc Docker trên VPS để tự khởi động lại khi máy chủ reboot.

## Schema một câu hỏi / một bộ đề
Mỗi object là một bộ đề độc lập:
```json
{
  "subject": "Toán",
  "difficulty": "Khá",
  "title": "Tên bộ đề",
  "question": "Nội dung câu hỏi hoặc đề bài",
  "options": ["A", "B", "C", "D"],
  "answer": "Đáp án",
  "explanation": "Giải thích ngắn",
  "solution": "Lời giải chi tiết",
  "source": "Tên nguồn hoặc tự biên soạn"
}
```
Có thể bỏ `options`, `explanation`, `solution`, `title`; nhưng cần `subject`, `difficulty`, `question`, `answer`.
Tên môn và cấp độ phải khớp cấu hình trong `config.py`.

## Nguồn đề và chống trùng
- Chỉ dùng API mở được phép và tài liệu có quyền sử dụng; không scrape vượt rào đăng nhập/CAPTCHA.
- Trường `source` lưu xuất xứ để kiểm tra quyền sử dụng.
- Chống trùng hiện tại dựa trên nội dung câu hỏi + môn + độ khó. Nếu muốn chống trùng gần nghĩa, có thể bổ sung embedding/similarity ở phiên bản sau.
- Ngân hàng mẫu chỉ có 2 câu minh họa; bot tự bổ sung từ các nguồn API mở và bộ sinh đề lớp 7 nên vẫn gửi đủ 40 bộ, đồng thời chống trùng bằng SHA-256 + SQLite.

## Lưu ý giới hạn Zalo
- Tài liệu OA hiện nêu upload file PDF/DOC/DOCX/CSV tối đa 5 MB và quota upload 5.000 request/tháng.
- File đã upload và gửi có thời hạn lưu trên máy chủ Zalo tối đa 7 ngày.
- Mỗi chu kỳ gộp 40 bộ vào một PDF để tiết kiệm quota.
- Kiểm tra quota, chính sách loại tin và quyền OA trước khi vận hành thật.
- Token có thể hết hạn/thu hồi: cần quy trình cấp mới hoặc refresh theo tài liệu Zalo; không đưa token lên GitHub.

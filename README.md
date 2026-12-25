# ZALO STUDY BOT – lớp 7

## Chức năng
- Chạy lịch mỗi 2 giờ (APScheduler).
- Chọn đủ 40 bộ theo cơ cấu môn trong `config.py`.
- Phân bổ cấp độ Dễ / Khá / Khó / Siêu khó.
- Chống trùng bằng SHA-256 và SQLite.
- Tạo một PDF tổng hợp 40 bộ đề, có mục lục, đáp án và lời giải.
- Gửi PDF vào NHÓM Zalo bằng Zalo Bot Platform API (`sendFile`, token bot + chat_id nhóm).
- Ghi lịch sử thành công/thất bại.

## Bot nhóm Zalo Bot Creator (không phải Zalo OA)
Bot được tạo từ tiện ích **Zalo Bot Creator/Manager**: tìm OA "Zalo Bot Manager" trong Zalo → menu chat → "Tạo bot" → đặt tên bắt đầu bằng chữ "Bot" → Zalo gửi **Bot Token** dạng `<số>:<chuỗi bí mật>`.
- Link mời vào nhóm chỉ dùng để thêm bot vào nhóm. Bot gửi tin vào nhóm bằng **chat_id của nhóm**, không dùng link mời.
- Biến môi trường cần trên Render: `ZALO_BOT_TOKEN`, `ZALO_WEBHOOK_SECRET_TOKEN`, `ZALO_GROUP_CHAT_ID`. Đừng gửi token/secret qua chat/GitHub; coi như mật khẩu, chỉ điền trong Render Environment.
- Tài liệu API: https://bot.zaloplatforms.com/en/docs/apis/sendFile/ (gửi file PDF vào nhóm, tối đa 50MB).

## Lấy Chat ID nhóm qua Webhook (không dùng getUpdates)
Khi bot đã có Webhook, Zalo trả lỗi 400 cho API `getUpdates` ("You cannot use this API while a webhook is set"). **Giữ nguyên Webhook đang hoạt động — không xóa Webhook để dùng polling.** Bot lấy Chat ID theo cách sau:

1. Trong Zalo Bot Creator/Manager, đặt (hoặc giữ nguyên) Webhook URL là `https://bot-zalo-xlh4.onrender.com/webhook` và đặt Secret Token cho Webhook.
2. Trên Render Environment, điền `ZALO_WEBHOOK_SECRET_TOKEN` với giá trị **khớp hệt** Secret Token ở bước 1, cùng `ZALO_BOT_TOKEN` của bot. Giá trị secret chỉ nằm trên Render/Zalo, không nằm trong Git.
3. Mở `https://bot-zalo-xlh4.onrender.com/get-group-id`. Trang này chỉ đọc Chat ID đã được Webhook lưu trong SQLite, không gọi `getUpdates`.
4. Vào nhóm Zalo đã có bot, **@mention bot** và gửi một tin (ví dụ `@Bot gửi đề`). Webhook sẽ lưu Chat ID nhóm.
5. Tải lại trang `/get-group-id` (nút "Tải lại / Quét lại nhóm"), copy Chat ID của nhóm rồi điền vào `ZALO_GROUP_CHAT_ID` trên Render và Save.
6. Sau khi Render deploy lại, có thể đặt tạm `SEND_ON_START=true` để gửi thử một đợt PDF, rồi đổi về `false` để tránh gửi lại lúc khởi động.

Endpoint `POST /webhook` kiểm tra header `X-Bot-Api-Secret-Token` bằng so sánh an toàn (`hmac.compare_digest`); sai/thiếu secret sẽ bị trả 401. Trang `/get-group-id` không hiển thị bất kỳ phần nào của Bot Token hay Secret Token.

## Tự động lấy đề từ nhiều nguồn (đã cài sẵn)
Mỗi chu kỳ, bot tự gom đề theo thứ tự:
1. Ngân hàng local `data/questions.json` (đề bạn tự nhập).
2. Các API mở trong `question_sources.py`: Open Trivia DB (opentdb.com), The Trivia API (the-trivia-api.com), JService (jservice.io), QuizAPI (quizapi.io, cần `QUIZAPI_KEY`) và mọi URL JSON thêm qua biến `EXTRA_SOURCE_URLS` (cách nhau dấu phẩy, định dạng giống `questions.json`) — muốn thêm nguồn mới chỉ cần dán link JSON vào biến này, không sửa code.
3. Bộ sinh đề tự biên soạn theo chương trình lớp 7 (`generated_questions.py`) cho các môn còn thiếu, để luôn đủ 40 bộ.

Chỉ dùng API công khai được phép truy cập; mỗi câu đều ghi `source`. Không scrape website cần đăng nhập/CAPTCHA.
Biến cấu hình: `ENABLE_OPEN_SOURCES=true/false`, `GENERATE_FALLBACK=true/false`, `FETCH_TIMEOUT=15`, `EXTRA_SOURCE_URLS=`, `QUIZAPI_KEY=`.

## Quan trọng trước khi chạy
1. Đây là bot Zalo Bot Creator (Zalo Bot Platform), không phải Zalo OA và không phải token tài khoản cá nhân.
2. Tạo bot trong Zalo Bot Manager, lấy Bot Token dạng `<số>:<chuỗi>`, thêm bot vào nhóm bằng link mời.
3. Điền `ZALO_BOT_TOKEN` và `ZALO_WEBHOOK_SECRET_TOKEN` trên Render (secret phải khớp với Secret Token Webhook ở Zalo), đặt Webhook URL là `https://bot-zalo-xlh4.onrender.com/webhook`, rồi @mention bot trong nhóm và mở `/get-group-id` để lấy Chat ID, sau đó điền `ZALO_GROUP_CHAT_ID`.
4. Tạo `.env` từ `.env.example` khi chạy local, điền các biến trên.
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
- Zalo Bot Platform `sendFile`: PDF tối đa 50MB khi upload trực tiếp; mỗi lần gửi tính vào quota tin nhắn tháng của bot.
- Mỗi chu kỳ gộp 40 bộ vào một PDF để tiết kiệm quota.
- Token bot coi như mật khẩu: không đưa lên GitHub/chat công khai; khi lộ hãy tạo lại bot/token mới trong Zalo Bot Manager.

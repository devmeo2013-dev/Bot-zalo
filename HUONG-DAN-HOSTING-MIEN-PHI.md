# Chạy Zalo Study Bot 24/7 MIỄN PHÍ

Bot cần 3 thứ trước khi gửi được: (1) Zalo OA Access Token + User ID, (2) đủ 40 đề mới/chu kỳ trong `data/questions.json`, (3) máy chạy liên tục.

## Phương án A — Render Free (dễ nhất, ~5 phút, không cần thẻ)
> Lưu ý thật: Render Free Web Service ngủ sau ~15 phút không có truy cập và chỉ chạy 750 giờ/tháng. Bot vẫn chạy được nếu bạn (hoặc cronjob miễn phí như cron-job.org) ping URL mỗi 10-14 phút để đánh thức. File SQLite (chống trùng) trên Render Free là tạm thời — khi redeploy có thể mất lịch sử đã gửi.

1. Tạo tài khoản GitHub (nếu chưa có) và tạo repo mới, upload toàn bộ thư mục này lên.
2. Vào render.com -> New -> Blueprint (hoặc Web Service) -> chọn repo. Render tự đọc `render.yaml` (plan: free).
3. Điền biến môi trường: `ZALO_ACCESS_TOKEN`, `ZALO_USER_ID` (xem `.env.render.example`). Giữ `FONT_PATH=assets/fonts/DejaVuSans.ttf`.
4. Bổ sung đủ đề vào `data/questions.json` (tối thiểu 40 bộ đúng cơ cấu: Toán 8, Ngữ văn 8, Tiếng Anh 8, KHTN 6, Lịch sử và Địa lý 4, Tin học 2, Công nghệ 2, GDCD 2; mỗi môn nên có đủ 4 mức Dễ/Khá/Khó/Siêu khó).
5. Deploy -> mở URL của bot (vd: https://zalo-study-bot.onrender.com/) thấy chữ "Zalo Study Bot is running" là sống.
6. Đánh thức 24/7: tạo cronjob miễn phí (cron-job.org) ping URL trên mỗi 10 phút. Tùy chọn: đặt `SEND_ON_START=true` nếu muốn gửi ngay khi bot khởi động lại.

## Phương án B — Oracle Cloud Always Free (24/7 thật, không ngủ)
1. Đăng ký cloud.oracle.com (Always Free, cần thẻ để xác thực nhưng không trừ tiền nếu dùng gói free).
2. Tạo VM Ubuntu (ARM Ampere 1-2 OCPU / 6-12GB hoặc x86 Micro), mở cổng 22.
3. Trên VM: `git clone <repo-cua-ban> && cd ZALO-STUDY-BOT && bash install.sh`
4. Điền `.env` (token + user id + FONT_PATH=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf), bổ sung `data/questions.json`.
5. Chạy thử: `.venv/bin/python -c "from scheduler import run_cycle; run_cycle()"`
6. Bật 24/7: `sudo systemctl start zalo-study-bot` (đã có sẵn file service, tự chạy lại khi reboot).

## Lấy Zalo OA Token
1. Vào oa.zalo.me tạo Official Account + App, cấp quyền nhắn tin/gửi file.
2. Lấy Access Token theo tài liệu OA OpenAPI của Zalo; User ID là ID người nhận đã tương tác với OA.
3. Không commit token lên GitHub — chỉ điền trong Environment Variables (Render) hoặc file `.env` trên VM (đã có trong .gitignore).

## Kiểm tra nhanh
- Xem log Render: mục Logs của service.
- Bot báo "Chưa đủ đề mới" = ngân hàng đề chưa đủ 40 bộ/chu kỳ — bổ sung thêm đề rồi redeploy.
- PDF > 5MB sẽ bị bot chặn theo giới hạn upload của Zalo OA.

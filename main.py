import html
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from apscheduler.schedulers.blocking import BlockingScheduler
from config import INTERVAL_HOURS, SEND_ON_START, ZALO_BOT_TOKEN


def _page(title, body):
    return (
        "<!doctype html><html lang='vi'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{html.escape(title)}</title>"
        "<style>body{font-family:system-ui,Arial;max-width:760px;margin:32px auto;padding:0 16px;line-height:1.6}"
        "code{background:#eef2f7;padding:2px 6px;border-radius:4px;word-break:break-all}"
        ".box{border:1px solid #d0d7de;border-radius:8px;padding:16px;margin:16px 0}"
        "button{padding:10px 18px;font-size:16px;cursor:pointer}</style></head>"
        f"<body><h2>{html.escape(title)}</h2>{body}</body></html>"
    ).encode("utf-8")


class Health(BaseHTTPRequestHandler):
    def _send(self, body, ctype="text/plain; charset=utf-8", code=200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/get-group-id"):
            self._send(self._group_id_page(), "text/html; charset=utf-8")
            return
        self._send(b"Zalo Study Bot is running")

    def _group_id_page(self):
        token = ZALO_BOT_TOKEN
        if not token:
            return _page(
                "Lấy chat_id nhóm Zalo",
                "<div class='box'><p>Bot chưa có <code>ZALO_BOT_TOKEN</code> trên Render.</p>"
                "<p>Hãy vào Render &gt; Bot-zalo &gt; Environment, điền token bot (dạng <code>số:chuỗi</code>) "
                "rồi lưu lại, chờ deploy xong rồi mở lại trang này.</p></div>",
            )
        chats_html = ""
        try:
            from zalo_api import find_group_chats
            chats = find_group_chats(token)
            if chats:
                items = "".join(
                    f"<div class='box'><b>Chat ID:</b> <code>{html.escape(c['chat_id'])}</code><br>"
                    f"Loại: {html.escape(c.get('type') or '(không rõ)')}"
                    + (f"<br>Tên nhóm: {html.escape(c['title'])}" if c.get("title") else "")
                    + (f"<br>Tin gần nhất: {html.escape(c['text'])}" if c.get("text") else "")
                    + "</div>"
                    for c in chats
                )
                chats_html = (
                    "<p>Tìm thấy các cuộc trò chuyện sau. Copy <b>Chat ID</b> của nhóm bạn vào biến "
                    "<code>ZALO_GROUP_CHAT_ID</code> trên Render rồi bấm Save.</p>" + items
                )
            else:
                chats_html = (
                    "<div class='box'><p>Chưa thấy tin nhắn nào của bot.</p>"
                    "<p>1) Mở nhóm Zalo có bot. &nbsp; 2) <b>@mention bot</b> và gửi một câu, ví dụ: "
                    "<code>@Bot gửi đề</code>. &nbsp; 3) Quay lại trang này và bấm nút tải lại bên dưới.</p></div>"
                )
        except Exception as exc:
            chats_html = (
                f"<div class='box'><p>Lỗi khi gọi Zalo Bot API: {html.escape(str(exc))}</p>"
                "<p>Kiểm tra lại token bot có đúng dạng <code>số:chuỗi</code> không.</p></div>"
            )
        return _page(
            "Lấy chat_id nhóm Zalo",
            chats_html
            + "<form method='get'><button type='submit'>Tải lại / Quét lại nhóm</button></form>"
            + "<p>Link mời vào nhóm chỉ dùng để thêm bot vào nhóm; bot gửi tin vào nhóm bằng Chat ID ở trên.</p>",
        )

    def log_message(self, *a):
        pass


def start_health_server():
    port = int(os.getenv("PORT", "0") or 0)
    if port:
        HTTPServer(("0.0.0.0", port), Health).serve_forever()


def main():
    if INTERVAL_HOURS < 2:
        raise ValueError("Đặt chu kỳ tối thiểu 2 giờ để tránh gửi quá dày.")
    threading.Thread(target=start_health_server, daemon=True).start()
    scheduler = BlockingScheduler(timezone="Asia/Ho_Chi_Minh")
    from scheduler import run_cycle
    scheduler.add_job(run_cycle, "interval", hours=INTERVAL_HOURS, id="send_exam_bundle", max_instances=1, coalesce=True, misfire_grace_time=900)
    print(f"Zalo Study Bot đang chạy: mỗi {INTERVAL_HOURS} giờ.", flush=True)
    if SEND_ON_START:
        run_cycle()
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Đã dừng bot.")


if __name__ == "__main__":
    main()

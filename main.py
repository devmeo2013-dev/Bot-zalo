import hmac
import html
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

from apscheduler.schedulers.blocking import BlockingScheduler

import config
from config import INTERVAL_HOURS, SEND_ON_START

# Giới hạn kích thước payload Webhook để tránh payload quá lớn.
MAX_WEBHOOK_BODY_BYTES = 256 * 1024

# Bộ đếm chẩn đoán tối thiểu trong bộ nhớ (chỉ đếm số lượt, không chứa
# secret/token/payload) để người vận hành biết Webhook có tới nơi không.
_WEBHOOK_DIAG = {
    "total": 0,
    "auth_ok": 0,
    "auth_fail": 0,
    "saved": 0,
    "no_chat": 0,
    "bad_json": 0,
    "last_event": "",
    "last_at": "",
}


def _page(title, body):
    return (
        "<!doctype html><html lang='vi'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{html.escape(title)}</title>"
        "<style>body{font-family:system-ui,Arial;max-width:760px;margin:32px auto;padding:0 16px;line-height:1.6}"
        "code{background:#eef2f7;padding:2px 6px;border-radius:4px;word-break:break-all}"
        ".box{border:1px solid #d0d7de;border-radius:8px;padding:16px;margin:16px 0}"
        "button{padding:10px 18px;font-size:16px;cursor:pointer}"
        ".hint{color:#555}</style></head>"
        f"<body><h2>{html.escape(title)}</h2>{body}</body></html>"
    ).encode("utf-8")


def _extract_chat(payload):
    """Trích xuất (chat_id, chat_type, title, text) từ payload Webhook.

    Hỗ trợ các biến thể thường gặp: message.chat.id / message.chat_id /
    chat.id / chat_id ở gốc. Trả chat_id dạng chuỗi, rỗng nếu không có.
    """
    if not isinstance(payload, dict):
        return "", "", "", ""
    message = payload.get("message") if isinstance(payload.get("message"), dict) else {}
    chat = {}
    for container in (message.get("chat"), payload.get("chat")):
        if isinstance(container, dict) and container:
            chat = container
            break
    chat_id = ""
    for candidate in (
        chat.get("id"),
        message.get("chat_id"),
        payload.get("chat_id"),
    ):
        if candidate is not None and str(candidate).strip():
            chat_id = str(candidate).strip()
            break
    # Tài liệu Zalo Bot Platform: chat.chat_type = PRIVATE/GROUP; hỗ trợ thêm chat.type cũ.
    chat_type = str(chat.get("chat_type") or chat.get("type") or message.get("chat_type") or payload.get("chat_type") or "")
    title = str(chat.get("title") or chat.get("name") or message.get("title") or payload.get("title") or "")
    text = str(message.get("text") or message.get("caption") or payload.get("text") or "")
    return chat_id, chat_type, title, text


def _event_label(payload):
    """Nhãn loại sự kiện tối thiểu để ghi log (không dump payload)."""
    if not isinstance(payload, dict):
        return "unknown"
    for key in ("event_name", "event", "type", "update_type"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:50]
    if isinstance(payload.get("message"), dict):
        return "message"
    return "unknown"


class Health(BaseHTTPRequestHandler):
    def _send(self, body, ctype="text/plain; charset=utf-8", code=200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, obj, code=200):
        self._send(json.dumps(obj).encode("utf-8"), "application/json", code)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/get-group-id":
            self._send(self._group_id_page(), "text/html; charset=utf-8")
            return
        if path == "/webhook":
            self._send(b"Method Not Allowed", code=405)
            return
        self._send(b"Zalo Study Bot is running")

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/webhook":
            self._send(b"Not Found", code=404)
            return
        self._handle_webhook()

    # Các phương thức khác trên /webhook trả 405, tránh hiểu nhầm là 404.
    def do_PUT(self):
        self._reject_method()

    def do_PATCH(self):
        self._reject_method()

    def do_DELETE(self):
        self._reject_method()

    def _reject_method(self):
        if urlparse(self.path).path == "/webhook":
            self._send(b"Method Not Allowed", code=405)
        else:
            self._send(b"Not Found", code=404)

    def _handle_webhook(self):
        _WEBHOOK_DIAG["total"] += 1
        expected = (config.ZALO_WEBHOOK_SECRET_TOKEN or "").strip()
        provided = (self.headers.get("X-Bot-Api-Secret-Token") or "").strip()
        if not expected or not provided or not hmac.compare_digest(provided, expected):
            # Không tiết lộ giá trị kỳ vọng, không ghi header vào log.
            _WEBHOOK_DIAG["auth_fail"] += 1
            print("Webhook: xác thực Secret Token thất bại.", flush=True)
            self._send_json({"ok": False}, code=401)
            return
        _WEBHOOK_DIAG["auth_ok"] += 1

        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length < 0 or length > MAX_WEBHOOK_BODY_BYTES:
            _WEBHOOK_DIAG["bad_json"] += 1
            self._send_json({"ok": False}, code=400)
            return
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except (ValueError, UnicodeDecodeError):
            _WEBHOOK_DIAG["bad_json"] += 1
            self._send_json({"ok": False}, code=400)
            return
        if not isinstance(payload, dict):
            _WEBHOOK_DIAG["bad_json"] += 1
            self._send_json({"ok": False}, code=400)
            return

        chat_id, chat_type, title, text = _extract_chat(payload)
        from datetime import datetime, timezone

        _WEBHOOK_DIAG["last_event"] = _event_label(payload)
        _WEBHOOK_DIAG["last_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if chat_id:
            try:
                from webhook_store import save_chat

                save_chat(chat_id, chat_type, title, text)
                _WEBHOOK_DIAG["saved"] += 1
            except Exception:
                # Lỗi lưu trữ không được làm chết HTTP server; vẫn trả 200
                # để Zalo không retry vô hạn, nhưng ghi log tối thiểu.
                print("Webhook: lỗi khi lưu Chat ID vào SQLite.", flush=True)
        else:
            _WEBHOOK_DIAG["no_chat"] += 1
            print(f"Webhook: nhận sự kiện {_event_label(payload)} không có chat_id.", flush=True)
        self._send_json({"ok": True}, code=200)

    def _group_id_page(self):
        # Chỉ đọc Chat ID đã được Webhook lưu trong SQLite.
        # Tuyệt đối không gọi getUpdates ở trang này.
        try:
            from webhook_store import list_chats

            chats = list_chats()
        except Exception:
            chats = []

        if chats:
            items = "".join(
                "<div class='box'>"
                f"<b>Chat ID:</b> <code>{html.escape(str(c.get('chat_id') or ''))}</code><br>"
                f"Loại: {html.escape(str(c.get('chat_type') or 'unknown'))}"
                + (f"<br>Tên nhóm: {html.escape(str(c.get('title') or ''))}" if c.get("title") else "")
                + (f"<br>Tin gần nhất: {html.escape(str(c.get('last_message_text') or ''))}" if c.get("last_message_text") else "")
                + (f"<br>Nhận lúc (UTC): {html.escape(str(c.get('updated_at') or c.get('received_at') or ''))}" if (c.get("updated_at") or c.get("received_at")) else "")
                + "</div>"
                for c in chats
            )
            body = (
                "<p>Các Chat ID dưới đây được Webhook nhận và lưu tự động. Copy <b>Chat ID</b> "
                "của nhóm bạn vào biến <code>ZALO_GROUP_CHAT_ID</code> trên Render rồi bấm Save.</p>"
                + items
            )
        else:
            diag = (
                "<div class='box'><b>Chẩn đoán Webhook (chỉ đếm số lượt, không chứa secret):</b><br>"
                f"Số lượt POST /webhook đã tới server: {_WEBHOOK_DIAG['total']}<br>"
                f"Xác thực đúng secret: {_WEBHOOK_DIAG['auth_ok']} &nbsp;|&nbsp; "
                f"Sai/thiếu secret: {_WEBHOOK_DIAG['auth_fail']}<br>"
                f"Đã lưu Chat ID: {_WEBHOOK_DIAG['saved']} &nbsp;|&nbsp; "
                f"Sự kiện không có chat_id: {_WEBHOOK_DIAG['no_chat']} &nbsp;|&nbsp; "
                f"JSON lỗi: {_WEBHOOK_DIAG['bad_json']}<br>"
                + (f"Sự kiện gần nhất: {html.escape(_WEBHOOK_DIAG['last_event'])} lúc {html.escape(_WEBHOOK_DIAG['last_at'])} (UTC)<br>" if _WEBHOOK_DIAG['last_event'] else "")
                + "<span class='hint'>Nếu số lượt = 0: Zalo chưa gửi tới /webhook (kiểm tra Webhook URL ở Zalo). "
                "Nếu sai secret tăng: hai bên chưa khớp. Nếu không có chat_id tăng: xem loại sự kiện gần nhất.</span></div>"
            )
            body = (
                "<div class='box'><p>Chưa có Chat ID nào được lưu từ Webhook.</p>"
                "<p>Hãy kiểm tra theo thứ tự:</p><ol>"
                "<li>Trong Zalo Bot Creator/Manager, Webhook URL phải là "
                "<code>https://bot-zalo-xlh4.onrender.com/webhook</code> "
                "(giữ nguyên Webhook đang hoạt động, đừng xóa).</li>"
                "<li>Secret Token ở Zalo phải khớp hệt với biến "
                "<code>ZALO_WEBHOOK_SECRET_TOKEN</code> trên Render.</li>"
                "<li>Vào nhóm Zalo đã có bot, <b>@mention bot</b> và gửi một tin, "
                "ví dụ: <code>@Bot gửi đề</code>.</li>"
                "<li>Quay lại trang này và bấm nút tải lại bên dưới.</li></ol></div>"
                + diag
            )
        return _page(
            "Lấy chat_id nhóm Zalo",
            body
            + "<form method='get' action='/get-group-id'><button type='submit'>Tải lại / Quét lại nhóm</button></form>"
            + "<p class='hint'>Nút trên chỉ tải lại trang và đọc dữ liệu Webhook đã lưu; "
            "không gọi getUpdates và không đụng tới Webhook.</p>"
            + "<p class='hint'>Link mời vào nhóm chỉ dùng để thêm bot vào nhóm; "
            "bot gửi PDF vào nhóm bằng Chat ID ở trên.</p>",
        )

    def log_message(self, *a):
        pass


def start_health_server():
    port = int(os.getenv("PORT", "0") or 0)
    if port:
        try:
            from webhook_store import init_store

            init_store()
        except Exception:
            print("Không khởi tạo được bảng lưu Chat ID Webhook.", flush=True)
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
        try:
            run_cycle()
        except Exception as exc:
            print(f"[main] Chu kỳ khởi động lỗi nhưng bot vẫn chạy tiếp: {exc!r}", flush=True)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Đã dừng bot.")


if __name__ == "__main__":
    main()

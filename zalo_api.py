"""Zalo Bot Platform API (bot tạo từ tiện ích Zalo Bot Creator/Manager).

Khác với Zalo OA:
- Token bot dạng "<số>:<chuỗi bí mật>" lấy từ Zalo Bot Manager / bot.zapps.me.
- Gửi theo chat_id: user_id khi chat 1-1, hoặc group chat_id khi gửi vào nhóm.
- Gửi file PDF trực tiếp bằng multipart/form-data tới sendFile (tối đa 50MB),
  không cần upload riêng rồi lấy token như OA.
Tài liệu: https://bot.zaloplatforms.com/en/docs/call-api/
"""
import os

import requests

BASE_URL = os.getenv("ZALO_BOT_BASE_URL", "https://bot-api.zaloplatforms.com").rstrip("/")


class ZaloAPIError(RuntimeError):
    pass


class ZaloBot:
    def __init__(self, bot_token, chat_id):
        bot_token = (bot_token or "").strip()
        chat_id = str(chat_id or "").strip()
        if not bot_token:
            raise ValueError(
                "Thiếu ZALO_BOT_TOKEN. Lấy token bot từ Zalo Bot Manager "
                "(chat OA 'Zalo Bot Manager' > Tạo bot) hoặc bot.zapps.me, "
                "rồi điền vào biến môi trường trên Render."
            )
        if ":" not in bot_token:
            raise ValueError(
                "ZALO_BOT_TOKEN sai định dạng. Token bot Zalo Bot Creator có dạng "
                "'<số>:<chuỗi bí mật>', ví dụ 123456789:abc-xyz. "
                "Đừng điền access token của Zalo OA vào đây."
            )
        if not chat_id:
            raise ValueError(
                "Thiếu ZALO_GROUP_CHAT_ID (chat_id của nhóm). "
                "Mở https://bot-zalo-xlh4.onrender.com/get-group-id trên trình duyệt, "
                "rồi @mention bot trong nhóm và tải lại trang để lấy chat_id."
            )
        self.token = bot_token
        self.chat_id = chat_id
        self.session = requests.Session()

    def _url(self, method):
        return f"{BASE_URL}/bot{self.token}/{method}"

    def _check(self, data):
        if not data.get("ok"):
            raise ZaloAPIError(
                f"Zalo Bot API lỗi code={data.get('error_code')}: "
                f"{data.get('description') or data}"
            )
        return data.get("result", data)

    def get_me(self):
        r = self.session.get(self._url("getMe"), timeout=30)
        r.raise_for_status()
        return self._check(r.json())

    def send_text(self, text, chat_id=None):
        payload = {"chat_id": str(chat_id or self.chat_id), "text": text[:2000]}
        r = self.session.post(self._url("sendMessage"), json=payload, timeout=60)
        r.raise_for_status()
        return self._check(r.json())

    def send_alert(self, text):
        """Báo lỗi lên nhóm. Zalo Bot Platform không có API nhắc @all thật
        (chỉ hỗ trợ @mention người dùng bằng cách chọn tên trong app), nên
        tin bắt đầu bằng '@all' dạng chữ nổi bật để mọi người chú ý; thành
        viên vẫn có thể nhắc bot bằng @ tên bot như bình thường."""
        body = ("@all ⚠️ ZALO STUDY BOT BÁO LỖI\n" + text)[:2000]
        return self.send_text(body)

    def send_file(self, file_path, caption=""):
        """Gửi tệp (PDF/ZIP) vào nhóm bằng multipart/form-data tới sendFile."""
        file_name = os.path.basename(file_path)
        lower = file_name.lower()
        mime = "application/pdf" if lower.endswith(".pdf") else (
            "application/zip" if lower.endswith(".zip") else "application/octet-stream")
        form = {"chat_id": self.chat_id, "file_name": file_name}
        if caption:
            form["caption"] = caption[:2000]
        with open(file_path, "rb") as f:
            r = self.session.post(
                self._url("sendFile"),
                data=form,
                files={"file": (file_name, f, mime)},
                timeout=180,
            )
        r.raise_for_status()
        return self._check(r.json())

    # Lưu ý: KHÔNG dùng getUpdates để lấy chat_id nữa. Khi bot đã có
    # Webhook, Zalo trả lỗi 400 cho getUpdates. Chat ID của nhóm được
    # nhận qua POST /webhook và lưu trong SQLite (webhook_store.py),
    # trang /get-group-id chỉ đọc dữ liệu đã lưu đó. Tuyệt đối không
    # xóa Webhook trong Zalo Bot Creator/Manager để dùng polling.


# Tên cũ để tương thích nếu còn chỗ nào import ZaloOA
ZaloOA = ZaloBot

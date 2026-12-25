import requests

UPLOAD_URL = "https://openapi.zalo.me/v2.0/oa/upload/file"
SEND_URL = "https://openapi.zalo.me/v2.0/oa/message"

class ZaloAPIError(RuntimeError):
    pass

class ZaloOA:
    def __init__(self, access_token, user_id):
        if not access_token or not user_id:
            raise ValueError("Thiếu ZALO_ACCESS_TOKEN hoặc ZALO_USER_ID trong .env")
        self.token = access_token
        self.user_id = user_id
        self.session = requests.Session()

    def upload_pdf(self, pdf_path):
        headers = {"access_token": self.token}
        with open(pdf_path, "rb") as f:
            response = self.session.post(
                UPLOAD_URL, headers=headers,
                files={"file": (pdf_path.split("/")[-1], f, "application/pdf")},
                timeout=90
            )
        response.raise_for_status()
        data = response.json()
        if data.get("error") != 0 or not data.get("data", {}).get("token"):
            raise ZaloAPIError(f"Upload Zalo thất bại: {data}")
        return data["data"]["token"]

    def send_file(self, file_token, caption):
        headers = {
            "access_token": self.token,
            "Content-Type": "application/json"
        }
        payload = {
            "recipient": {"user_id": self.user_id},
            "message": {
                "text": caption,
                "attachment": {
                    "type": "file",
                    "payload": {"token": file_token}
                }
            }
        }
        response = self.session.post(
            SEND_URL, headers=headers, json=payload, timeout=60
        )
        response.raise_for_status()
        data = response.json()
        if data.get("error") != 0:
            raise ZaloAPIError(f"Gửi Zalo thất bại: {data}")
        return data

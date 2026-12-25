"""Tích hợp Google Drive: tải tệp lên MỘT thư mục duy nhất và lấy link công khai.

Cách bật (chỉ cần làm MỘT lần):
1. Vào https://drive.google.com -> tạo thư mục "Zalo Study Bot - Lop 7".
2. Nhấn chuột phải thư mục -> Chia sẻ -> "Bất kỳ ai có đường dẫn" -> "Người xem".
3. Sao chép ID thư mục từ URL (phần sau /folders/) và điền vào biến môi trường
   GOOGLE_DRIVE_FOLDER_ID trên Render. KHÔNG gửi ID này qua chat công khai
   nếu bạn không muốn người lạ xem; mặc định để chế độ công khai theo link
   thì mới lấy được link xem trực tiếp cho nhóm.

Phương án không cần thư viện Google: dùng "rclone" đã cấu hình sẵn, hoặc
thư viện google-api-python-client với Service Account. Module này tự chọn:
- Nếu có biến GOOGLE_SERVICE_ACCOUNT_JSON (nội dung JSON) -> dùng API chính thức.
- Nếu không có, thử dùng lệnh `rclone copy` nếu máy đã cấu hình remote `gdrive:`.
- Nếu cả hai đều không có -> trả về None, bot vẫn gửi ZIP trực tiếp vào nhóm
  (không phụ thuộc Drive).

Biến môi trường:
- GOOGLE_DRIVE_FOLDER_ID: ID thư mục đích (bắt buộc để bật Drive).
- GOOGLE_DRIVE_ENABLED: "true" để bật tải lên Drive (mặc định false).
- GOOGLE_SERVICE_ACCOUNT_JSON: nội dung JSON service account (tuỳ chọn).
"""
import json
import os
import shutil
import subprocess


def _folder_id():
    return os.getenv("GOOGLE_DRIVE_FOLDER_ID", "").strip()


def drive_enabled():
    return os.getenv("GOOGLE_DRIVE_ENABLED", "false").strip().lower() == "true" and bool(_folder_id())


def _public_link(file_id):
    return f"https://drive.google.com/file/d/{file_id}/view?usp=sharing"


def _folder_link():
    return f"https://drive.google.com/drive/folders/{_folder_id()}?usp=sharing"


def upload_via_service_account(local_path):
    """Tải lên bằng google-api-python-client nếu có thư viện + credentials."""
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError:
        return None
    raw = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw:
        return None
    try:
        info = json.loads(raw)
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/drive.file"])
        service = build("drive", "v3", credentials=creds, cache_discovery=False)
        media = MediaFileUpload(local_path, resumable=True)
        meta = {"name": os.path.basename(local_path), "parents": [_folder_id()]}
        created = service.files().create(body=meta, media_body=media, fields="id").execute()
        fid = created.get("id")
        # đặt quyền bất kỳ ai có link đều xem được
        try:
            service.permissions().create(
                fileId=fid, body={"type": "anyone", "role": "reader"}, fields="id").execute()
        except Exception:
            pass
        return _public_link(fid) if fid else None
    except Exception as exc:
        print(f"[drive] Lỗi tải lên bằng Service Account: {exc}", flush=True)
        return None


def upload_via_rclone(local_path):
    """Tải lên bằng rclone (remote mặc định `gdrive:`) nếu máy đã cấu hình."""
    if not shutil.which("rclone"):
        return None
    remote = os.getenv("RCLONE_REMOTE", "gdrive").strip() or "gdrive"
    folder = _folder_id()
    dest_dir = os.path.dirname(local_path) or "."
    try:
        subprocess.run(
            ["rclone", "copy", local_path, f"{remote}:ZaloStudyBot/{folder}"],
            check=True, timeout=300, capture_output=True, text=True)
        # lấy link chia sẻ nếu rclone hỗ trợ
        out = subprocess.run(
            ["rclone", "link", f"{remote}:ZaloStudyBot/{folder}/{os.path.basename(local_path)}"],
            capture_output=True, text=True, timeout=60)
        link = (out.stdout or "").strip()
        return link or _folder_link()
    except Exception as exc:
        print(f"[drive] Lỗi tải lên bằng rclone: {exc}", flush=True)
        return None


def upload_file(local_path):
    """Tải một tệp lên Drive. Trả link công khai hoặc None nếu Drive chưa bật."""
    if not drive_enabled():
        return None
    link = upload_via_service_account(local_path)
    if link:
        print(f"[drive] Đã tải lên (Service Account): {local_path}", flush=True)
        return link
    link = upload_via_rclone(local_path)
    if link:
        print(f"[drive] Đã tải lên (rclone): {local_path}", flush=True)
        return link
    print("[drive] Drive đã bật nhưng chưa cấu hình Service Account/rclone; "
          "bot vẫn gửi tệp trực tiếp vào nhóm.", flush=True)
    return None


def folder_link():
    return _folder_link() if _folder_id() else ""

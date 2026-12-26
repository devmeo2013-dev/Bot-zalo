"""Google Drive: lưu đề theo cây thư mục Môn -> Học kỳ -> Loại đề.

Cấu trúc trên Drive của bạn (đã tạo sẵn, bot dùng đúng tên này):
  Đề ôn lớp 7/                      <- GOOGLE_DRIVE_FOLDER_ID (thư mục gốc của bạn)
    Đề toán/  Đề ngữ văn/  Đề tiếng anh/  Đề khoa học/
    Đề lịch sử và địa lý/  Đề tin học/  Đề công nghệ/  Đề GDCD/
      Giữa kỳ 1 | Cuối kỳ 1 | Giữa kỳ 2 | Cuối kỳ 2 | Ôn tập

Tên thư mục giữ nguyên tiếng Việt có dấu đúng như trên Drive của bạn
để bot không tạo thêm cây thư mục trùng song song.

Cách bật (làm MỘT lần):
1. Tạo thư mục gốc "Đề ôn lớp 7" trên Drive của bạn.
2. Chuột phải thư mục gốc -> Chia sẻ -> "Bất kỳ ai có đường dẫn" -> Người xem.
3. Copy ID thư mục (phần sau /folders/ trong URL) -> GOOGLE_DRIVE_FOLDER_ID.
4. Tạo Service Account (Google Cloud Console -> IAM -> Service Accounts),
   bật Drive API, tạo key JSON, rồi chia sẻ THƯ MỤC GỐC cho email của
   Service Account với quyền Người chỉnh sửa. Dán toàn bộ nội dung JSON
   vào GOOGLE_SERVICE_ACCOUNT_JSON trên Render (không gửi qua chat/GitHub).
5. Đặt GOOGLE_DRIVE_ENABLED=true. Bot sẽ tải ZIP vào đúng thư mục môn/học kỳ
   đã có; nếu thiếu thư mục con thì bot tự tạo đúng tên như trên.

Thiếu Service Account/rclone -> upload_file trả None và scheduler sẽ báo
lỗi lên nhóm (không gửi file trực tiếp nữa, đúng yêu cầu Drive-only).
"""
import json
import os
import shutil
import subprocess
import unicodedata

SUBJECT_FOLDERS = {
    "Toán": "Đề toán",
    "Ngữ văn": "Đề ngữ văn",
    "Tiếng Anh": "Đề tiếng anh",
    "Khoa học tự nhiên": "Đề khoa học",
    "Lịch sử và Địa lý": "Đề lịch sử và địa lý",
    "Tin học": "Đề tin học",
    "Công nghệ": "Đề công nghệ",
    "GDCD": "Đề GDCD",
}

EXAM_FOLDERS = {
    ("HK1", "on_tap"): "Ôn tập",
    ("HK1", "giuaky"): "Giữa kỳ 1",
    ("HK1", "cuoiky"): "Cuối kỳ 1",
    ("HK2", "on_tap"): "Ôn tập",
    ("HK2", "giuaky"): "Giữa kỳ 2",
    ("HK2", "cuoiky"): "Cuối kỳ 2",
}


def _folder_id():
    return os.getenv("GOOGLE_DRIVE_FOLDER_ID", "").strip()


def drive_enabled():
    return os.getenv("GOOGLE_DRIVE_ENABLED", "false").strip().lower() == "true" and bool(_folder_id())


def _public_link(file_id):
    return f"https://drive.google.com/file/d/{file_id}/view?usp=sharing"


def _folder_link(folder_id):
    fid = folder_id or _folder_id()
    return f"https://drive.google.com/drive/folders/{fid}?usp=sharing" if fid else ""


def root_folder_link():
    return _folder_link(_folder_id())


def subject_folder(subject):
    return SUBJECT_FOLDERS.get(subject, _ascii(subject))


def exam_folder(semester, exam_type):
    return EXAM_FOLDERS.get((semester, exam_type), "Ôn tập")


def _ascii(text):
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.replace("đ", "d").replace("Đ", "D").strip() or "Mon"


# ---------------------------------------------------------------------------
# Service Account (API chính thức)
# ---------------------------------------------------------------------------
def _service():
    raw = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw:
        return None
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        print("[drive] Thiếu thư viện google-api-python-client (requirements chưa cài?).", flush=True)
        return None
    info = json.loads(raw)
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/drive"])
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def _find_or_create_folder(service, name, parent_id):
    q = (f"name = '{name}' and '{parent_id}' in parents and "
         "mimeType = 'application/vnd.google-apps.folder' and trashed = false")
    res = service.files().list(q=q, fields="files(id,name)", spaces="drive",
                               supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
    files = res.get("files", [])
    if files:
        return files[0]["id"]
    created = service.files().create(
        body={"name": name, "mimeType": "application/vnd.google-apps.folder",
              "parents": [parent_id]},
        fields="id").execute()
    return created.get("id")


def _ensure_path(service, subject, semester, exam_type):
    root = _folder_id()
    subj_id = _find_or_create_folder(service, subject_folder(subject), root)
    exam_id = _find_or_create_folder(service, exam_folder(semester, exam_type), subj_id)
    return exam_id


def upload_via_service_account(local_path, subject, semester, exam_type):
    service = _service()
    if service is None:
        return None
    from googleapiclient.http import MediaFileUpload
    parent = _ensure_path(service, subject, semester, exam_type)
    media = MediaFileUpload(local_path, resumable=True)
    meta = {"name": os.path.basename(local_path), "parents": [parent]}
    created = service.files().create(body=meta, media_body=media, fields="id").execute()
    fid = created.get("id")
    try:
        service.permissions().create(
            fileId=fid, body={"type": "anyone", "role": "reader"}, fields="id").execute()
    except Exception:
        pass
    return _public_link(fid) if fid else None


# ---------------------------------------------------------------------------
# OAuth người dùng (refresh token) - đường chính trên My Drive cá nhân
# ---------------------------------------------------------------------------
def _oauth_service():
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
    refresh_token = os.getenv("GOOGLE_OAUTH_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        return None
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError:
        print("[drive] Thiếu thư viện google-auth (requirements chưa cài?).", flush=True)
        return None
    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/drive"],
    )
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def upload_via_oauth(local_path, subject, semester, exam_type):
    service = _oauth_service()
    if service is None:
        return None
    from googleapiclient.http import MediaFileUpload
    parent = _ensure_path(service, subject, semester, exam_type)
    media = MediaFileUpload(local_path, resumable=True)
    meta = {"name": os.path.basename(local_path), "parents": [parent]}
    created = service.files().create(body=meta, media_body=media, fields="id").execute()
    fid = created.get("id")
    try:
        service.permissions().create(
            fileId=fid, body={"type": "anyone", "role": "reader"}, fields="id").execute()
    except Exception:
        pass
    return _public_link(fid) if fid else None


# ---------------------------------------------------------------------------
# rclone (dự phòng khi máy đã cấu hình remote)
# ---------------------------------------------------------------------------
def upload_via_rclone(local_path, subject, semester, exam_type):
    if not shutil.which("rclone"):
        return None
    remote = os.getenv("RCLONE_REMOTE", "gdrive").strip() or "gdrive"
    folder = _folder_id()
    rel = f"{subject_folder(subject)}/{exam_folder(semester, exam_type)}"
    try:
        subprocess.run(["rclone", "copy", local_path, f"{remote}:{folder}/{rel}"],
                       check=True, timeout=300, capture_output=True, text=True)
        out = subprocess.run(
            ["rclone", "link", f"{remote}:{folder}/{rel}/{os.path.basename(local_path)}"],
            capture_output=True, text=True, timeout=60)
        link = (out.stdout or "").strip()
        return link or _folder_link(folder)
    except Exception as exc:
        print(f"[drive] Lỗi tải lên bằng rclone: {exc}", flush=True)
        return None


def upload_file(local_path, subject, semester, exam_type):
    """Tải ZIP vào đúng thư mục Môn/Học kỳ. Trả link công khai hoặc None."""
    if not drive_enabled():
        print("[drive] Google Drive chưa bật (GOOGLE_DRIVE_ENABLED/FOLDER_ID).", flush=True)
        return None
    # OAuth bằng tài khoản người dùng là đường chính: file thuộc quota của
    # chính chủ Drive. Service Account chỉ còn là dự phòng (trên My Drive cá
    # nhân Google chặn 403 storageQuotaExceeded, trên Shared Drive thì OK).
    link = upload_via_oauth(local_path, subject, semester, exam_type)
    if link:
        print(f"[drive] Đã tải {os.path.basename(local_path)} -> {subject}/{semester}/{exam_type} (OAuth)", flush=True)
        return link
    link = upload_via_service_account(local_path, subject, semester, exam_type)
    if link:
        print(f"[drive] Đã tải {os.path.basename(local_path)} -> {subject}/{semester}/{exam_type}", flush=True)
        return link
    link = upload_via_rclone(local_path, subject, semester, exam_type)
    if link:
        print(f"[drive] Đã tải (rclone) {os.path.basename(local_path)}", flush=True)
        return link
    print("[drive] Chưa cấu hình được OAuth/Service Account/rclone nên không tải lên được.", flush=True)
    return None

"""Đóng gói đề thành ZIP theo môn / theo học kỳ / từng bộ đề PDF riêng lẻ."""
import os
import re
import zipfile
from datetime import datetime

from pdf_generator import create_single_pdf


def _slug(text):
    text = str(text or "")
    text = re.sub(r"[^\w\- ]+", "", text, flags=re.UNICODE)
    return re.sub(r"\s+", "-", text.strip())[:60] or "mon"


def make_subject_zip(subject, semester, items, output_dir, font_path):
    """Tạo một PDF tổng hợp cho một môn + đóng ZIP theo môn. Trả đường dẫn ZIP."""
    os.makedirs(output_dir, exist_ok=True)
    now = datetime.now()
    stamp = now.strftime("%Y%m%d_%H%M%S")
    pdf_name = f"{_slug(subject)}_{semester}_{stamp}.pdf"
    pdf_path = os.path.join(output_dir, pdf_name)
    create_single_pdf(items, pdf_path, font_path,
                      title=f"ĐỀ ÔN TẬP {subject.upper()} {semester}",
                      subtitle="Zalo Study Bot — Lớp 7")
    zip_name = f"{_slug(subject)}_{semester}_{stamp}.zip"
    zip_path = os.path.join(output_dir, zip_name)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(pdf_path, arcname=pdf_name)
        # kèm file đáp án riêng cho tiện in đề cho học sinh làm bài
        ans_path = pdf_path.replace(".pdf", "_DAP_AN.pdf")
        create_single_pdf(items, ans_path, font_path,
                          title=f"ĐÁP ÁN {subject.upper()} {semester}",
                          subtitle="Zalo Study Bot — Lớp 7", answers_only=True)
        zf.write(ans_path, arcname=os.path.basename(ans_path))
    return zip_path


def make_single_pdfs(items, output_dir, font_path):
    """Tạo PDF riêng cho từng bộ đề (gửi từng cái một vào nhóm nếu muốn)."""
    os.makedirs(output_dir, exist_ok=True)
    paths = []
    for idx, item in enumerate(items, 1):
        stamp = datetime.now().strftime("%H%M%S")
        name = f"{idx:02d}_{_slug(item.get('subject','de'))}_{_slug(item.get('topic',''))}_{stamp}.pdf"
        path = os.path.join(output_dir, name)
        create_single_pdf([item], path, font_path,
                          title=f"BỘ ĐỀ {idx:02d} — {item.get('subject','')}",
                          subtitle=item.get("topic", ""))
        paths.append(path)
    return paths

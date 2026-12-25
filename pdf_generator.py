from pathlib import Path
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    KeepTogether
)
from xml.sax.saxutils import escape

def create_pdf(items, output_dir, font_path):
    if not Path(font_path).exists():
        raise FileNotFoundError(
            f"Không tìm thấy font tiếng Việt: {font_path}. "
            "Cài fonts-dejavu-core hoặc chỉnh FONT_PATH trong .env."
        )
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    pdfmetrics.registerFont(TTFont("Vietnamese", font_path))
    now = datetime.now()
    filename = f"40_bo_de_lop_7_{now:%Y%m%d_%H%M%S}.pdf"
    path = str(Path(output_dir) / filename)

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="CoverTitle", fontName="Vietnamese", fontSize=24,
        leading=31, alignment=TA_CENTER, textColor=colors.HexColor("#173B67"),
        spaceAfter=12
    ))
    styles.add(ParagraphStyle(
        name="VN", fontName="Vietnamese", fontSize=10, leading=15,
        spaceAfter=6
    ))
    styles.add(ParagraphStyle(
        name="SmallVN", fontName="Vietnamese", fontSize=8, leading=11
    ))
    styles.add(ParagraphStyle(
        name="HeadingVN", fontName="Vietnamese", fontSize=15, leading=20,
        textColor=colors.HexColor("#173B67"), spaceAfter=8
    ))
    styles.add(ParagraphStyle(
        name="CenterVN", fontName="Vietnamese", fontSize=11, leading=16,
        alignment=TA_CENTER
    ))

    story = [
        Spacer(1, 35*mm),
        Paragraph("TUYỂN TẬP 40 BỘ ĐỀ", styles["CoverTitle"]),
        Paragraph("ÔN TẬP KIẾN THỨC LỚP 7", styles["CoverTitle"]),
        Spacer(1, 8*mm),
        Paragraph("Dễ · Khá · Khó · Siêu khó", styles["CenterVN"]),
        Spacer(1, 8*mm),
        Paragraph(f"Ngày tạo: {now:%d/%m/%Y %H:%M}", styles["CenterVN"]),
        Spacer(1, 25*mm),
        Paragraph("Tài liệu ôn tập – đọc kỹ câu hỏi trước khi xem đáp án.", styles["CenterVN"]),
        PageBreak(),
        Paragraph("MỤC LỤC", styles["HeadingVN"]),
    ]

    for idx, item in enumerate(items, 1):
        story.append(Paragraph(
            f"{idx:02d}. {escape(item['subject'])} — "
            f"{escape(item['difficulty'])} — {escape(item.get('title', 'Bộ đề'))}",
            styles["VN"]
        ))
    story.append(PageBreak())

    for idx, item in enumerate(items, 1):
        story.append(Paragraph(
            f"BỘ ĐỀ {idx:02d}: {escape(item.get('title', item['subject']))}",
            styles["HeadingVN"]
        ))
        meta = [[
            Paragraph(f"<b>Môn:</b> {escape(item['subject'])}", styles["SmallVN"]),
            Paragraph(f"<b>Mức độ:</b> {escape(item['difficulty'])}", styles["SmallVN"])
        ]]
        table = Table(meta, colWidths=[85*mm, 85*mm])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#EAF1F8")),
            ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#B8C9DA")),
            ("PADDING", (0,0), (-1,-1), 8),
        ]))
        story.extend([table, Spacer(1, 5*mm)])
        story.append(Paragraph("<b>ĐỀ BÀI</b>", styles["VN"]))
        story.append(Paragraph(escape(item["question"]).replace("\n", "<br/>"), styles["VN"]))

        options = item.get("options", [])
        for opt_idx, option in enumerate(options):
            story.append(Paragraph(
                f"{chr(65 + opt_idx)}. {escape(str(option))}", styles["VN"]
            ))

        if item.get("explanation"):
            story.append(Spacer(1, 3*mm))
            story.append(Paragraph("<b>Gợi ý:</b> " + escape(item["explanation"]), styles["VN"]))

        story.append(Spacer(1, 5*mm))
        story.append(Paragraph("<b>ĐÁP ÁN</b>", styles["VN"]))
        story.append(Paragraph(escape(str(item["answer"])).replace("\n", "<br/>"), styles["VN"]))
        if item.get("solution"):
            story.append(Paragraph("<b>Lời giải:</b>", styles["VN"]))
            story.append(Paragraph(escape(item["solution"]).replace("\n", "<br/>"), styles["VN"]))
        if idx != len(items):
            story.append(PageBreak())

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Vietnamese", 8)
        canvas.setFillColor(colors.HexColor("#667085"))
        canvas.drawString(18*mm, 12*mm, "Zalo Study Bot • Tài liệu ôn tập lớp 7")
        canvas.drawRightString(192*mm, 12*mm, f"Trang {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        path, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
        topMargin=18*mm, bottomMargin=20*mm,
        title="40 bộ đề ôn tập lớp 7", author="Zalo Study Bot"
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return path


def create_single_pdf(items, path, font_path, title="ĐỀ ÔN TẬP", subtitle="", answers_only=False):
    """Tạo PDF cho một môn / một đợt (hoặc chỉ phần đáp án nếu answers_only)."""
    if not Path(font_path).exists():
        raise FileNotFoundError(f"Không tìm thấy font tiếng Việt: {font_path}")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    try:
        pdfmetrics.getFont("Vietnamese")
    except Exception:
        pdfmetrics.registerFont(TTFont("Vietnamese", font_path))
    styles = getSampleStyleSheet()
    for name, kw in [
        ("CoverTitle", dict(fontName="Vietnamese", fontSize=20, leading=26, alignment=TA_CENTER, textColor=colors.HexColor("#173B67"), spaceAfter=10)),
        ("VN", dict(fontName="Vietnamese", fontSize=10, leading=15, spaceAfter=6)),
        ("SmallVN", dict(fontName="Vietnamese", fontSize=8, leading=11)),
        ("HeadingVN", dict(fontName="Vietnamese", fontSize=14, leading=19, textColor=colors.HexColor("#173B67"), spaceAfter=8)),
        ("CenterVN", dict(fontName="Vietnamese", fontSize=11, leading=16, alignment=TA_CENTER)),
    ]:
        if name not in styles:
            styles.add(ParagraphStyle(name=name, **kw))
    now = datetime.now()
    story = [
        Spacer(1, 18*mm),
        Paragraph(escape(title), styles["CoverTitle"]),
    ]
    if subtitle:
        story.append(Paragraph(escape(subtitle), styles["CenterVN"]))
        story.append(Spacer(1, 4*mm))
    story.append(Paragraph(f"Ngày tạo: {now:%d/%m/%Y %H:%M}", styles["CenterVN"]))
    story.append(Spacer(1, 8*mm))
    if not answers_only:
        story.append(Paragraph("MỤC LỤC", styles["HeadingVN"]))
        for idx, item in enumerate(items, 1):
            story.append(Paragraph(
                f"{idx:02d}. {escape(item.get('subject',''))} — {escape(item.get('difficulty',''))} — {escape(item.get('topic') or item.get('title','Bộ đề'))}",
                styles["VN"]))
        story.append(PageBreak())
    for idx, item in enumerate(items, 1):
        if not answers_only:
            story.append(Paragraph(f"BỘ ĐỀ {idx:02d}: {escape(item.get('topic') or item.get('title') or item.get('subject',''))}", styles["HeadingVN"]))
            meta = [[
                Paragraph(f"<b>Môn:</b> {escape(item.get('subject',''))}", styles["SmallVN"]),
                Paragraph(f"<b>Mức độ:</b> {escape(item.get('difficulty',''))} &nbsp;|&nbsp; <b>Học kỳ:</b> {escape(item.get('semester',''))}", styles["SmallVN"]),
            ]]
            table = Table(meta, colWidths=[85*mm, 85*mm])
            table.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#EAF1F8")),
                ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#B8C9DA")),
                ("PADDING", (0,0), (-1,-1), 8),
            ]))
            story.extend([table, Spacer(1, 4*mm)])
            story.append(Paragraph("<b>ĐỀ BÀI</b>", styles["VN"]))
            story.append(Paragraph(escape(str(item.get("question",""))).replace("\n", "<br/>"), styles["VN"]))
            for oi, opt in enumerate(item.get("options", []) or []):
                story.append(Paragraph(f"{chr(65+oi)}. {escape(str(opt))}", styles["VN"]))
            if item.get("explanation"):
                story.append(Paragraph("<b>Gợi ý:</b> " + escape(str(item["explanation"])), styles["VN"]))
            story.append(Spacer(1, 4*mm))
            story.append(Paragraph("<b>ĐÁP ÁN</b>", styles["VN"]))
            story.append(Paragraph(escape(str(item.get("answer",""))).replace("\n", "<br/>"), styles["VN"]))
            if item.get("solution"):
                story.append(Paragraph("<b>Lời giải:</b>", styles["VN"]))
                story.append(Paragraph(escape(str(item["solution"])).replace("\n", "<br/>"), styles["VN"]))
        else:
            story.append(Paragraph(f"{idx:02d}. {escape(item.get('subject',''))} — {escape(item.get('topic') or item.get('title',''))}", styles["HeadingVN"]))
            story.append(Paragraph("<b>Đáp án:</b> " + escape(str(item.get("answer",""))), styles["VN"]))
            if item.get("solution"):
                story.append(Paragraph("<b>Lời giải:</b> " + escape(str(item["solution"])).replace("\n", "<br/>"), styles["VN"]))
            if item.get("explanation"):
                story.append(Paragraph("<b>Gợi ý:</b> " + escape(str(item["explanation"])), styles["VN"]))
        if idx != len(items):
            story.append(PageBreak())
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Vietnamese", 8)
        canvas.setFillColor(colors.HexColor("#667085"))
        canvas.drawString(18*mm, 12*mm, "Zalo Study Bot • Tài liệu ôn tập lớp 7")
        canvas.drawRightString(192*mm, 12*mm, f"Trang {doc.page}")
        canvas.restoreState()
    doc = SimpleDocTemplate(path, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=18*mm, bottomMargin=20*mm,
                            title=title, author="Zalo Study Bot")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return path

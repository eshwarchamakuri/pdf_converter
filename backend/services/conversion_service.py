import io
import os
import shutil
import subprocess
import uuid
import zipfile
from xml.sax.saxutils import escape

import pymupdf as fitz  # PyMuPDF
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph as DocxParagraph
from openpyxl import load_workbook
from pdf2docx import Converter
from PIL import Image, ImageOps
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table as RLTable,
    TableStyle,
)

from services.file_utils import cleanup_files


def _find_libreoffice() -> str | None:
    """Locate LibreOffice soffice binary if installed on the host."""
    found = shutil.which("soffice")
    if found:
        return found
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def _try_libreoffice_convert(input_path: str, output_path: str) -> bool:
    """Attempt conversion via LibreOffice headless if available."""
    soffice = _find_libreoffice()
    if not soffice:
        return False

    out_dir = os.path.dirname(output_path)
    try:
        result = subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", out_dir, input_path],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if result.returncode != 0:
            return False
        expected_name = os.path.splitext(os.path.basename(input_path))[0] + ".pdf"
        generated = os.path.join(out_dir, expected_name)
        if os.path.isfile(generated):
            if os.path.abspath(generated) != os.path.abspath(output_path):
                shutil.move(generated, output_path)
            return True
    except Exception:
        return False
    return False


def pdf_to_word(input_path: str, output_path: str) -> None:
    """Convert a PDF file to an editable DOCX document using pdf2docx."""
    doc = fitz.open(input_path)
    try:
        if doc.is_encrypted:
            raise ValueError("This PDF is password-protected. Please unlock it before converting.")
        if doc.page_count == 0:
            raise ValueError("The uploaded PDF has no pages.")
    finally:
        doc.close()

    cv = Converter(input_path)
    try:
        cv.convert(output_path, start=0, end=None)
    finally:
        cv.close()

    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError("Failed to generate Word document from the PDF.")


def _alignment_to_rl(alignment) -> int:
    mapping = {
        WD_ALIGN_PARAGRAPH.CENTER: TA_CENTER,
        WD_ALIGN_PARAGRAPH.RIGHT: TA_RIGHT,
        WD_ALIGN_PARAGRAPH.JUSTIFY: TA_JUSTIFY,
    }
    return mapping.get(alignment, TA_LEFT)


def _format_docx_runs_html(paragraph: DocxParagraph) -> str:
    """Build ReportLab-safe rich markup from a python-docx paragraph's runs."""
    parts = []
    for run in paragraph.runs:
        text = escape(run.text or "").replace("\n", "<br/>")
        if not text:
            continue
        if run.bold:
            text = f"<b>{text}</b>"
        if run.italic:
            text = f"<i>{text}</i>"
        if run.underline:
            text = f"<u>{text}</u>"
        parts.append(text)
    return "".join(parts)


def _extract_paragraph_images(paragraph: DocxParagraph, doc: Document, max_width: float):
    """Extract embedded images from a paragraph's XML and return ReportLab Image flowables."""
    images = []
    blips = paragraph._element.xpath(".//*[local-name()='blip']")
    for blip in blips:
        embed_id = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        if not embed_id or embed_id not in doc.part.related_parts:
            continue
        image_part = doc.part.related_parts[embed_id]
        raw = image_part.blob
        try:
            with Image.open(io.BytesIO(raw)) as pil_img:
                w, h = pil_img.size
            aspect = h / float(w) if w else 1.0
            target_w = min(max_width, w * 0.75)
            target_h = target_w * aspect
            if target_h > 8.5 * inch:
                scale = (8.5 * inch) / target_h
                target_h *= scale
                target_w *= scale
            images.append(RLImage(io.BytesIO(raw), width=target_w, height=target_h))
        except Exception:
            continue
    return images


def _convert_docx_with_reportlab(input_path: str, output_path: str) -> None:
    """Pure-Python fallback converter for DOCX -> PDF using python-docx and ReportLab."""
    doc = Document(input_path)
    styles = getSampleStyleSheet()

    normal_style = ParagraphStyle(
        "DocxNormal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=6,
    )
    heading_styles = {
        "Heading 1": ParagraphStyle(
            "DocxH1",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=24,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=12,
            spaceAfter=8,
        ),
        "Heading 2": ParagraphStyle(
            "DocxH2",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=20,
            textColor=colors.HexColor("#1E3A8A"),
            spaceBefore=10,
            spaceAfter=6,
        ),
        "Heading 3": ParagraphStyle(
            "DocxH3",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#1E40AF"),
            spaceBefore=8,
            spaceAfter=4,
        ),
        "Title": ParagraphStyle(
            "DocxTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=28,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=12,
        ),
    }

    page_width, _ = A4
    margin = 0.75 * inch
    usable_width = page_width - 2 * margin
    story = []

    for child in doc.element.body.iterchildren():
        if isinstance(child, CT_P):
            para = DocxParagraph(child, doc)
            # Detect explicit page breaks inside runs
            if any("w:br" in run._element.xml and 'w:type="page"' in run._element.xml for run in para.runs):
                story.append(PageBreak())

            embedded_imgs = _extract_paragraph_images(para, doc, usable_width)
            for rl_img in embedded_imgs:
                story.append(rl_img)
                story.append(Spacer(1, 6))

            rich_text = _format_docx_runs_html(para)
            if not rich_text.strip():
                if not embedded_imgs:
                    story.append(Spacer(1, 6))
                continue

            style_name = para.style.name if para.style else "Normal"
            base_style = heading_styles.get(style_name, normal_style)
            is_list = "List" in style_name or para._p.xpath("./w:pPr/w:numPr")
            if is_list and not rich_text.startswith("&bull;"):
                rich_text = f"&bull;&nbsp;&nbsp;{rich_text}"

            custom_style = ParagraphStyle(
                f"Dyn_{uuid.uuid4().hex[:6]}",
                parent=base_style,
                alignment=_alignment_to_rl(para.alignment),
                leftIndent=16 if is_list else 0,
            )
            story.append(Paragraph(rich_text, custom_style))

        elif isinstance(child, CT_Tbl):
            tbl = Table(child, doc)
            table_data = []
            max_cols = 0
            for row in tbl.rows:
                row_cells = []
                for cell in row.cells:
                    cell_text = escape(cell.text.strip()).replace("\n", "<br/>")
                    row_cells.append(Paragraph(cell_text or "&nbsp;", normal_style))
                max_cols = max(max_cols, len(row_cells))
                table_data.append(row_cells)

            if table_data and max_cols > 0:
                for row_cells in table_data:
                    while len(row_cells) < max_cols:
                        row_cells.append(Paragraph("&nbsp;", normal_style))
                col_width = usable_width / max_cols
                rl_table = RLTable(table_data, colWidths=[col_width] * max_cols, repeatRows=1)
                rl_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFF6FF")),
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("TOPPADDING", (0, 0), (-1, -1), 6),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                            ("LEFTPADDING", (0, 0), (-1, -1), 6),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ]
                    )
                )
                story.append(Spacer(1, 6))
                story.append(rl_table)
                story.append(Spacer(1, 8))

    if not story:
        story.append(Paragraph("<i>(Empty document)</i>", normal_style))

    pdf_doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
    )
    pdf_doc.build(story)


def word_to_pdf(input_path: str, output_path: str) -> str:
    """Convert DOCX to PDF (uses LibreOffice if available, else pure-Python python-docx + ReportLab)."""
    if _try_libreoffice_convert(input_path, output_path):
        return "libreoffice"
    _convert_docx_with_reportlab(input_path, output_path)
    return "reportlab"


def images_to_pdf(image_paths: list[str], output_path: str, page_size: str = "auto") -> None:
    """Convert one or more JPG/PNG images into a multi-page PDF document using Pillow."""
    if not image_paths:
        raise ValueError("Please upload at least one JPG or PNG image.")

    processed_pages: list[Image.Image] = []
    try:
        for path in image_paths:
            with Image.open(path) as img:
                img = ImageOps.exif_transpose(img)
                if img.mode in ("RGBA", "LA", "P"):
                    bg = Image.new("RGB", img.size, (255, 255, 255))
                    rgba = img.convert("RGBA")
                    bg.paste(rgba, mask=rgba.split()[3])
                    rgb_img = bg
                else:
                    rgb_img = img.convert("RGB")

                if page_size == "a4":
                    # Fit image onto A4 canvas at 150 DPI (1240 x 1754)
                    a4_w, a4_h = 1240, 1754
                    margin = 48
                    canvas = Image.new("RGB", (a4_w, a4_h), (255, 255, 255))
                    fitted = rgb_img.copy()
                    fitted.thumbnail((a4_w - 2 * margin, a4_h - 2 * margin), Image.Resampling.LANCZOS)
                    offset_x = (a4_w - fitted.width) // 2
                    offset_y = (a4_h - fitted.height) // 2
                    canvas.paste(fitted, (offset_x, offset_y))
                    processed_pages.append(canvas)
                else:
                    processed_pages.append(rgb_img.copy())

        first, rest = processed_pages[0], processed_pages[1:]
        first.save(output_path, "PDF", resolution=150.0, save_all=True, append_images=rest)
    finally:
        for page in processed_pages:
            page.close()


def pdf_to_images(
    input_path: str, output_dir: str, base_name: str, img_format: str = "jpg", dpi: int = 150
) -> tuple[str, str, str, int]:
    """
    Render PDF pages into JPG or PNG images using PyMuPDF and Pillow.
    Returns (output_file_path, download_filename, mimetype, page_count).
    If PDF has >1 page, packages all images into a ZIP archive.
    """
    fmt = img_format.lower()
    if fmt not in {"jpg", "png"}:
        raise ValueError("Image format must be 'jpg' or 'png'.")

    doc = fitz.open(input_path)
    created_images: list[str] = []
    try:
        if doc.is_encrypted:
            raise ValueError("This PDF is password-protected. Please unlock it first.")
        page_count = doc.page_count
        if page_count == 0:
            raise ValueError("The PDF file has no pages.")

        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)

        for idx, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            pil_img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img_filename = f"{base_name}_page_{idx}.{fmt}"
            temp_img_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{img_filename}")
            if fmt == "jpg":
                pil_img.save(temp_img_path, "JPEG", quality=92, optimize=True)
            else:
                pil_img.save(temp_img_path, "PNG", optimize=True)
            pil_img.close()
            created_images.append(temp_img_path)

        if page_count == 1:
            single_path = created_images[0]
            mime = "image/jpeg" if fmt == "jpg" else "image/png"
            return single_path, f"{base_name}_page_1.{fmt}", mime, 1

        zip_name = f"{base_name}_{fmt}_images.zip"
        zip_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{zip_name}")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for idx, img_path in enumerate(created_images, start=1):
                zf.write(img_path, arcname=f"{base_name}_page_{idx}.{fmt}")

        cleanup_files(*created_images)
        return zip_path, zip_name, "application/zip", page_count
    except Exception:
        cleanup_files(*created_images)
        raise
    finally:
        doc.close()


def _convert_excel_with_reportlab(input_path: str, output_path: str) -> None:
    """Pure-Python Excel (.xlsx) -> PDF converter using openpyxl and ReportLab."""
    wb = load_workbook(input_path, data_only=True)
    styles = getSampleStyleSheet()

    sheet_title_style = ParagraphStyle(
        "SheetTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=18,
        textColor=colors.HexColor("#1E3A8A"),
        spaceAfter=8,
    )
    header_cell_style = ParagraphStyle(
        "ExcelHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#0F172A"),
    )
    body_cell_style = ParagraphStyle(
        "ExcelBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#1E293B"),
    )

    max_cols_overall = 0
    sheets_content = []
    for sheet in wb.worksheets:
        rows = []
        for row in sheet.iter_rows(values_only=True):
            if any(cell is not None and str(cell).strip() != "" for cell in row):
                rows.append(["" if cell is None else str(cell) for cell in row])
        if rows:
            sheet_max_cols = max(len(r) for r in rows)
            # Trim trailing empty columns
            last_non_empty = 0
            for r in rows:
                for col_i, val in enumerate(r):
                    if val.strip() != "":
                        last_non_empty = max(last_non_empty, col_i + 1)
            trimmed_rows = [r[:last_non_empty] + [""] * max(0, last_non_empty - len(r)) for r in rows]
            if last_non_empty > 0:
                max_cols_overall = max(max_cols_overall, last_non_empty)
                sheets_content.append((sheet.title, trimmed_rows, last_non_empty))

    wb.close()

    if not sheets_content:
        raise ValueError("The Excel workbook has no printable data.")

    use_landscape = max_cols_overall > 5
    pagesize = landscape(A4) if use_landscape else A4
    page_width, _ = pagesize
    margin = 0.5 * inch
    usable_width = page_width - 2 * margin

    story = []
    for idx, (title, rows, num_cols) in enumerate(sheets_content):
        if idx > 0:
            story.append(PageBreak())
        story.append(Paragraph(f"Worksheet: {escape(title)}", sheet_title_style))

        # Estimate proportional column widths based on max text length per column
        col_weights = []
        for c in range(num_cols):
            max_len = max((len(r[c]) for r in rows[:50]), default=6)
            col_weights.append(min(max(max_len, 6), 36))
        total_weight = sum(col_weights) or num_cols
        col_widths = [(w / total_weight) * usable_width for w in col_weights]

        table_data = []
        for r_idx, row in enumerate(rows):
            cell_style = header_cell_style if r_idx == 0 else body_cell_style
            table_data.append(
                [Paragraph(escape(val).replace("\n", "<br/>") or "&nbsp;", cell_style) for val in row]
            )

        rl_table = RLTable(table_data, colWidths=col_widths, repeatRows=1)
        table_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DBEAFE")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]
        for r_idx in range(1, len(table_data)):
            if r_idx % 2 == 0:
                table_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.HexColor("#F8FAFC")))
        rl_table.setStyle(TableStyle(table_style))
        story.append(rl_table)

    pdf_doc = SimpleDocTemplate(
        output_path,
        pagesize=pagesize,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
    )
    pdf_doc.build(story)


def excel_to_pdf(input_path: str, output_path: str) -> str:
    """Convert Excel workbook (.xlsx) to PDF (LibreOffice if available, else openpyxl + ReportLab)."""
    if _try_libreoffice_convert(input_path, output_path):
        return "libreoffice"
    _convert_excel_with_reportlab(input_path, output_path)
    return "reportlab"

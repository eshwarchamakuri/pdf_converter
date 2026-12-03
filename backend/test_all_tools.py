import io
import os
import sys
import zipfile

from docx import Document
from openpyxl import Workbook
from PIL import Image
from pypdf import PdfReader

# Ensure backend directory is importable
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app


def make_sample_pdf_bytes(num_pages: int = 3) -> bytes:
    """Generate a real multi-page PDF in memory using ReportLab."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for idx in range(1, num_pages + 1):
        c.setFont("Helvetica-Bold", 18)
        c.drawString(72, 750, f"Sample PDF Document - Page {idx}")
        c.setFont("Helvetica", 12)
        c.drawString(72, 720, "Testing PDF Converter backend processing pipeline.")
        c.showPage()
    c.save()
    return buf.getvalue()


def make_sample_docx_bytes() -> bytes:
    doc = Document()
    doc.add_heading("Project Report Title", level=1)
    doc.add_paragraph("This is a sample paragraph with bold and italic text.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Feature"
    table.cell(0, 1).text = "Status"
    table.cell(1, 0).text = "Word to PDF"
    table.cell(1, 1).text = "Working"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_sample_xlsx_bytes() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Grades"
    ws.append(["Roll No", "Student Name", "Subject", "Marks"])
    ws.append([101, "Aarav", "Computer Networks", 92])
    ws.append([102, "Diya", "Operating Systems", 95])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_sample_image_bytes(fmt: str = "JPEG") -> bytes:
    img = Image.new("RGB", (400, 300), color=(37, 99, 235))
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def run_tests():
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    pdf_3p = make_sample_pdf_bytes(3)
    pdf_1p = make_sample_pdf_bytes(1)
    docx_bytes = make_sample_docx_bytes()
    xlsx_bytes = make_sample_xlsx_bytes()
    jpg_bytes = make_sample_image_bytes("JPEG")
    png_bytes = make_sample_image_bytes("PNG")

    # 1. Health check
    res = client.get("/api/health")
    assert res.status_code == 200 and res.get_json()["status"] == "ok", "Health check failed"
    print("[PASS] /api/health")

    # 2. PDF to Word
    res = client.post(
        "/api/pdf-to-word",
        data={"file": (io.BytesIO(pdf_1p), "sample.pdf")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200, f"PDF to Word failed: {res.data}"
    assert zipfile.is_zipfile(io.BytesIO(res.data)), "PDF to Word output is not a valid DOCX zip"
    print("[PASS] /api/pdf-to-word")

    # 3. Word to PDF
    res = client.post(
        "/api/word-to-pdf",
        data={"file": (io.BytesIO(docx_bytes), "report.docx")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200, f"Word to PDF failed: {res.data}"
    assert res.data.startswith(b"%PDF-"), "Word to PDF output is not a valid PDF"
    assert len(PdfReader(io.BytesIO(res.data)).pages) >= 1
    print("[PASS] /api/word-to-pdf")

    # 4. JPG/PNG to PDF (multiple images)
    res = client.post(
        "/api/jpg-to-pdf",
        data={
            "files": [
                (io.BytesIO(jpg_bytes), "photo1.jpg"),
                (io.BytesIO(png_bytes), "photo2.png"),
            ],
            "pageSize": "a4",
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 200, f"JPG to PDF failed: {res.data}"
    assert len(PdfReader(io.BytesIO(res.data)).pages) == 2
    print("[PASS] /api/jpg-to-pdf (multi-image)")

    # 5. PDF to JPG (single page -> JPG, multi-page -> ZIP)
    res = client.post(
        "/api/pdf-to-jpg",
        data={"file": (io.BytesIO(pdf_1p), "single.pdf")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200 and res.mimetype == "image/jpeg"
    res_multi = client.post(
        "/api/pdf-to-jpg",
        data={"file": (io.BytesIO(pdf_3p), "multi.pdf")},
        content_type="multipart/form-data",
    )
    assert res_multi.status_code == 200 and res_multi.mimetype == "application/zip"
    with zipfile.ZipFile(io.BytesIO(res_multi.data)) as zf:
        assert len(zf.namelist()) == 3
    print("[PASS] /api/pdf-to-jpg (1-page JPG & multi-page ZIP)")

    # 6. PDF to PNG
    res = client.post(
        "/api/pdf-to-png",
        data={"file": (io.BytesIO(pdf_1p), "single.pdf")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200 and res.mimetype == "image/png"
    print("[PASS] /api/pdf-to-png")

    # 7. Excel to PDF
    res = client.post(
        "/api/excel-to-pdf",
        data={"file": (io.BytesIO(xlsx_bytes), "grades.xlsx")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200 and res.data.startswith(b"%PDF-")
    assert len(PdfReader(io.BytesIO(res.data)).pages) >= 1
    print("[PASS] /api/excel-to-pdf")

    # 8. Merge PDF
    res = client.post(
        "/api/merge-pdf",
        data={
            "files": [
                (io.BytesIO(pdf_3p), "doc1.pdf"),
                (io.BytesIO(pdf_1p), "doc2.pdf"),
            ]
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    assert len(PdfReader(io.BytesIO(res.data)).pages) == 4
    print("[PASS] /api/merge-pdf")

    # 9. Split PDF (range & each)
    res = client.post(
        "/api/split-pdf",
        data={"file": (io.BytesIO(pdf_3p), "doc.pdf"), "mode": "range", "pages": "1, 3"},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200 and len(PdfReader(io.BytesIO(res.data)).pages) == 2
    res_each = client.post(
        "/api/split-pdf",
        data={"file": (io.BytesIO(pdf_3p), "doc.pdf"), "mode": "each"},
        content_type="multipart/form-data",
    )
    assert res_each.status_code == 200 and res_each.mimetype == "application/zip"
    print("[PASS] /api/split-pdf")

    # 10. Compress PDF (low, medium, high)
    for lvl in ("low", "medium", "high"):
        res = client.post(
            "/api/compress-pdf",
            data={"file": (io.BytesIO(pdf_3p), "doc.pdf"), "level": lvl},
            content_type="multipart/form-data",
        )
        assert res.status_code == 200 and res.data.startswith(b"%PDF-")
    print("[PASS] /api/compress-pdf (low/medium/high)")

    # 11. Rotate PDF (90, 180, 270)
    for ang in ("90", "180", "270"):
        res = client.post(
            "/api/rotate-pdf",
            data={"file": (io.BytesIO(pdf_3p), "doc.pdf"), "angle": ang, "pages": "1-2"},
            content_type="multipart/form-data",
        )
        assert res.status_code == 200
        reader = PdfReader(io.BytesIO(res.data))
        assert reader.pages[0].get("/Rotate") == int(ang)
    print("[PASS] /api/rotate-pdf")

    # 12. Delete PDF Pages (valid + guard against deleting all pages)
    res = client.post(
        "/api/delete-pages",
        data={"file": (io.BytesIO(pdf_3p), "doc.pdf"), "pages": "2"},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200 and len(PdfReader(io.BytesIO(res.data)).pages) == 2
    res_bad = client.post(
        "/api/delete-pages",
        data={"file": (io.BytesIO(pdf_3p), "doc.pdf"), "pages": "1-3"},
        content_type="multipart/form-data",
    )
    assert res_bad.status_code == 400
    print("[PASS] /api/delete-pages")

    # 13. Protect PDF
    res = client.post(
        "/api/protect-pdf",
        data={"file": (io.BytesIO(pdf_1p), "secret.pdf"), "password": "mypassword123"},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    enc_reader = PdfReader(io.BytesIO(res.data))
    assert enc_reader.is_encrypted
    assert enc_reader.decrypt("mypassword123")
    print("[PASS] /api/protect-pdf")

    # 14. PDF Information
    res = client.post(
        "/api/pdf-info",
        data={"file": (io.BytesIO(pdf_3p), "info_test.pdf")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    info = res.get_json()
    assert info["filename"] == "info_test.pdf"
    assert info["page_count"] == 3
    assert info["file_size_bytes"] == len(pdf_3p)
    print("[PASS] /api/pdf-info")

    # 15. Invalid content / magic byte rejection
    res_fake = client.post(
        "/api/pdf-info",
        data={"file": (io.BytesIO(b"not really a pdf"), "fake.pdf")},
        content_type="multipart/form-data",
    )
    assert res_fake.status_code == 400 and "error" in res_fake.get_json()
    print("[PASS] Magic-byte validation rejects fake PDF")

    # 16. Contact form endpoint
    res_contact = client.post(
        "/api/contact",
        json={"name": "Eshwar", "email": "eshwar@example.com", "message": "Great mini project!"},
    )
    assert res_contact.status_code == 200 and res_contact.get_json()["success"] is True
    print("[PASS] /api/contact")

    # 17. Verify uploads and outputs directories are clean
    uploads_left = [f for f in os.listdir(app.config["UPLOAD_FOLDER"]) if f != ".gitkeep"]
    outputs_left = [f for f in os.listdir(app.config["OUTPUT_FOLDER"]) if f != ".gitkeep"]
    assert not uploads_left and not outputs_left, f"Leftover temp files: {uploads_left}, {outputs_left}"
    print("[PASS] Temporary folders automatically cleaned up")


if __name__ == "__main__":
    run_tests()
    print("\nALL BACKEND TESTS PASSED!")

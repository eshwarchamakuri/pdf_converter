import io
import os
import uuid
import zipfile

import pymupdf as fitz  # PyMuPDF
from PIL import Image
from pypdf import PdfReader, PdfWriter

from services.file_utils import cleanup_files


def parse_page_selection(pages_spec: str, total_pages: int) -> list[int]:
    """
    Parse a 1-based page specification like '1, 3-5, 8' into a sorted unique list
    of 0-based page indices. Raises ValueError on invalid syntax or out-of-range pages.
    """
    if not pages_spec or not pages_spec.strip():
        raise ValueError("Please specify at least one page number or range (e.g., 1-3, 5).")

    selected: set[int] = set()
    tokens = [t.strip() for t in pages_spec.split(",") if t.strip()]
    if not tokens:
        raise ValueError("Please provide valid page numbers.")

    for token in tokens:
        if "-" in token:
            parts = token.split("-")
            if len(parts) != 2 or not parts[0].strip().isdigit() or not parts[1].strip().isdigit():
                raise ValueError(f"Invalid page range '{token}'. Use format like 2-5.")
            start = int(parts[0].strip())
            end = int(parts[1].strip())
            if start < 1 or end < 1 or start > end:
                raise ValueError(f"Invalid page range '{token}': start must be <= end and >= 1.")
            if end > total_pages:
                raise ValueError(
                    f"Page {end} exceeds the document's total page count ({total_pages})."
                )
            for p in range(start, end + 1):
                selected.add(p - 1)
        else:
            if not token.isdigit():
                raise ValueError(f"Invalid page number '{token}'.")
            page_num = int(token)
            if page_num < 1 or page_num > total_pages:
                raise ValueError(
                    f"Page {page_num} is out of range (document has {total_pages} pages)."
                )
            selected.add(page_num - 1)

    return sorted(selected)


def _ensure_unencrypted_pypdf(reader: PdfReader) -> None:
    if reader.is_encrypted:
        raise ValueError("This PDF is password-protected. Please unlock it before processing.")


def merge_pdfs(input_paths: list[str], output_path: str) -> int:
    """Merge multiple PDF files into a single PDF using pypdf. Returns total page count."""
    if len(input_paths) < 2:
        raise ValueError("Please upload at least 2 PDF files to merge.")

    writer = PdfWriter()
    total_pages = 0
    for path in input_paths:
        reader = PdfReader(path)
        _ensure_unencrypted_pypdf(reader)
        for page in reader.pages:
            writer.add_page(page)
            total_pages += 1

    with open(output_path, "wb") as f:
        writer.write(f)
    return total_pages


def split_pdf(
    input_path: str,
    output_dir: str,
    base_name: str,
    mode: str = "range",
    pages_spec: str = "",
) -> tuple[str, str, str, int]:
    """
    Split or extract pages from a PDF using pypdf.
    - mode='range': extracts selected pages into one PDF.
    - mode='each': splits every page into separate PDFs packaged in a ZIP archive.
    Returns (output_path, download_name, mimetype, extracted_page_count).
    """
    reader = PdfReader(input_path)
    _ensure_unencrypted_pypdf(reader)
    total_pages = len(reader.pages)

    if mode == "each":
        if total_pages == 1:
            writer = PdfWriter()
            writer.add_page(reader.pages[0])
            out_name = f"{base_name}_page_1.pdf"
            out_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{out_name}")
            with open(out_path, "wb") as f:
                writer.write(f)
            return out_path, out_name, "application/pdf", 1

        page_files: list[str] = []
        zip_name = f"{base_name}_split_pages.zip"
        zip_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{zip_name}")
        try:
            for idx, page in enumerate(reader.pages, start=1):
                writer = PdfWriter()
                writer.add_page(page)
                part_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_page_{idx}.pdf")
                with open(part_path, "wb") as f:
                    writer.write(f)
                page_files.append(part_path)

            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for idx, part_path in enumerate(page_files, start=1):
                    zf.write(part_path, arcname=f"{base_name}_page_{idx}.pdf")
        finally:
            cleanup_files(*page_files)

        return zip_path, zip_name, "application/zip", total_pages

    # Default mode: extract specified pages into a single PDF
    indices = parse_page_selection(pages_spec, total_pages)
    writer = PdfWriter()
    for idx in indices:
        writer.add_page(reader.pages[idx])

    out_name = f"{base_name}_extracted.pdf"
    out_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{out_name}")
    with open(out_path, "wb") as f:
        writer.write(f)
    return out_path, out_name, "application/pdf", len(indices)


def _downsample_pdf_images(doc: fitz.Document, max_dim: int, jpeg_quality: int) -> None:
    """Recompress embedded raster images inside a PyMuPDF document."""
    seen_xrefs = set()
    for page in doc:
        for img_info in page.get_images(full=True):
            xref = img_info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            try:
                base_image = doc.extract_image(xref)
                if not base_image or not base_image.get("image"):
                    continue
                img_bytes = base_image["image"]
                with Image.open(io.BytesIO(img_bytes)) as pil_img:
                    if pil_img.mode in ("RGBA", "LA", "P"):
                        bg = Image.new("RGB", pil_img.size, (255, 255, 255))
                        rgba = pil_img.convert("RGBA")
                        bg.paste(rgba, mask=rgba.split()[3])
                        rgb = bg
                    else:
                        rgb = pil_img.convert("RGB")
                    if max(rgb.width, rgb.height) > max_dim:
                        rgb.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                    buf = io.BytesIO()
                    rgb.save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
                    new_bytes = buf.getvalue()
                    if len(new_bytes) < len(img_bytes):
                        page.replace_image(xref, stream=new_bytes)
            except Exception:
                continue


def compress_pdf(input_path: str, output_path: str, level: str = "medium") -> dict:
    """
    Compress a PDF with three compression levels (low, medium, high) using PyMuPDF.
    Returns stats dict with original_size and compressed_size.
    """
    level = (level or "medium").lower().strip()
    if level not in {"low", "medium", "high"}:
        raise ValueError("Compression level must be 'low', 'medium', or 'high'.")

    original_size = os.path.getsize(input_path)
    doc = fitz.open(input_path)
    try:
        if doc.is_encrypted:
            raise ValueError("This PDF is password-protected. Please unlock it before compressing.")

        if level == "low":
            doc.save(output_path, garbage=3, deflate=True, clean=True)
        elif level == "medium":
            try:
                doc.rewrite_images(dpi_threshold=180, dpi_target=144, quality=75, lossy=True)
            except Exception:
                _downsample_pdf_images(doc, max_dim=1600, jpeg_quality=75)
            doc.save(output_path, garbage=4, deflate=True, clean=True)
        else:  # high
            try:
                doc.rewrite_images(dpi_threshold=120, dpi_target=96, quality=50, lossy=True)
            except Exception:
                _downsample_pdf_images(doc, max_dim=1100, jpeg_quality=50)
            doc.save(output_path, garbage=4, deflate=True, clean=True)
    finally:
        doc.close()

    compressed_size = os.path.getsize(output_path)

    # For high compression, if image rewrite did not shrink an already dense/vector PDF,
    # also test rasterized re-encode and keep whichever is smaller.
    if level == "high" and compressed_size >= original_size * 0.95:
        raster_tmp = output_path + ".raster.pdf"
        src = fitz.open(input_path)
        out_pdf = fitz.open()
        try:
            zoom = 110 / 72.0
            mat = fitz.Matrix(zoom, zoom)
            for page in src:
                pix = page.get_pixmap(matrix=mat, alpha=False)
                pil = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                buf = io.BytesIO()
                pil.save(buf, format="JPEG", quality=55, optimize=True)
                pil.close()
                rect = page.rect
                new_page = out_pdf.new_page(width=rect.width, height=rect.height)
                new_page.insert_image(rect, stream=buf.getvalue())
            out_pdf.save(raster_tmp, garbage=4, deflate=True)
        finally:
            src.close()
            out_pdf.close()

        if os.path.isfile(raster_tmp):
            if os.path.getsize(raster_tmp) < compressed_size:
                os.replace(raster_tmp, output_path)
                compressed_size = os.path.getsize(output_path)
            else:
                cleanup_files(raster_tmp)

    return {
        "original_size": original_size,
        "compressed_size": compressed_size,
        "level": level,
    }


def rotate_pdf(
    input_path: str, output_path: str, angle: int, pages_spec: str = ""
) -> int:
    """Rotate all or selected PDF pages by 90, 180, or 270 degrees clockwise."""
    if angle not in {90, 180, 270}:
        raise ValueError("Rotation angle must be 90, 180, or 270 degrees.")

    reader = PdfReader(input_path)
    _ensure_unencrypted_pypdf(reader)
    total_pages = len(reader.pages)

    if pages_spec and pages_spec.strip():
        target_indices = set(parse_page_selection(pages_spec, total_pages))
    else:
        target_indices = set(range(total_pages))

    writer = PdfWriter()
    for idx, page in enumerate(reader.pages):
        if idx in target_indices:
            page.rotate(angle)
        writer.add_page(page)

    with open(output_path, "wb") as f:
        writer.write(f)
    return len(target_indices)


def delete_pdf_pages(input_path: str, output_path: str, pages_spec: str) -> tuple[int, int]:
    """Delete specified pages from a PDF. Returns (remaining_pages, deleted_count)."""
    reader = PdfReader(input_path)
    _ensure_unencrypted_pypdf(reader)
    total_pages = len(reader.pages)

    to_delete = set(parse_page_selection(pages_spec, total_pages))
    if len(to_delete) >= total_pages:
        raise ValueError(
            f"Cannot delete all {total_pages} pages. At least one page must remain in the PDF."
        )

    writer = PdfWriter()
    for idx, page in enumerate(reader.pages):
        if idx not in to_delete:
            writer.add_page(page)

    with open(output_path, "wb") as f:
        writer.write(f)
    return total_pages - len(to_delete), len(to_delete)


def protect_pdf(input_path: str, output_path: str, password: str) -> None:
    """Encrypt a PDF document with a password using pypdf."""
    if not password or len(password) < 3:
        raise ValueError("Please provide a password with at least 3 characters.")

    reader = PdfReader(input_path)
    if reader.is_encrypted:
        raise ValueError("This PDF is already password-protected.")

    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    writer.encrypt(password, algorithm="AES-256")
    with open(output_path, "wb") as f:
        writer.write(f)


def get_pdf_info(input_path: str, original_name: str, size_bytes: int) -> dict:
    """Return file name, file size, total page count, and metadata for a PDF."""
    reader = PdfReader(input_path)
    is_encrypted = reader.is_encrypted
    page_count = 0
    metadata_dict = {}
    dimensions = None

    if not is_encrypted:
        page_count = len(reader.pages)
        raw_meta = reader.metadata or {}
        metadata_dict = {
            "title": str(raw_meta.get("/Title") or "") or None,
            "author": str(raw_meta.get("/Author") or "") or None,
            "creator": str(raw_meta.get("/Creator") or "") or None,
            "producer": str(raw_meta.get("/Producer") or "") or None,
        }
        if page_count > 0:
            box = reader.pages[0].mediabox
            width_pt = float(box.width)
            height_pt = float(box.height)
            dimensions = {
                "width_pt": round(width_pt, 1),
                "height_pt": round(height_pt, 1),
                "width_in": round(width_pt / 72.0, 2),
                "height_in": round(height_pt / 72.0, 2),
            }
    else:
        doc = fitz.open(input_path)
        try:
            page_count = doc.page_count
        except Exception:
            page_count = 0
        finally:
            doc.close()

    return {
        "filename": original_name,
        "file_size_bytes": size_bytes,
        "page_count": page_count,
        "is_encrypted": is_encrypted,
        "first_page_dimensions": dimensions,
        "metadata": metadata_dict,
    }

import io
import os
import time
import uuid
import zipfile
from typing import Iterable, Tuple

from flask import send_file
from PIL import Image
from pypdf import PdfReader
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

MAX_FILE_SIZE_BYTES = 150 * 1024 * 1024  # 150 MB

EXTENSION_GROUPS = {
    "pdf": {"pdf"},
    "docx": {"docx"},
    "xlsx": {"xlsx", "xlsm"},
    "image": {"jpg", "jpeg", "png"},
}


class FileValidationError(ValueError):
    """Raised when an uploaded file fails extension, size, or content validation."""


def get_extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


def validate_magic_and_content(file_path: str, expected_type: str) -> None:
    """Validate file signature and structural integrity for the expected type."""
    if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
        raise FileValidationError("Uploaded file is empty.")

    if expected_type == "pdf":
        with open(file_path, "rb") as f:
            header = f.read(1024)
        if b"%PDF-" not in header:
            raise FileValidationError("Invalid PDF file: missing PDF header signature.")
        try:
            reader = PdfReader(file_path)
            if not reader.is_encrypted and len(reader.pages) == 0:
                raise FileValidationError("The PDF file contains no pages.")
        except FileValidationError:
            raise
        except Exception as exc:
            raise FileValidationError(f"Corrupted or unreadable PDF file: {exc}") from exc

    elif expected_type == "docx":
        if not zipfile.is_zipfile(file_path):
            raise FileValidationError("Invalid Word document: please upload a valid .docx file.")
        with zipfile.ZipFile(file_path, "r") as zf:
            if "word/document.xml" not in zf.namelist():
                raise FileValidationError("Invalid .docx archive: missing document content.")

    elif expected_type == "xlsx":
        if not zipfile.is_zipfile(file_path):
            raise FileValidationError("Invalid Excel workbook: please upload a valid .xlsx file.")
        with zipfile.ZipFile(file_path, "r") as zf:
            if not any(name.startswith("xl/") for name in zf.namelist()):
                raise FileValidationError("Invalid .xlsx archive: missing spreadsheet data.")

    elif expected_type == "image":
        try:
            with Image.open(file_path) as img:
                img.verify()
            with Image.open(file_path) as img:
                if img.format not in {"JPEG", "PNG"}:
                    raise FileValidationError("Unsupported image content. Only JPG and PNG images are allowed.")
        except FileValidationError:
            raise
        except Exception as exc:
            raise FileValidationError(f"Invalid or corrupted image file: {exc}") from exc


def save_uploaded_file(
    file_storage: FileStorage, upload_dir: str, expected_type: str
) -> Tuple[str, str, int]:
    """
    Validate, sanitize, and save an uploaded file to a temporary upload directory.
    Returns (saved_path, original_clean_name, size_bytes).
    """
    if not file_storage or not file_storage.filename:
        raise FileValidationError("No file was selected for upload.")

    raw_ext = get_extension(file_storage.filename)
    original_name = secure_filename(file_storage.filename)
    if not original_name or (raw_ext and get_extension(original_name) != raw_ext):
        original_name = f"document.{raw_ext}" if raw_ext else "document"

    ext = get_extension(original_name)
    allowed = EXTENSION_GROUPS.get(expected_type, set())
    if ext not in allowed:
        allowed_str = ", ".join(f".{e}" for e in sorted(allowed))
        raise FileValidationError(f"Invalid file format '.{ext}'. Allowed format(s): {allowed_str}.")

    os.makedirs(upload_dir, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}_{original_name}"
    saved_path = os.path.join(upload_dir, unique_name)

    file_storage.save(saved_path)
    size_bytes = os.path.getsize(saved_path)
    if size_bytes > MAX_FILE_SIZE_BYTES:
        cleanup_files(saved_path)
        raise FileValidationError("File exceeds the maximum allowed size of 150 MB.")

    try:
        validate_magic_and_content(saved_path, expected_type)
    except Exception:
        cleanup_files(saved_path)
        raise

    return saved_path, original_name, size_bytes


def cleanup_files(*paths: str) -> None:
    """Delete temporary files safely without raising if already removed."""
    for path in paths:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


def cleanup_old_files(directories: Iterable[str], max_age_seconds: int = 300) -> None:
    """Remove leftover temporary files older than max_age_seconds."""
    now = time.time()
    for directory in directories:
        if not os.path.isdir(directory):
            continue
        for entry in os.scandir(directory):
            if entry.is_file() and entry.name != ".gitkeep":
                try:
                    if now - entry.stat().st_mtime > max_age_seconds:
                        os.remove(entry.path)
                except OSError:
                    pass


def send_and_cleanup(
    output_path: str,
    download_name: str,
    mimetype: str,
    extra_headers: dict | None = None,
):
    """
    Read the generated output file into memory, remove the temporary file from disk
    immediately (avoiding Windows file-handle locks), and return it as a download response.
    """
    output_size = os.path.getsize(output_path)
    with open(output_path, "rb") as f:
        data = f.read()
    cleanup_files(output_path)

    buffer = io.BytesIO(data)
    buffer.seek(0)
    response = send_file(
        buffer,
        mimetype=mimetype,
        as_attachment=True,
        download_name=download_name,
    )
    response.headers["X-Output-Filename"] = download_name
    response.headers["X-Output-Size"] = str(output_size)
    if extra_headers:
        for k, v in extra_headers.items():
            response.headers[k] = str(v)
    return response

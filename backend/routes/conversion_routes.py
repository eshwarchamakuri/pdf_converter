import os
import uuid

from flask import Blueprint, current_app, jsonify, request

from services.conversion_service import (
    excel_to_pdf,
    images_to_pdf,
    pdf_to_images,
    pdf_to_word,
    word_to_pdf,
)
from services.file_utils import (
    FileValidationError,
    cleanup_files,
    cleanup_old_files,
    save_uploaded_file,
    send_and_cleanup,
)

conversion_bp = Blueprint("conversion", __name__, url_prefix="/api")


def _get_dirs():
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    output_dir = current_app.config["OUTPUT_FOLDER"]
    cleanup_old_files([upload_dir, output_dir])
    return upload_dir, output_dir


@conversion_bp.route("/pdf-to-word", methods=["POST"])
def handle_pdf_to_word():
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "pdf")
        base = os.path.splitext(clean_name)[0]
        download_name = f"{base}.docx"
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")

        pdf_to_word(input_path, output_path)
        return send_and_cleanup(
            output_path,
            download_name,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            extra_headers={"X-Original-Size": orig_size},
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"PDF to Word conversion failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@conversion_bp.route("/word-to-pdf", methods=["POST"])
def handle_word_to_pdf():
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "docx")
        base = os.path.splitext(clean_name)[0]
        download_name = f"{base}.pdf"
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")

        engine = word_to_pdf(input_path, output_path)
        return send_and_cleanup(
            output_path,
            download_name,
            "application/pdf",
            extra_headers={"X-Original-Size": orig_size, "X-Conversion-Engine": engine},
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"Word to PDF conversion failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@conversion_bp.route("/jpg-to-pdf", methods=["POST"])
def handle_jpg_to_pdf():
    upload_dir, output_dir = _get_dirs()
    saved_paths: list[str] = []
    output_path = None
    try:
        files = request.files.getlist("files") or request.files.getlist("file")
        if not files or all(not f.filename for f in files):
            raise FileValidationError("Please upload at least one JPG or PNG image.")

        first_name = None
        total_orig_size = 0
        for f in files:
            path, clean_name, size_bytes = save_uploaded_file(f, upload_dir, "image")
            saved_paths.append(path)
            total_orig_size += size_bytes
            if first_name is None:
                first_name = os.path.splitext(clean_name)[0]

        page_size = request.form.get("pageSize", "auto").lower()
        download_name = (
            f"{first_name}.pdf" if len(saved_paths) == 1 else f"{first_name}_images.pdf"
        )
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")

        images_to_pdf(saved_paths, output_path, page_size=page_size)
        return send_and_cleanup(
            output_path,
            download_name,
            "application/pdf",
            extra_headers={"X-Original-Size": total_orig_size, "X-Page-Count": len(saved_paths)},
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"Image to PDF conversion failed: {exc}"}), 500
    finally:
        cleanup_files(*saved_paths)


def _handle_pdf_to_image_format(img_format: str):
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "pdf")
        base = os.path.splitext(clean_name)[0]
        dpi = int(request.form.get("dpi") or 150)
        dpi = max(72, min(dpi, 300))

        output_path, download_name, mimetype, page_count = pdf_to_images(
            input_path, output_dir, base, img_format=img_format, dpi=dpi
        )
        return send_and_cleanup(
            output_path,
            download_name,
            mimetype,
            extra_headers={"X-Original-Size": orig_size, "X-Page-Count": page_count},
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"PDF to {img_format.upper()} conversion failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@conversion_bp.route("/pdf-to-jpg", methods=["POST"])
def handle_pdf_to_jpg():
    return _handle_pdf_to_image_format("jpg")


@conversion_bp.route("/pdf-to-png", methods=["POST"])
def handle_pdf_to_png():
    return _handle_pdf_to_image_format("png")


@conversion_bp.route("/excel-to-pdf", methods=["POST"])
def handle_excel_to_pdf():
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "xlsx")
        base = os.path.splitext(clean_name)[0]
        download_name = f"{base}.pdf"
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")

        engine = excel_to_pdf(input_path, output_path)
        return send_and_cleanup(
            output_path,
            download_name,
            "application/pdf",
            extra_headers={"X-Original-Size": orig_size, "X-Conversion-Engine": engine},
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"Excel to PDF conversion failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)

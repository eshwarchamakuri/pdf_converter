import os
import re
import uuid

from flask import Blueprint, current_app, jsonify, request

from services.file_utils import (
    FileValidationError,
    cleanup_files,
    cleanup_old_files,
    save_uploaded_file,
    send_and_cleanup,
)
from services.management_service import (
    compress_pdf,
    delete_pdf_pages,
    get_pdf_info,
    merge_pdfs,
    protect_pdf,
    rotate_pdf,
    split_pdf,
)

management_bp = Blueprint("management", __name__, url_prefix="/api")


def _get_dirs():
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    output_dir = current_app.config["OUTPUT_FOLDER"]
    cleanup_old_files([upload_dir, output_dir])
    return upload_dir, output_dir


@management_bp.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "service": "PDF Converter Backend"})


@management_bp.route("/merge-pdf", methods=["POST"])
def handle_merge_pdf():
    upload_dir, output_dir = _get_dirs()
    saved_paths: list[str] = []
    output_path = None
    try:
        files = request.files.getlist("files") or request.files.getlist("file")
        if not files or len(files) < 2:
            raise FileValidationError("Please upload at least 2 PDF files to merge.")

        total_orig_size = 0
        for f in files:
            path, _, size_bytes = save_uploaded_file(f, upload_dir, "pdf")
            saved_paths.append(path)
            total_orig_size += size_bytes

        download_name = "merged_document.pdf"
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")
        total_pages = merge_pdfs(saved_paths, output_path)

        return send_and_cleanup(
            output_path,
            download_name,
            "application/pdf",
            extra_headers={"X-Original-Size": total_orig_size, "X-Page-Count": total_pages},
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"Merge PDF failed: {exc}"}), 500
    finally:
        cleanup_files(*saved_paths)


@management_bp.route("/split-pdf", methods=["POST"])
def handle_split_pdf():
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "pdf")
        base = os.path.splitext(clean_name)[0]
        mode = request.form.get("mode", "range").lower()
        pages_spec = request.form.get("pages", "")

        output_path, download_name, mimetype, extracted_count = split_pdf(
            input_path, output_dir, base, mode=mode, pages_spec=pages_spec
        )
        return send_and_cleanup(
            output_path,
            download_name,
            mimetype,
            extra_headers={"X-Original-Size": orig_size, "X-Page-Count": extracted_count},
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"Split PDF failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@management_bp.route("/compress-pdf", methods=["POST"])
def handle_compress_pdf():
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "pdf")
        base = os.path.splitext(clean_name)[0]
        level = request.form.get("level", "medium").lower()
        download_name = f"{base}_compressed.pdf"
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")

        stats = compress_pdf(input_path, output_path, level=level)
        return send_and_cleanup(
            output_path,
            download_name,
            "application/pdf",
            extra_headers={
                "X-Original-Size": stats["original_size"],
                "X-Compression-Level": stats["level"],
            },
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"Compress PDF failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@management_bp.route("/rotate-pdf", methods=["POST"])
def handle_rotate_pdf():
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "pdf")
        base = os.path.splitext(clean_name)[0]
        angle_raw = request.form.get("angle", "90")
        if not str(angle_raw).isdigit():
            raise ValueError("Rotation angle must be 90, 180, or 270.")
        angle = int(angle_raw)
        pages_spec = request.form.get("pages", "")

        download_name = f"{base}_rotated_{angle}.pdf"
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")

        rotated_count = rotate_pdf(input_path, output_path, angle=angle, pages_spec=pages_spec)
        return send_and_cleanup(
            output_path,
            download_name,
            "application/pdf",
            extra_headers={"X-Original-Size": orig_size, "X-Rotated-Pages": rotated_count},
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"Rotate PDF failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@management_bp.route("/delete-pages", methods=["POST"])
def handle_delete_pages():
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "pdf")
        base = os.path.splitext(clean_name)[0]
        pages_spec = request.form.get("pages", "")

        download_name = f"{base}_edited.pdf"
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")

        remaining, deleted = delete_pdf_pages(input_path, output_path, pages_spec=pages_spec)
        return send_and_cleanup(
            output_path,
            download_name,
            "application/pdf",
            extra_headers={
                "X-Original-Size": orig_size,
                "X-Remaining-Pages": remaining,
                "X-Deleted-Pages": deleted,
            },
        )
    except FileValidationError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        cleanup_files(output_path)
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        cleanup_files(output_path)
        return jsonify({"error": f"Delete PDF pages failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@management_bp.route("/protect-pdf", methods=["POST"])
def handle_protect_pdf():
    upload_dir, output_dir = _get_dirs()
    input_path = None
    output_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "pdf")
        base = os.path.splitext(clean_name)[0]
        password = request.form.get("password", "")

        download_name = f"{base}_protected.pdf"
        output_path = os.path.join(output_dir, f"{uuid.uuid4().hex}_{download_name}")

        protect_pdf(input_path, output_path, password=password)
        return send_and_cleanup(
            output_path,
            download_name,
            "application/pdf",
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
        return jsonify({"error": f"Protect PDF failed: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@management_bp.route("/pdf-info", methods=["POST"])
def handle_pdf_info():
    upload_dir, _ = _get_dirs()
    input_path = None
    try:
        file = request.files.get("file")
        input_path, clean_name, orig_size = save_uploaded_file(file, upload_dir, "pdf")
        info = get_pdf_info(input_path, clean_name, orig_size)
        return jsonify(info), 200
    except FileValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Failed to inspect PDF: {exc}"}), 500
    finally:
        cleanup_files(input_path)


@management_bp.route("/contact", methods=["POST"])
def handle_contact():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    message = str(data.get("message", "")).strip()

    if len(name) < 2:
        return jsonify({"error": "Please enter your name (at least 2 characters)."}), 400
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(message) < 5:
        return jsonify({"error": "Please enter a message (at least 5 characters)."}), 400

    return jsonify(
        {
            "success": True,
            "message": "Thank you for contacting us! Your message has been received.",
        }
    ), 200

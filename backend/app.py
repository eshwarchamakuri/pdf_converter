import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from flask import Flask, jsonify
from flask_cors import CORS

from routes.conversion_routes import conversion_bp
from routes.management_routes import management_bp
from services.file_utils import MAX_FILE_SIZE_BYTES, cleanup_old_files


def create_app() -> Flask:
    app = Flask(__name__)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    upload_dir = os.path.join(base_dir, "uploads")
    output_dir = os.path.join(base_dir, "outputs")
    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    app.config["UPLOAD_FOLDER"] = upload_dir
    app.config["OUTPUT_FOLDER"] = output_dir
    app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE_BYTES

    CORS(
        app,
        resources={r"/api/*": {"origins": "*"}},
        expose_headers=[
            "Content-Disposition",
            "X-Output-Filename",
            "X-Output-Size",
            "X-Original-Size",
            "X-Page-Count",
            "X-Compression-Level",
            "X-Rotated-Pages",
            "X-Remaining-Pages",
            "X-Deleted-Pages",
            "X-Conversion-Engine",
        ],
    )

    app.register_blueprint(conversion_bp)
    app.register_blueprint(management_bp)

    # Sweep any stale temporary files on startup
    cleanup_old_files([upload_dir, output_dir], max_age_seconds=60)

    @app.errorhandler(413)
    def handle_file_too_large(_err):
        return (
            jsonify({"error": "File exceeds the maximum upload limit of 150 MB."}),
            413,
        )

    @app.errorhandler(404)
    def handle_not_found(_err):
        return jsonify({"error": "Requested API endpoint was not found."}), 404

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        app.logger.exception("Unhandled server error: %s", err)
        return jsonify({"error": f"Internal server error: {err}"}), 500

    @app.route("/", methods=["GET"])
    def index():
        return jsonify(
            {
                "name": "PDF Converter – All-in-One PDF Tools API",
                "status": "running",
                "max_upload_mb": 150,
            }
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False, threaded=True)

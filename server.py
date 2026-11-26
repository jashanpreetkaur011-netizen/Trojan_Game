#!/usr/bin/env python3
"""
University Cybersecurity Lab: Test Image Receiver Server
---------------------------------------------------------
A lightweight Flask server that accepts authenticated PNG/JPEG image uploads,
validates integrity, enforces size/type restrictions, and displays the latest
image on an auto-refreshing dashboard.
"""

import os
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    send_from_directory,
    abort,
)
from werkzeug.utils import secure_filename
from PIL import Image

# Initialize application
app = Flask(__name__)

# --- Configuration ---
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

META_FILE = UPLOAD_DIR / "latest_meta.json"

# Configurable Upload Authentication Token
AUTH_TOKEN = os.getenv("AUTH_TOKEN", "lab-auth-token-2026")

# Enforce 5 MB maximum request size
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}
ALLOWED_PIL_FORMATS = {"PNG", "JPEG"}


def get_token_from_request():
    """Extract auth token from headers (Authorization or X-Auth-Token) or form data."""
    # 1. Check Authorization header (Bearer <token>)
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()

    # 2. Check X-Auth-Token header
    if "X-Auth-Token" in request.headers:
        return request.headers.get("X-Auth-Token").strip()

    # 3. Check form or query parameter as fallback
    if "token" in request.form:
        return request.form.get("token").strip()
    if "token" in request.args:
        return request.args.get("token").strip()

    return None


def is_allowed_extension(filename):
    """Check if filename has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def load_latest_metadata():
    """Load latest uploaded image metadata from disk if present."""
    if META_FILE.exists():
        try:
            with open(META_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            app.logger.warning("Failed to read metadata file: %s", e)
    return None


def save_latest_metadata(meta_dict):
    """Persist latest uploaded image metadata to disk."""
    try:
        with open(META_FILE, "w", encoding="utf-8") as f:
            json.dump(meta_dict, f, indent=2)
    except Exception as e:
        app.logger.error("Failed to write metadata file: %s", e)


# --- Error Handlers ---
@app.errorhandler(413)
def request_entity_too_large(error):
    return (
        jsonify(
            {
                "status": "error",
                "error": "File Too Large",
                "message": "Uploaded file exceeds the maximum allowed size of 5 MB.",
            }
        ),
        413,
    )


# --- Routes ---
@app.route("/")
def index():
    """Render the dashboard displaying the latest uploaded test image."""
    latest_meta = load_latest_metadata()
    return render_template(
        "index.html",
        latest=latest_meta,
        auth_token_hint=AUTH_TOKEN[:4] + "****" if len(AUTH_TOKEN) > 4 else "****",
    )


@app.route("/api/upload", methods=["POST"])
def upload_image():
    """
    Authenticated endpoint to accept test image uploads.
    Validates token, file existence, extension, and verifies image content with PIL.
    """
    # 1. Authentication check
    client_token = get_token_from_request()
    if not client_token or client_token != AUTH_TOKEN:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Unauthorized",
                    "message": "Invalid or missing authentication token. Provide via 'Authorization: Bearer <token>' or 'X-Auth-Token'.",
                }
            ),
            401,
        )

    # 2. File extraction (supports 'file' or 'image' field)
    uploaded_file = None
    if "file" in request.files:
        uploaded_file = request.files["file"]
    elif "image" in request.files:
        uploaded_file = request.files["image"]

    if not uploaded_file or uploaded_file.filename == "":
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Bad Request",
                    "message": "No file provided in form-data. Please attach a file under key 'file' or 'image'.",
                }
            ),
            400,
        )

    # 3. Extension validation
    raw_filename = uploaded_file.filename
    if not is_allowed_extension(raw_filename):
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Unsupported Media Type",
                    "message": f"File extension not permitted. Allowed extensions are: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
                }
            ),
            415,
        )

    # 4. Content validation with Pillow
    try:
        # Inspect image without saving yet
        img = Image.open(uploaded_file.stream)
        img_format = img.format
        if img_format not in ALLOWED_PIL_FORMATS:
            return (
                jsonify(
                    {
                        "status": "error",
                        "error": "Invalid Image Format",
                        "message": f"Detected image format '{img_format}' is not permitted. Only PNG and JPEG are accepted.",
                    }
                ),
                415,
            )

        width, height = img.size
        # Reset file stream position after reading
        uploaded_file.stream.seek(0)
    except Exception as e:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Corrupt or Invalid Image",
                    "message": f"File failed image integrity verification: {str(e)}",
                }
            ),
            400,
        )

    # 5. Save file safely
    timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    clean_name = secure_filename(raw_filename) or f"upload.{img_format.lower()}"
    saved_filename = f"capture_{timestamp_str}_{clean_name}"
    save_path = UPLOAD_DIR / saved_filename

    try:
        uploaded_file.save(str(save_path))
        file_size_bytes = save_path.stat().st_size
    except Exception as e:
        return (
            jsonify(
                {
                    "status": "error",
                    "error": "Server Storage Error",
                    "message": f"Failed to write image to disk: {str(e)}",
                }
            ),
            500,
        )

    # 6. Record metadata
    meta = {
        "filename": saved_filename,
        "original_name": clean_name,
        "format": img_format,
        "width": width,
        "height": height,
        "size_bytes": file_size_bytes,
        "size_kb": round(file_size_bytes / 1024, 2),
        "uploaded_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "timestamp_epoch": time.time(),
        "client_ip": request.remote_addr,
        "url": f"/uploads/{saved_filename}",
    }
    save_latest_metadata(meta)

    return (
        jsonify(
            {
                "status": "success",
                "message": "Image successfully validated and stored.",
                "data": meta,
            }
        ),
        200,
    )


@app.route("/api/latest")
def api_latest():
    """Return JSON metadata of the latest uploaded image."""
    latest_meta = load_latest_metadata()
    if not latest_meta:
        return jsonify({"status": "empty", "message": "No images uploaded yet."}), 200
    return jsonify({"status": "success", "data": latest_meta}), 200


@app.route("/uploads/<path:filename>")
def serve_upload(filename):
    """Serve uploaded image safely from the uploads directory."""
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() in ("true", "1", "yes")

    print("=" * 60)
    print("  University Cybersecurity Lab: Test Image Receiver Server")
    print(f"  Listening on: http://{host}:{port}")
    print(f"  Authentication Token: {AUTH_TOKEN}")
    print(f"  Upload Folder: {UPLOAD_DIR}")
    print(f"  Max File Size: 5 MB")
    print("=" * 60)

    app.run(host=host, port=port, debug=debug_mode)

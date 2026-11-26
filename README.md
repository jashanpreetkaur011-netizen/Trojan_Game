# University Cybersecurity Lab: Test Image Receiver Server

A lightweight, secure Python Flask web server and telemetry dashboard designed for educational cybersecurity and defensive web application development labs.

The server accepts authenticated image uploads (PNG and JPEG), inspects and validates the file headers, dimensions, and sizes to ensure integrity, stores the latest received image, and presents it on a responsive dashboard that automatically updates every 30 seconds.

---

## Project Structure

```text
.
├── server.py              # Main Flask application: authenticated upload API & dashboard
├── templates/
│   └── index.html         # Modern web dashboard with 30s auto-refresh & countdown
├── test_client.py         # Test utility to generate synthetic test patterns and test uploads
├── requirements.txt       # Python dependencies (Flask, Pillow, requests)
└── README.md              # Installation, configuration, and testing guide
```

### File Explanations

1. **[`server.py`](file:///home/admin/trojan/server.py)**:
   - **Authentication**: Validates request tokens against `AUTH_TOKEN` (via `X-Auth-Token` header, `Authorization: Bearer <token>`, or form fields).
   - **Validation**: Enforces a 5 MB maximum file size limit, checks file extensions (`.png`, `.jpg`, `.jpeg`), and opens the file buffer with PIL (`Pillow`) to verify genuine image binary structures (preventing file masquerading).
   - **Sanitization**: Uses `werkzeug.utils.secure_filename` to prevent path traversal attacks.
   - **Endpoints**:
     - `GET /`: Renders the preview dashboard.
     - `POST /api/upload`: Authenticated endpoint that accepts and validates files.
     - `GET /api/latest`: JSON metadata endpoint for the latest upload.
     - `GET /uploads/<filename>`: Safely serves stored images.

2. **[`templates/index.html`](file:///home/admin/trojan/templates/index.html)**:
   - Displays the latest received image and metadata (dimensions, size, timestamp, client IP).
   - Automatically refreshes every 30 seconds via both HTML meta refresh and client-side JavaScript polling.
   - Includes a visual countdown bar and click-to-zoom modal.

3. **[`test_client.py`](file:///home/admin/trojan/test_client.py)**:
   - A helper script that can generate a customized synthetic test image (with color bars, gradient, and timestamp) using Pillow and upload it to the server.
   - Can also upload any user-provided PNG or JPEG file.

---

## Installation & Setup on Linux

### 1. Prerequisites
Ensure Python 3.9+ and pip are installed:
```bash
python3 --version
python3 -m pip --version
```

### 2. (Optional) Create and Activate a Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
python3 -m pip install -r requirements.txt
```

---

## Running the Server

### Default Startup (Localhost:5000)
By default, the server binds to `127.0.0.1` on port `5000` with the default token `lab-auth-token-2026`:
```bash
python3 server.py
```

### Custom Configuration (Environment Variables)
You can configure the host, port, and authentication token via environment variables:
```bash
export HOST="127.0.0.1"
export PORT="5000"
export AUTH_TOKEN="my-custom-secure-token"

python3 server.py
```

When started, access the web dashboard in your browser at:
```
http://127.0.0.1:5000
```

---

## Testing the Upload API

### Option A: Using the Provided `test_client.py`

1. **Generate and upload a synthetic test pattern automatically:**
   ```bash
   python3 test_client.py --url http://127.0.0.1:5000 --token lab-auth-token-2026
   ```

2. **Upload your own custom image file:**
   ```bash
   python3 test_client.py --url http://127.0.0.1:5000 --token lab-auth-token-2026 --image /path/to/my_image.png
   ```

---

### Option B: Using `curl`

1. **Create a quick test image with ImageMagick or Python:**
   ```bash
   python3 -c "from PIL import Image; Image.new('RGB', (400, 200), color=(56, 189, 248)).save('sample.png')"
   ```

2. **Send authenticated upload request:**
   ```bash
   curl -X POST \
     -H "X-Auth-Token: lab-auth-token-2026" \
     -F "file=@sample.png" \
     http://127.0.0.1:5000/api/upload
   ```

   **Expected Success Response (HTTP 200):**
   ```json
   {
     "status": "success",
     "message": "Image successfully validated and stored.",
     "data": {
       "client_ip": "127.0.0.1",
       "filename": "capture_20261020_043000_sample.png",
       "format": "PNG",
       "height": 200,
       "original_name": "sample.png",
       "size_bytes": 1284,
       "size_kb": 1.25,
       "timestamp_epoch": 1792485000.0,
       "uploaded_at": "2026-10-20 04:30:00 UTC",
       "url": "/uploads/capture_20261020_043000_sample.png",
       "width": 400
     }
   }
   ```

---

## Defensive & Security Features

| Feature | Implementation | Purpose |
| :--- | :--- | :--- |
| **Token Authentication** | Checks `X-Auth-Token` / `Bearer` token | Prevents unauthenticated parties from uploading data |
| **Content Verification** | PIL `Image.open` format check | Blocks non-image payloads disguised with `.png` extensions |
| **Size Limit Enforcement** | Flask `MAX_CONTENT_LENGTH = 5MB` | Mitigates Denial-of-Service via large disk-filling payloads |
| **Filename Sanitization** | `werkzeug.utils.secure_filename` | Prevents directory traversal attacks (`../../`) |
| **Strict File Types** | Whitelist: `.png`, `.jpg`, `.jpeg` | Disallows executable or script files (`.exe`, `.sh`, `.php`) |

---

## Testing Error Handling

You can verify that the server properly rejects invalid requests:

1. **Unauthorized Token (HTTP 401):**
   ```bash
   curl -i -X POST -H "X-Auth-Token: wrong-token" -F "file=@sample.png" http://127.0.0.1:5000/api/upload
   ```

2. **Disallowed File Extension (HTTP 415):**
   ```bash
   echo "test text" > test.txt
   curl -i -X POST -H "X-Auth-Token: lab-auth-token-2026" -F "file=@test.txt" http://127.0.0.1:5000/api/upload
   ```

3. **Fake Image Extension / Content Mismatch (HTTP 400):**
   ```bash
   echo "Not a real png" > fake.png
   curl -i -X POST -H "X-Auth-Token: lab-auth-token-2026" -F "file=@fake.png" http://127.0.0.1:5000/api/upload
   ```

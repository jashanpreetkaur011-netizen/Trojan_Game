#!/usr/bin/env python3
"""
Unit and integration test suite for the Flask image receiver server.
Tests authentication, file validation, security constraints, and metadata retrieval.
"""

import io
import unittest
from PIL import Image
from server import app, AUTH_TOKEN


class ServerTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()

    def _create_sample_png_bytes(self, color=(30, 144, 255), size=(100, 100)):
        """Generate in-memory PNG bytes."""
        img = Image.new("RGB", size, color=color)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        return buf

    def test_dashboard_renders(self):
        """Test GET / returns 200 and loads HTML template."""
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Cybersecurity Lab", res.data)

    def test_upload_missing_token(self):
        """Test upload without token returns 401 Unauthorized."""
        buf = self._create_sample_png_bytes()
        res = self.client.post(
            "/api/upload",
            data={"file": (buf, "test.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 401)
        self.assertIn(b"Unauthorized", res.data)

    def test_upload_invalid_token(self):
        """Test upload with wrong token returns 401 Unauthorized."""
        buf = self._create_sample_png_bytes()
        res = self.client.post(
            "/api/upload",
            headers={"X-Auth-Token": "incorrect-token"},
            data={"file": (buf, "test.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 401)
        self.assertIn(b"Unauthorized", res.data)

    def test_upload_disallowed_extension(self):
        """Test upload of non-image file type returns 415."""
        res = self.client.post(
            "/api/upload",
            headers={"X-Auth-Token": AUTH_TOKEN},
            data={"file": (io.BytesIO(b"Hello text"), "test.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 415)
        self.assertIn(b"Unsupported Media Type", res.data)

    def test_upload_corrupt_image(self):
        """Test upload of non-image disguised with .png extension returns 400."""
        res = self.client.post(
            "/api/upload",
            headers={"X-Auth-Token": AUTH_TOKEN},
            data={"file": (io.BytesIO(b"Not really a png image"), "corrupt.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn(b"Corrupt or Invalid Image", res.data)

    def test_upload_valid_png(self):
        """Test valid authenticated upload succeeds with 200."""
        buf = self._create_sample_png_bytes(size=(200, 150))
        res = self.client.post(
            "/api/upload",
            headers={"X-Auth-Token": AUTH_TOKEN},
            data={"file": (buf, "valid_sample.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)
        json_data = res.get_json()
        self.assertEqual(json_data["status"], "success")
        self.assertEqual(json_data["data"]["format"], "PNG")
        self.assertEqual(json_data["data"]["width"], 200)
        self.assertEqual(json_data["data"]["height"], 150)

        # Check /api/latest
        latest_res = self.client.get("/api/latest")
        self.assertEqual(latest_res.status_code, 200)
        latest_json = latest_res.get_json()
        self.assertEqual(latest_json["status"], "success")
        self.assertEqual(latest_json["data"]["width"], 200)

        # Check image serving endpoint
        img_url = json_data["data"]["url"]
        serve_res = self.client.get(img_url)
        self.assertEqual(serve_res.status_code, 200)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""
University Cybersecurity Lab: Test Image Upload Client
-------------------------------------------------------
Generates a test pattern image or uploads an existing PNG/JPEG image to
the lab receiver server with token-based authentication.
"""

import sys
import os
import argparse
from datetime import datetime
import requests
from PIL import Image, ImageDraw, ImageFont


def create_synthetic_test_image(output_path="test_pattern.png", width=640, height=360):
    """Generate a clean synthetic test image with timestamp and gradient."""
    # Create gradient background
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)

    for y in range(height):
        # Slate to deep blue-purple vertical gradient
        r = int(15 + (y / height) * 35)
        g = int(23 + (y / height) * 55)
        b = int(42 + (y / height) * 95)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Draw border
    draw.rectangle([(8, 8), (width - 9, height - 9)], outline=(56, 189, 248), width=2)

    # Draw central test card
    draw.rectangle([(40, 40), (width - 40, height - 40)], fill=(22, 30, 49), outline=(129, 140, 248), width=2)

    # Draw text information
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    draw.text((60, 60), "CYBERSECURITY LAB TEST PATTERN", fill=(56, 189, 248))
    draw.text((60, 95), f"Captured Timestamp: {now_str}", fill=(241, 245, 249))
    draw.text((60, 130), f"Resolution: {width} x {height} px", fill=(148, 163, 184))
    draw.text((60, 165), "Verification Mode: Authorized Educational Sample", fill=(52, 211, 153))

    # Draw colored test bars at bottom
    bar_width = (width - 120) // 5
    colors = [(239, 68, 68), (245, 158, 11), (16, 185, 129), (59, 130, 246), (168, 85, 247)]
    for i, color in enumerate(colors):
        x1 = 60 + i * bar_width
        x2 = x1 + bar_width - 4
        draw.rectangle([(x1, 230), (x2, 290)], fill=color)

    img.save(output_path, format="PNG")
    print(f"[+] Generated synthetic test image: {output_path} ({os.path.getsize(output_path)} bytes)")
    return output_path


def upload_image(server_url, image_path, token):
    """Upload an image to the server with authentication and error handling."""
    if not os.path.exists(image_path):
        print(f"[-] Error: File not found at '{image_path}'")
        return False

    upload_endpoint = f"{server_url.rstrip('/')}/api/upload"
    headers = {
        "X-Auth-Token": token,
        "User-Agent": "CybersecurityLab-TestClient/1.0",
    }

    print(f"[*] Target Endpoint: {upload_endpoint}")
    print(f"[*] Attaching File: {image_path} ({os.path.getsize(image_path)} bytes)")
    print(f"[*] Using Authentication Token: {token[:4]}****")

    try:
        with open(image_path, "rb") as f:
            files = {"file": (os.path.basename(image_path), f, "image/png")}
            response = requests.post(upload_endpoint, headers=headers, files=files, timeout=10)

        print(f"[*] HTTP Status Code: {response.status_code}")
        try:
            data = response.json()
            print(f"[*] Server Response:\n    {data}")
        except Exception:
            print(f"[*] Raw Response: {response.text}")

        if response.status_code == 200:
            print("\n[+] Success: Image accepted and verified by server!")
            return True
        else:
            print(f"\n[-] Upload rejected: {response.status_code}")
            return False

    except requests.exceptions.ConnectionError:
        print(f"[-] Connection Error: Could not reach {server_url}. Is the server running?")
        return False
    except requests.exceptions.Timeout:
        print(f"[-] Timeout: Server took too long to respond.")
        return False
    except Exception as e:
        print(f"[-] Unexpected Error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Upload test image to lab dashboard server.")
    parser.add_argument("--url", default="http://127.0.0.1:5000", help="Server base URL (default: http://127.0.0.1:5000)")
    parser.add_argument("--token", default=os.getenv("AUTH_TOKEN", "lab-auth-token-2026"), help="Authentication token")
    parser.add_argument("--image", default=None, help="Path to existing image (optional; generates test image if omitted)")
    args = parser.parse_args()

    image_path = args.image
    if not image_path:
        image_path = "test_pattern.png"
        create_synthetic_test_image(image_path)

    upload_image(args.url, image_path, args.token)


if __name__ == "__main__":
    main()

"""Integration tests for the refactored Image Vault API."""

import sys
from pathlib import Path
from types import SimpleNamespace
from fastapi.testclient import TestClient

# Adjust path to find src
sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.api.server import app

client = TestClient(app)


def test_status_endpoint():
    """Verify the health endpoint returns service status."""
    response = client.get("/status")
    assert response.status_code == 200
    assert response.json()["online"] is True
    assert "instance" in response.json()


def test_empty_upload_fails():
    """Verify error handling when the upload field is omitted."""
    response = client.post("/upload")
    assert response.status_code == 422


def test_unsupported_media_type():
    """Reject unsupported content types."""
    response = client.post(
        "/upload",
        files={"file": ("test.txt", b"some text", "text/plain")}
    )
    assert response.status_code == 415


def test_successful_flow(monkeypatch):
    """Verify the upload path with mocked storage backend."""

    class MockRepository:
        def __init__(self, settings):
            pass

        def save_image(self, data, ext, content_type):
            return "uploads/mock-id.png"

        def get_temporary_url(self, key):
            return f"https://storage.example.com/{key}?token=abc"

    monkeypatch.setattr(
        "src.api.server.load_settings",
        lambda: SimpleNamespace(
            aws_access_key="key",
            aws_secret_key="secret",
            aws_region="us-east-1",
            bucket_name="bucket"
        )
    )
    monkeypatch.setattr("src.api.server.ImageRepository", MockRepository)

    response = client.post(
        "/upload",
        files={"file": ("image.png", b"fake-data", "image/png")}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "url" in data["data"]
    assert "mock-id.png" in data["data"]["storage_key"]


def test_oversized_file():
    """Reject uploads that exceed the size limit."""
    huge_data = b"x" * (2 * 1024 * 1024 + 100)
    response = client.post(
        "/upload",
        files={"file": ("large.jpg", huge_data, "image/jpeg")}
    )
    assert response.status_code == 413

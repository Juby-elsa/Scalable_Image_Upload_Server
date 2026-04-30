# Image Vault Service

A compact image upload and delivery API built with FastAPI. The service resizes images automatically, supports local file persistence when AWS credentials are absent, and issues temporary access URLs for stored media.

## Project Layout

- `src/api`: REST endpoints and static content serving.
- `src/services`: Storage backends and image processing logic.
- `src/core`: Runtime configuration and settings.

## What It Does

- Accepts image uploads via `POST /upload`
- Validates allowed MIME types (`image/jpeg`, `image/png`)
- Rejects files larger than 2MB
- Optimizes oversized images by resizing them to a maximum width of 1024px
- Persists media to AWS S3 when configured, otherwise saves locally
- Exposes a temporary access link for each uploaded item

## Setup

1. Create and activate a Python virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install runtime requirements:
   ```powershell
   pip install -r requirements.txt
   ```

3. Provide environment variables:
   ```powershell
   $env:AWS_ACCESS_KEY_ID = "your_key"
   $env:AWS_SECRET_ACCESS_KEY = "your_secret"
   $env:AWS_REGION = "your_region"
   $env:S3_BUCKET_NAME = "your_bucket"
   $env:BACKEND_PORT = "3001"
   ```

## Launch

Run the application with Uvicorn:
```powershell
uvicorn src.api.server:app --port 3001
```

For a second instance:
```powershell
$env:BACKEND_PORT = "3002"
uvicorn src.api.server:app --port 3002
```

## Endpoints

- `GET /status` - service health check
- `GET /ping` - lightweight availability probe
- `POST /upload` - upload an image

## Local Fallback

If AWS credentials are not set, uploads are stored in `src/api/static/uploads` and served via `/uploads/<filename>`.

## Testing

Run the suite with:
```powershell
pytest
```

## Notes

The API is easy to extend with new backends and upload rules, and it keeps configuration centralized in `src/core/config.py`.

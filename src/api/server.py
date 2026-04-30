"""FastAPI entrypoint for the Image Vault service."""

import os
import logging

from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from src.core.config import load_settings
from src.services.storage import ImageRepository

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger("ImageVault")

app = FastAPI(title="Image Vault API", version="2.1.0")

VALID_IMAGE_TYPES = {"image/jpeg", "image/png"}
MAX_UPLOAD_SIZE = 2 * 1024 * 1024
SERVER_ID = os.getenv("BACKEND_NAME") or f"node-{os.getenv('BACKEND_PORT', 'X')}"


@app.get("/")
async def home():
    """Serve the homepage."""
    return FileResponse("src/api/static/index.html")


@app.get("/status", summary="Service health check")
async def status_check():
    return {
        "online": True,
        "instance": SERVER_ID,
        "service": "ImageVault"
    }


@app.get("/ping", summary="Lightweight availability probe")
async def ping():
    return {"alive": True, "node": SERVER_ID}


def _validate_image(file: UploadFile):
    """Verify the uploaded image payload."""
    if not file:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file uploaded")
    if file.content_type not in VALID_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported media type: {file.content_type}"
        )


async def _read_upload(file: UploadFile) -> bytes:
    payload = await file.read()
    if len(payload) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds the 2MB limit"
        )
    return payload


@app.post("/upload", summary="Upload an image for processing")
async def upload_image(file: UploadFile = File(...)):
    logger.info("Upload request received by %s", SERVER_ID)

    _validate_image(file)
    payload = await _read_upload(file)

    try:
        settings = load_settings()
        repository = ImageRepository(settings)

        extension = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "png"
        asset_key = repository.save_image(payload, extension, file.content_type)
        access_url = repository.get_temporary_url(asset_key)

        return {
            "success": True,
            "data": {
                "url": access_url,
                "storage_key": asset_key,
                "hosted_by": SERVER_ID,
            },
            "message": "Image uploaded successfully"
        }

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Upload pipeline failed")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "error": "Upload failed", "details": str(exc)}
        )


app.mount("/uploads", StaticFiles(directory="src/api/static/uploads"), name="uploads")

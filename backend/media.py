import os
import uuid
import psycopg2
from fastapi import APIRouter, HTTPException, Response
from database import get_connection

router = APIRouter()

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")

PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
VIDEO_TYPES = {"video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov"}
FILE_TYPES = {extension: kind for kind, extension in {**PHOTO_TYPES, **VIDEO_TYPES}.items()}

MAX_PHOTOS = 10
MAX_PHOTO_SIZE = 5 * 1024 * 1024
MAX_VIDEO_MB = int(os.getenv("MAX_VIDEO_MB", "50"))
MAX_VIDEO_SIZE = MAX_VIDEO_MB * 1024 * 1024


def check_photo(photo):
    if photo.content_type not in PHOTO_TYPES:
        raise HTTPException(status_code=422, detail=f"{photo.filename} is not a JPG, PNG or WEBP photo")
    data = photo.file.read()
    if len(data) > MAX_PHOTO_SIZE:
        raise HTTPException(status_code=422, detail=f"{photo.filename} is bigger than 5 MB")
    return data


def check_video(video):
    if video.content_type not in VIDEO_TYPES:
        raise HTTPException(status_code=422, detail="Video must be MP4, WEBM or MOV")
    data = video.file.read()
    if len(data) > MAX_VIDEO_SIZE:
        raise HTTPException(status_code=422, detail=f"Video must be {MAX_VIDEO_MB} MB or smaller")
    return data


def save_file(cur, data, extension):
    file_name = uuid.uuid4().hex + extension
    cur.execute(
        "INSERT INTO media_files (file_name, content_type, data) VALUES (%s, %s, %s)",
        (file_name, FILE_TYPES[extension], psycopg2.Binary(data)),
    )
    return file_name


def delete_files(cur, file_names):
    if file_names:
        cur.execute("DELETE FROM media_files WHERE file_name = ANY(%s)", (list(file_names),))


def read_file(file_name):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT content_type, data FROM media_files WHERE file_name = %s", (file_name,))
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()

    if row is not None:
        return bytes(row["data"]), row["content_type"]

    path = os.path.join(UPLOAD_FOLDER, os.path.basename(file_name))
    kind = FILE_TYPES.get(os.path.splitext(file_name)[1].lower())
    if kind is not None and os.path.exists(path):
        with open(path, "rb") as f:
            return f.read(), kind
    return None


@router.get("/uploads/{file_name}")
def get_file(file_name: str):
    found = read_file(file_name)
    if found is None:
        raise HTTPException(status_code=404, detail="File not found")
    data, kind = found
    return Response(content=data, media_type=kind, headers={"Cache-Control": "public, max-age=31536000, immutable"})

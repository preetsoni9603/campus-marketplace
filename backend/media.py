import os
import uuid
from fastapi import HTTPException

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")

PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
VIDEO_TYPES = {"video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov"}

MAX_PHOTOS = 10
MAX_PHOTO_SIZE = 5 * 1024 * 1024
MAX_VIDEO_SIZE = 50 * 1024 * 1024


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
        raise HTTPException(status_code=422, detail="Video must be 50 MB or smaller")
    return data


def save_file(data, extension):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    file_name = uuid.uuid4().hex + extension
    with open(os.path.join(UPLOAD_FOLDER, file_name), "wb") as f:
        f.write(data)
    return file_name


def delete_files(file_names):
    for file_name in file_names:
        path = os.path.join(UPLOAD_FOLDER, file_name)
        if os.path.exists(path):
            os.remove(path)

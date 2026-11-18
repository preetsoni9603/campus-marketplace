import os
from dotenv import load_dotenv
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from auth import get_current_user
from media import UPLOAD_FOLDER
import products
import chat
import reports

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:5173")],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_FOLDER), name="uploads")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/me")
def read_me(user=Depends(get_current_user)):
    return user


app.include_router(products.router)
app.include_router(chat.router)
app.include_router(reports.router)

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import CORS_ORIGINS
from routers import admin, cron, student, telegram, worker

app = FastAPI(title="Juara Kelas API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api = APIRouter(prefix="/api")
api.include_router(student.router)
api.include_router(admin.public)
api.include_router(admin.admin)
api.include_router(cron.router)
api.include_router(telegram.router)
api.include_router(worker.router)

@api.get("/health")
def health():
    return {"status": "ok"}


app.include_router(api)
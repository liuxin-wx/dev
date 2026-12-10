import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import STATIC_BACKGROUNDS, router
from app.core.config import settings
from app.core.cookies import clear_login_cookie
from app.data.couriers import BACKGROUND_FILES

app = FastAPI(title="快递面单")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api/v1")


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    response = JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    if exc.status_code == 401:
        clear_login_cookie(response, request)
    return response


@app.on_event("startup")
def upgrade_stored_passwords() -> None:
    if os.environ.get("WAYBILL_SKIP_PASSWORD_UPGRADE") == "1":
        return
    from app.core.database import SessionLocal
    from app.services.passwords import upgrade_plaintext_passwords

    db = SessionLocal()
    try:
        upgrade_plaintext_passwords(db)
    finally:
        db.close()


@app.get("/static/backgrounds/{name}")
def read_sample_background(name: str) -> FileResponse:
    safe = os.path.basename(name)
    folder = os.path.realpath(STATIC_BACKGROUNDS)
    path = os.path.realpath(os.path.join(folder, safe))
    try:
        inside = os.path.commonpath([folder, path]) == folder
    except ValueError:
        inside = False
    if safe != name or safe not in BACKGROUND_FILES or not inside or not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="图片不存在")
    return FileResponse(path)

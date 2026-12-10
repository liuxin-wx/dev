import os
import uuid
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.data.couriers import BACKGROUND_FILES
from app.core.config import settings
from app.core.cookies import clear_login_cookie, set_login_cookie
from app.core.deps import get_current_user, get_db
from app.core.security import create_access_token, verify_password
from app.models.tables import Courier, Region, User, WaybillSample
from app.schemas.waybill import (
    BackgroundOut,
    CourierOut,
    LoginRequest,
    OkResult,
    ProvinceOut,
    SessionOut,
    CityOut,
    RandomAllIn,
    RandomBatchIn,
    RandomNumberIn,
    RandomNumberOut,
    WaybillOut,
)
from app.services.backgrounds import (
    MAX_BACKGROUND_BYTES,
    choose_extension,
    list_uploaded,
    looks_like_image,
    upload_dir,
)
from app.services.login_guard import guard, login_key
from app.services.login_log import pick_client_ip, record_login
from app.services.logo import sanitize_logo
from app.services.waybill import build_random_all, make_waybill, parse_prefixes

router = APIRouter()

STATIC_BACKGROUNDS = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "static", "backgrounds")
)


def _sample_out(row: WaybillSample) -> WaybillOut:
    return WaybillOut(
        courier_id=row.courier_id,
        brand=row.brand,
        brand_en=row.brand_en,
        corner=row.corner,
        hotline=row.hotline,
        website=row.website,
        print_date=row.print_date,
        print_time=row.print_time,
        page_no=row.page_no,
        piece_mark=row.piece_mark,
        waybill_no=row.waybill_no,
        recv_name=row.recv_name,
        recv_phone=row.recv_phone,
        recv_province=row.recv_province,
        recv_city=row.recv_city,
        recv_district=row.recv_district,
        recv_community=row.recv_community,
        recv_door=row.recv_door,
        send_name=row.send_name,
        send_phone=row.send_phone,
        send_addr=row.send_addr,
        qty=row.qty,
        seq=row.seq,
        product=row.product,
        inspected=row.inspected,
    )


def _courier_out(row: Courier) -> CourierOut:
    return CourierOut(
        id=row.id,
        brand=row.brand,
        brand_en=row.brand_en,
        hotline=row.hotline,
        website=row.website,
        package_type=row.package_type,
        prefixes=parse_prefixes(row.prefixes),
        digits=row.digits,
        letters=row.letters,
        logo_svg=sanitize_logo(row.logo_svg),
    )


def _require_courier(db: Session, courier_id: str) -> Courier:
    row = db.query(Courier).filter(Courier.id == courier_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="快递公司不存在")
    return row


def _client_ip(request: Request) -> str:
    peer = request.client.host if request.client is not None else ""
    return pick_client_ip(
        request.headers.get("cf-connecting-ip") or "",
        request.headers.get("x-real-ip") or "",
        peer,
    )


@router.post("/auth/login", response_model=OkResult)
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)) -> OkResult:
    account = body.account.strip()
    password = body.password.strip()
    if not account:
        raise HTTPException(status_code=400, detail="请填写账号")
    if not password:
        raise HTTPException(status_code=400, detail="请填写密码")
    ip = _client_ip(request)
    key = login_key(account, ip)
    if guard.blocked(key):
        raise HTTPException(status_code=429, detail="尝试次数过多，请稍后再试")
    user = db.query(User).filter(User.account == account).first()
    if user is None or not verify_password(password, user.password_hash):
        guard.fail(key)
        raise HTTPException(status_code=401, detail="账号或密码错误")
    guard.reset(key)
    record_login(db, user.account, ip, request.headers.get("cf-ipcountry") or "")
    set_login_cookie(
        response,
        request,
        create_access_token(user.account, user.password_hash),
        settings.jwt_expire_minutes * 60,
    )
    return OkResult()


@router.get("/auth/session", response_model=SessionOut)
def session(user: User = Depends(get_current_user)) -> SessionOut:
    return SessionOut(account=user.account)


@router.post("/auth/logout", response_model=OkResult)
def logout(request: Request, response: Response) -> OkResult:
    clear_login_cookie(response, request)
    return OkResult()


@router.get("/couriers", response_model=List[CourierOut])
def list_couriers(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list:
    rows = db.query(Courier).order_by(Courier.sort_order.asc()).all()
    return [_courier_out(row) for row in rows]


@router.get("/regions", response_model=List[ProvinceOut])
def list_regions(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list:
    rows = db.query(Region).order_by(Region.sort_order.asc(), Region.id.asc()).all()
    provinces = []
    province_map = {}
    city_map = {}
    for row in rows:
        province = province_map.get(row.province)
        if province is None:
            province = ProvinceOut(province=row.province, cities=[])
            province_map[row.province] = province
            provinces.append(province)
        key = "%s\t%s" % (row.province, row.city)
        city = city_map.get(key)
        if city is None:
            city = CityOut(city=row.city, districts=[])
            city_map[key] = city
            province.cities.append(city)
        city.districts.append(row.district)
    return provinces


@router.get("/waybills/sample", response_model=WaybillOut)
def waybill_sample(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> WaybillOut:
    row = db.query(WaybillSample).order_by(WaybillSample.id.asc()).first()
    if row is None:
        raise HTTPException(status_code=404, detail="样例面单不存在")
    return _sample_out(row)


@router.post("/waybills/random-number", response_model=RandomNumberOut)
def random_number(
    body: RandomNumberIn,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> RandomNumberOut:
    row = _require_courier(db, body.courier_id)
    number = make_waybill(parse_prefixes(row.prefixes), row.digits, row.letters)
    return RandomNumberOut(waybill_no=number)


def _random_one(row: Courier, body: RandomAllIn) -> WaybillOut:
    payload = build_random_all(
        {
            "id": row.id,
            "brand": row.brand,
            "brand_en": row.brand_en,
            "package_type": row.package_type,
            "hotline": row.hotline,
            "website": row.website,
            "prefixes": parse_prefixes(row.prefixes),
            "digits": row.digits,
            "letters": row.letters,
        },
        {
            "print_date": body.print_date,
            "recv_province": body.recv_province,
            "recv_city": body.recv_city,
            "recv_district": body.recv_district,
            "recv_community": body.recv_community,
            "inspected": body.inspected,
        },
    )
    return WaybillOut(**payload)


@router.post("/waybills/random-all", response_model=WaybillOut)
def random_all(
    body: RandomAllIn,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> WaybillOut:
    row = _require_courier(db, body.courier_id)
    return _random_one(row, body)


@router.post("/waybills/random-batch", response_model=List[WaybillOut])
def random_batch(
    body: RandomBatchIn,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list:
    row = _require_courier(db, body.courier_id)
    items = []
    for _ in range(body.count):
        items.append(_random_one(row, body))
    return items


def _background_out(name: str) -> BackgroundOut:
    if name.startswith("uploads/"):
        return BackgroundOut(
            name=name,
            url="/api/v1/backgrounds/file/%s" % os.path.basename(name),
        )
    return BackgroundOut(name=name, url="/static/backgrounds/%s" % os.path.basename(name))


@router.get("/backgrounds", response_model=List[BackgroundOut])
def list_backgrounds(_: User = Depends(get_current_user)) -> list:
    items = []
    for name in BACKGROUND_FILES:
        path = os.path.join(STATIC_BACKGROUNDS, name)
        if not os.path.isfile(path):
            continue
        items.append(_background_out(name))
    for name in list_uploaded(STATIC_BACKGROUNDS):
        items.append(_background_out(name))
    return items


@router.post("/backgrounds", response_model=BackgroundOut)
async def upload_background(
    file: UploadFile = File(...),
    _: User = Depends(get_current_user),
) -> BackgroundOut:
    ext = choose_extension(file.content_type or "", file.filename or "")
    if ext is None:
        raise HTTPException(status_code=400, detail="只支持 jpg、png、webp、gif")
    folder = upload_dir(STATIC_BACKGROUNDS)
    os.makedirs(folder, exist_ok=True)
    stored_name = uuid.uuid4().hex + ext
    path = os.path.join(folder, stored_name)
    size = 0
    header = b""
    stored = False
    try:
        with open(path, "wb") as handle:
            while True:
                chunk = await file.read(64 * 1024)
                if not chunk:
                    break
                if not header:
                    header = chunk[:16]
                size += len(chunk)
                if size > MAX_BACKGROUND_BYTES:
                    raise HTTPException(status_code=400, detail="图片不能超过 12MB")
                handle.write(chunk)
        if size == 0 or not looks_like_image(ext, header):
            raise HTTPException(status_code=400, detail="请上传图片文件")
        stored = True
    finally:
        if not stored and os.path.isfile(path):
            os.remove(path)
    return _background_out("uploads/%s" % stored_name)


@router.get("/backgrounds/file/{name}")
def read_background(name: str, _: User = Depends(get_current_user)) -> FileResponse:
    safe = os.path.basename(name)
    folder = os.path.realpath(upload_dir(STATIC_BACKGROUNDS))
    path = os.path.realpath(os.path.join(folder, safe))
    try:
        inside = os.path.commonpath([folder, path]) == folder
    except ValueError:
        inside = False
    if safe != name or not inside or not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="图片不存在")
    return FileResponse(path)


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}

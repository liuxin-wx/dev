import os
import re
from datetime import datetime

import jwt
import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.security import (
    create_access_token,
    hash_password,
    password_stamp,
    read_token,
    verify_password,
)
from app.data.couriers import COURIERS
from app.schemas.waybill import LoginRequest, RandomAllIn
from app.services.backgrounds import choose_extension, looks_like_image
from app.services.login_guard import LoginGuard
from app.services.login_log import (
    bili_place,
    country_name,
    ip9_place,
    is_private_ip,
    join_place,
    pconline_place,
    pick_client_ip,
)
from app.services.logo import sanitize_logo
from app.services.waybill import build_random_all, make_waybill


SF = {
    "id": "sf",
    "brand": "顺丰快递",
    "brand_en": "SF EXPRESS",
    "package_type": "填单电码",
    "hotline": "95338",
    "website": "www.sf-express.com",
    "prefixes": ["SF5156"],
    "digits": 9,
    "letters": 0,
}


def test_sf_waybill_shape():
    number = make_waybill(["SF5156"], 9, 0)
    assert re.fullmatch(r"SF5156\d{9}", number)


def test_sf_waybill_tail_comes_from_timestamp_and_does_not_repeat():
    import time

    first = make_waybill(["SF5156"], 9, 0)
    second = make_waybill(["SF5156"], 9, 0)
    assert first != second
    now = int(time.time() * 1000) % 1000000000
    tail = int(first[6:])
    gap = abs(tail - now)
    assert gap < 1000 or gap > 1000000000 - 1000


def test_yd_waybill_uses_one_prefix():
    number = make_waybill(["43415", "31250"], 10, 0)
    assert number.startswith("43415") or number.startswith("31250")
    assert re.fullmatch(r"(43415|31250)\d{10}", number)


def test_jd_waybill_has_letters():
    number = make_waybill(["JD"], 11, 2)
    assert re.fullmatch(r"JD[A-Z]{2}\d{11}", number)


def test_random_all_keeps_receiver_region_and_date():
    keep = {
        "print_date": "2026-09-07",
        "recv_province": "河南省",
        "recv_city": "南阳市",
        "recv_district": "方城县",
        "recv_community": "梧桐公馆",
        "inspected": "已验视",
    }
    payload = build_random_all(SF, keep)
    assert payload["print_date"] == "2026-09-07"
    assert payload["recv_province"] == "河南省"
    assert payload["recv_city"] == "南阳市"
    assert payload["recv_district"] == "方城县"
    assert payload["recv_community"] == "梧桐公馆"
    assert payload["inspected"] == "已验视"
    assert payload["page_no"] == payload["piece_mark"]
    assert payload["seq"] == payload["piece_mark"].split("/")[0]
    assert re.fullmatch(r"SF5156\d{9}", payload["waybill_no"])
    assert payload["send_addr"]
    assert payload["recv_door"]


def test_background_upload_accepts_real_image_types():
    assert choose_extension("image/jpeg", "a.png") == ".jpg"
    assert choose_extension("application/octet-stream", "photo.JPEG") == ".jpg"
    assert choose_extension("text/plain", "notes.txt") is None
    assert looks_like_image(".png", b"\x89PNG\r\n\x1a\n")
    assert not looks_like_image(".jpg", b"\x89PNG\r\n\x1a\n")


def test_login_record_keeps_the_visitor_ip():
    assert pick_client_ip("203.0.113.8", "172.18.0.4", "127.0.0.1") == "203.0.113.8"
    assert pick_client_ip("", "203.0.113.9, 10.0.0.1", "") == "203.0.113.9"
    assert is_private_ip("172.18.0.4")
    assert is_private_ip("127.0.0.1")
    assert not is_private_ip("8.8.8.8")
    assert country_name("CN") == "中国"
    assert join_place("中国", "浙江省", "杭州市") == "中国 浙江省 杭州市"
    assert join_place("杭州市", "杭州市", "") == "杭州市"
    assert ip9_place({"ret": 200, "data": {"country": "中国", "prov": "河南", "city": "南阳"}}) == "中国 河南 南阳"
    assert bili_place({"code": 0, "data": {"country": "中国", "province": "河南", "city": "南阳"}}) == "中国 河南 南阳"
    assert pconline_place({"ip": "1.2.3.4", "pro": "江苏省", "city": "无锡市"}, "2409:8a44::1") == ""
    assert pconline_place({"ip": "1.2.3.4", "pro": "江苏省", "city": "南京市"}, "1.2.3.4") == "江苏省 南京市"


def test_password_roundtrip():
    hashed = hash_password("123456")
    assert verify_password("123456", hashed)
    assert not verify_password("1234567", hashed)


def test_plaintext_password_is_rejected():
    assert not verify_password("plain-test-secret", "plain-test-secret")
    hashed = hash_password("plain-test-secret")
    assert verify_password("plain-test-secret", hashed)
    assert not verify_password("other-value", hashed)


def test_settings_reject_unset_secrets():
    with pytest.raises(ValueError):
        Settings(jwt_secret="change-me", mysql_password="configured-password")
    with pytest.raises(ValueError):
        Settings(jwt_secret="", mysql_password="configured-password")
    with pytest.raises(ValueError):
        Settings(jwt_secret="configured-secret", mysql_password="waybill")
    with pytest.raises(ValueError):
        Settings(jwt_secret="configured-secret", mysql_password="")
    ready = Settings(jwt_secret="configured-secret", mysql_password="configured-password")
    assert ready.jwt_secret == "configured-secret"


def test_login_and_random_fields_have_max_length():
    LoginRequest(account="admin", password="x" * 8)
    RandomAllIn(
        courier_id="sf",
        print_date="2026-09-07",
        recv_province="河南省",
        recv_city="南阳市",
        recv_district="方城县",
        recv_community="梧桐公馆",
        inspected="已验视",
    )
    with pytest.raises(ValidationError):
        LoginRequest(account="a" * 65, password="x")
    with pytest.raises(ValidationError):
        LoginRequest(account="admin", password="p" * 65)
    with pytest.raises(ValidationError):
        RandomAllIn(courier_id="sf", recv_province="省" * 33)
    with pytest.raises(ValidationError):
        RandomAllIn(courier_id="sf", recv_community="区" * 129)


def test_login_guard_blocks_after_repeated_failures():
    gate = LoginGuard(limit=2, window=100)
    assert not gate.blocked("admin\n1.1.1.1", now=10)
    gate.fail("admin\n1.1.1.1", now=10)
    gate.fail("admin\n1.1.1.1", now=11)
    assert gate.blocked("admin\n1.1.1.1", now=12)
    gate.reset("admin\n1.1.1.1")
    assert not gate.blocked("admin\n1.1.1.1", now=12)
    gate.fail("admin\n1.1.1.1", now=10)
    assert not gate.blocked("admin\n1.1.1.1", now=111)


def test_logo_sanitizer_keeps_courier_marks_and_drops_scripts():
    for row in COURIERS:
        cleaned = sanitize_logo(row["logo_svg"])
        assert cleaned.startswith("<svg")
        assert cleaned.endswith("</svg>")
        assert "script" not in cleaned.lower()
    assert sanitize_logo('<svg viewBox="0 0 64 64"><script>alert(1)</script></svg>') == ""
    assert sanitize_logo('<svg viewBox="0 0 64 64" onload="alert(1)"></svg>') == ""


def test_token_is_bound_to_the_stored_password():
    hashed = hash_password("123456")
    token = create_access_token("admin", hashed)
    parsed = read_token(token)
    assert parsed is not None
    account, stamp = parsed
    assert account == "admin"
    assert stamp == password_stamp(hashed)
    assert stamp != password_stamp(hash_password("654321"))
    assert read_token(create_access_token("admin", "plain-secret"))[1] != stamp


def test_token_without_cookie_version_is_rejected():
    token = jwt.encode(
        {"sub": "admin", "ph": "abc", "exp": 9999999999},
        settings.jwt_secret,
        algorithm="HS256",
    )
    assert read_token(token) is None


def test_login_response_sets_httponly_cookie_without_token():
    os.environ["WAYBILL_SKIP_PASSWORD_UPGRADE"] = "1"
    from fastapi.testclient import TestClient

    from app.core.deps import get_db
    from app.main import app
    from app.models.tables import User
    from app.services.login_guard import guard, login_key

    hashed = hash_password("test-password")
    user = User(account="admin", password_hash=hashed, created_at=datetime.utcnow())

    class Query:
        def filter(self, *args, **kwargs):
            return self

        def first(self):
            return user

    class Database:
        def query(self, model):
            return Query()

        def add(self, row):
            return None

        def commit(self):
            return None

    def override_db():
        yield Database()

    guard.reset(login_key("admin", "testclient"))
    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/auth/login",
                json={"account": "admin", "password": "test-password"},
            )
        assert response.status_code == 200
        assert "access_token" not in response.json()
        issued = " ".join(response.headers.get_list("set-cookie")).lower()
        assert "waybill_token=" in issued
        assert "httponly" in issued
    finally:
        app.dependency_overrides.pop(get_db, None)


def _client():
    os.environ["WAYBILL_SKIP_PASSWORD_UPGRADE"] = "1"
    from fastapi.testclient import TestClient

    from app.core.deps import get_db
    from app.main import app

    def override_db():
        yield object()

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_upload_without_login_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr("app.api.routes.STATIC_BACKGROUNDS", str(tmp_path))
    for client in _client():
        response = client.post(
            "/api/v1/backgrounds",
            files={"file": ("a.jpg", b"not-an-image", "image/jpeg")},
        )
    assert response.status_code == 401
    assert response.json()["detail"] == "未登录"
    uploads = tmp_path / "uploads"
    assert not uploads.exists() or list(uploads.iterdir()) == []


def test_rejected_upload_does_not_leave_a_file(tmp_path, monkeypatch):
    from app.core.deps import get_current_user
    from app.main import app
    from app.models.tables import User

    monkeypatch.setattr("app.api.routes.STATIC_BACKGROUNDS", str(tmp_path))
    monkeypatch.setattr("app.api.routes.MAX_BACKGROUND_BYTES", 8)
    user = User(account="admin", password_hash="stored", created_at=datetime.utcnow())
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        for client in _client():
            response = client.post(
                "/api/v1/backgrounds",
                files={"file": ("a.jpg", b"\xff\xd8\xff" + b"x" * 20, "image/jpeg")},
            )
    finally:
        app.dependency_overrides.pop(get_current_user, None)
    assert response.status_code == 400
    uploads = tmp_path / "uploads"
    assert uploads.exists()
    assert list(uploads.iterdir()) == []

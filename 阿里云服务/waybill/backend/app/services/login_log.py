import ipaddress
import json
import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from sqlalchemy.orm import Session

from app.models.tables import LoginLog

logger = logging.getLogger(__name__)
CN_TIME = timezone(timedelta(hours=8))
COUNTRY_NAMES = {
    "CN": "中国",
    "HK": "中国香港",
    "MO": "中国澳门",
    "TW": "中国台湾",
    "US": "美国",
    "JP": "日本",
    "KR": "韩国",
    "SG": "新加坡",
    "GB": "英国",
    "DE": "德国",
}


def now_cn() -> datetime:
    return datetime.now(CN_TIME).replace(tzinfo=None)


def pick_client_ip(cf_ip: str, real_ip: str, peer: str) -> str:
    for raw in (cf_ip, real_ip, peer):
        ip = (raw or "").split(",")[0].strip()
        if ip:
            return ip[:64]
    return ""


def is_private_ip(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return bool(addr.is_private or addr.is_loopback or addr.is_reserved or addr.is_link_local)


def country_name(code: str) -> str:
    text = (code or "").strip().upper()
    if not text or text == "XX":
        return ""
    return COUNTRY_NAMES.get(text, text)


def join_place(country: str, region: str, city: str) -> str:
    parts = []
    for item in (country, region, city):
        text = (item or "").strip()
        if text and text not in parts:
            parts.append(text)
    return " ".join(parts)[:128]


def lookup_place(ip: str) -> str:
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        return ""
    for reader in (_lookup_ip9, _lookup_bili, _lookup_ip_api, _lookup_pconline):
        place = reader(ip)
        if place:
            return place
    return ""


def ip9_place(data: Optional[dict]) -> str:
    if not data or data.get("ret") != 200:
        return ""
    info = data.get("data")
    if not isinstance(info, dict):
        return ""
    return join_place(
        str(info.get("country") or ""),
        str(info.get("prov") or ""),
        str(info.get("city") or ""),
    )


def bili_place(data: Optional[dict]) -> str:
    if not data or data.get("code") != 0:
        return ""
    info = data.get("data")
    if not isinstance(info, dict):
        return ""
    return join_place(
        str(info.get("country") or ""),
        str(info.get("province") or ""),
        str(info.get("city") or ""),
    )


def pconline_place(data: Optional[dict], ip: str) -> str:
    if not data:
        return ""
    reported = str(data.get("ip") or "").strip()
    if reported and reported != ip:
        return ""
    return join_place("", str(data.get("pro") or ""), str(data.get("city") or ""))


def record_login(db: Session, account: str, ip: str, country_code: str) -> None:
    if is_private_ip(ip):
        location = "内网"
    else:
        location = country_name(country_code)
    row = LoginLog(account=account, ip=ip, location=location, created_at=now_cn())
    db.add(row)
    db.commit()
    if ip and not is_private_ip(ip):
        worker = threading.Thread(target=fill_location, args=(row.id, ip), daemon=True)
        worker.start()


def fill_location(log_id: int, ip: str) -> None:
    try:
        place = lookup_place(ip)
        if not place:
            return
        from app.core.database import SessionLocal

        db = SessionLocal()
        try:
            row = db.query(LoginLog).filter(LoginLog.id == log_id).first()
            if row is None:
                return
            row.location = place
            db.commit()
        finally:
            db.close()
    except Exception:
        logger.exception("登录地点更新失败")


def _read_json(url: str, encoding: str) -> Optional[dict]:
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urlopen(request, timeout=2) as response:
            raw = response.read()
    except (URLError, TimeoutError, ValueError, OSError):
        return None
    try:
        text = raw.decode(encoding)
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="ignore")
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def _lookup_ip9(ip: str) -> str:
    data = _read_json("https://ip9.com.cn/get?ip=%s" % quote(ip), "utf-8")
    return ip9_place(data)


def _lookup_bili(ip: str) -> str:
    data = _read_json(
        "https://api.live.bilibili.com/client/v1/Ip/getInfoNew?ip=%s" % quote(ip),
        "utf-8",
    )
    return bili_place(data)


def _lookup_ip_api(ip: str) -> str:
    data = _read_json(
        "http://ip-api.com/json/%s?lang=zh-CN&fields=status,country,regionName,city" % quote(ip),
        "utf-8",
    )
    if data is None or data.get("status") != "success":
        return ""
    return join_place(
        str(data.get("country") or ""),
        str(data.get("regionName") or ""),
        str(data.get("city") or ""),
    )


def _lookup_pconline(ip: str) -> str:
    data = _read_json(
        "https://whois.pconline.com.cn/ipJson.jsp?json=true&ip=%s" % quote(ip),
        "gbk",
    )
    return pconline_place(data, ip)

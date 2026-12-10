from typing import List

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    account: str = Field(default="", max_length=64)
    password: str = Field(default="", max_length=64)


class OkResult(BaseModel):
    ok: bool = True


class SessionOut(BaseModel):
    account: str


class CourierOut(BaseModel):
    id: str
    brand: str
    brand_en: str
    hotline: str
    website: str
    package_type: str
    prefixes: List[str]
    digits: int
    letters: int
    logo_svg: str


class CityOut(BaseModel):
    city: str
    districts: List[str]


class ProvinceOut(BaseModel):
    province: str
    cities: List[CityOut]


class WaybillOut(BaseModel):
    courier_id: str
    brand: str
    brand_en: str
    corner: str
    hotline: str
    website: str
    print_date: str
    print_time: str
    page_no: str
    piece_mark: str
    waybill_no: str
    recv_name: str
    recv_phone: str
    recv_province: str
    recv_city: str
    recv_district: str
    recv_community: str
    recv_door: str
    send_name: str
    send_phone: str
    send_addr: str
    qty: str
    seq: str
    product: str
    inspected: str


class RandomNumberIn(BaseModel):
    courier_id: str = Field(min_length=1, max_length=16)


class RandomAllIn(BaseModel):
    courier_id: str = Field(min_length=1, max_length=16)
    print_date: str = Field(default="", max_length=32)
    recv_province: str = Field(default="", max_length=32)
    recv_city: str = Field(default="", max_length=64)
    recv_district: str = Field(default="", max_length=64)
    recv_community: str = Field(default="", max_length=128)
    inspected: str = Field(default="", max_length=32)


class RandomBatchIn(RandomAllIn):
    count: int = Field(default=8, ge=1, le=12)


class RandomNumberOut(BaseModel):
    waybill_no: str


class BackgroundOut(BaseModel):
    name: str
    url: str

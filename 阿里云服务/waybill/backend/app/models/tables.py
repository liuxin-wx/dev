from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class LoginLog(Base):
    __tablename__ = "login_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    ip: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    location: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class Courier(Base):
    __tablename__ = "couriers"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    brand: Mapped[str] = mapped_column(String(64), nullable=False)
    brand_en: Mapped[str] = mapped_column(String(64), nullable=False)
    hotline: Mapped[str] = mapped_column(String(32), nullable=False)
    website: Mapped[str] = mapped_column(String(128), nullable=False)
    package_type: Mapped[str] = mapped_column(String(32), nullable=False)
    prefixes: Mapped[str] = mapped_column(Text, nullable=False)
    digits: Mapped[int] = mapped_column(Integer, nullable=False)
    letters: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    logo_svg: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)


class Region(Base):
    __tablename__ = "regions"
    __table_args__ = (
        UniqueConstraint("province", "city", "district", name="uq_regions_place"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    province: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(64), nullable=False)
    district: Mapped[str] = mapped_column(String(64), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)


class WaybillSample(Base):
    __tablename__ = "waybill_samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    courier_id: Mapped[str] = mapped_column(String(16), nullable=False)
    brand: Mapped[str] = mapped_column(String(64), nullable=False)
    brand_en: Mapped[str] = mapped_column(String(64), nullable=False)
    corner: Mapped[str] = mapped_column(String(32), nullable=False)
    hotline: Mapped[str] = mapped_column(String(32), nullable=False)
    website: Mapped[str] = mapped_column(String(128), nullable=False)
    print_date: Mapped[str] = mapped_column(String(32), nullable=False)
    print_time: Mapped[str] = mapped_column(String(32), nullable=False)
    page_no: Mapped[str] = mapped_column(String(16), nullable=False)
    piece_mark: Mapped[str] = mapped_column(String(16), nullable=False)
    waybill_no: Mapped[str] = mapped_column(String(64), nullable=False)
    recv_name: Mapped[str] = mapped_column(String(64), nullable=False)
    recv_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    recv_province: Mapped[str] = mapped_column(String(32), nullable=False)
    recv_city: Mapped[str] = mapped_column(String(64), nullable=False)
    recv_district: Mapped[str] = mapped_column(String(64), nullable=False)
    recv_community: Mapped[str] = mapped_column(String(128), nullable=False)
    recv_door: Mapped[str] = mapped_column(String(64), nullable=False)
    send_name: Mapped[str] = mapped_column(String(64), nullable=False)
    send_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    send_addr: Mapped[str] = mapped_column(String(512), nullable=False)
    qty: Mapped[str] = mapped_column(String(16), nullable=False)
    seq: Mapped[str] = mapped_column(String(16), nullable=False)
    product: Mapped[str] = mapped_column(String(64), nullable=False)
    inspected: Mapped[str] = mapped_column(String(32), nullable=False)

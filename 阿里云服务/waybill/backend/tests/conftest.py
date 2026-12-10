import os

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("MYSQL_PASSWORD", "test-password")
os.environ.setdefault("WAYBILL_SKIP_PASSWORD_UPGRADE", "1")

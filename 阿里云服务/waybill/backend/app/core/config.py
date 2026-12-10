from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "waybill"
    mysql_password: str = "waybill"
    mysql_db: str = "yw_auto_test"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 720
    cors_origins: str = "http://localhost:5173"

    def model_post_init(self, __context) -> None:
        if not self.jwt_secret or self.jwt_secret == "change-me":
            raise ValueError("JWT_SECRET 未配置")
        if not self.mysql_password or self.mysql_password == "waybill":
            raise ValueError("MYSQL_PASSWORD 未配置")

    @property
    def database_url(self) -> str:
        return "mysql+pymysql://%s:%s@%s:%s/%s?charset=utf8mb4" % (
            quote_plus(self.mysql_user),
            quote_plus(self.mysql_password),
            self.mysql_host,
            self.mysql_port,
            self.mysql_db,
        )

    @property
    def cors_origin_list(self) -> list:
        items = []
        for part in self.cors_origins.split(","):
            origin = part.strip()
            if origin:
                items.append(origin)
        return items


settings = Settings()

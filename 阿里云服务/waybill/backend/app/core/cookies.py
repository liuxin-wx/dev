from fastapi import Request, Response

COOKIE_NAME = "waybill_token"


def cookie_secure(request: Request) -> bool:
    if request.headers.get("cf-connecting-ip"):
        return True
    proto = (request.headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
    return proto == "https"


def set_login_cookie(response: Response, request: Request, token: str, max_age: int) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=max_age,
        httponly=True,
        secure=cookie_secure(request),
        samesite="lax",
        path="/",
    )


def clear_login_cookie(response: Response, request: Request) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, samesite="lax", secure=False)
    if cookie_secure(request):
        response.delete_cookie(COOKIE_NAME, path="/", httponly=True, samesite="lax", secure=True)

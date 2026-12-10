import os
from typing import List, Optional

UPLOAD_DIR_NAME = "uploads"
MAX_BACKGROUND_BYTES = 12 * 1024 * 1024


def upload_dir(static_dir: str) -> str:
    return os.path.join(static_dir, UPLOAD_DIR_NAME)


def choose_extension(content_type: str, filename: str) -> Optional[str]:
    kind = (content_type or "").split(";")[0].strip().lower()
    by_type = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/pjpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }
    if kind in by_type:
        return by_type[kind]
    lower = (filename or "").lower()
    if lower.endswith(".jpeg") or lower.endswith(".jpg"):
        return ".jpg"
    if lower.endswith(".png"):
        return ".png"
    if lower.endswith(".webp"):
        return ".webp"
    if lower.endswith(".gif"):
        return ".gif"
    return None


def looks_like_image(ext: str, header: bytes) -> bool:
    if ext == ".jpg":
        return header.startswith(b"\xff\xd8\xff")
    if ext == ".png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if ext == ".gif":
        return header.startswith(b"GIF87a") or header.startswith(b"GIF89a")
    if ext == ".webp":
        return len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    return False


def list_uploaded(static_dir: str) -> List[str]:
    folder = upload_dir(static_dir)
    if not os.path.isdir(folder):
        return []
    names = []
    for entry in os.listdir(folder):
        if entry.startswith("."):
            continue
        path = os.path.join(folder, entry)
        if not os.path.isfile(path):
            continue
        lower = entry.lower()
        if not (
            lower.endswith(".jpg")
            or lower.endswith(".jpeg")
            or lower.endswith(".png")
            or lower.endswith(".webp")
            or lower.endswith(".gif")
        ):
            continue
        names.append(entry)
    names.sort(key=lambda entry: os.path.getmtime(os.path.join(folder, entry)), reverse=True)
    return ["%s/%s" % (UPLOAD_DIR_NAME, entry) for entry in names]

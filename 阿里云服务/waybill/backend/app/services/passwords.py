from sqlalchemy.orm import Session

from app.core.security import hash_password, is_bcrypt_hash
from app.models.tables import User


def upgrade_plaintext_passwords(db: Session) -> int:
    changed = 0
    for user in db.query(User).all():
        stored = user.password_hash or ""
        if not stored or is_bcrypt_hash(stored):
            continue
        user.password_hash = hash_password(stored)
        changed += 1
    if changed:
        db.commit()
    return changed

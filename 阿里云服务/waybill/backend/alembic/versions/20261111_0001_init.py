"""create waybill tables and seed the sample page"""

from alembic import op
from sqlalchemy.orm import Session

from app.data.seed import seed
from app.models import Base

revision = "20261111_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    with op.get_context().autocommit_block():
        Base.metadata.create_all(bind=bind)
    session = Session(bind=bind)
    seed(session)
    session.commit()


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())

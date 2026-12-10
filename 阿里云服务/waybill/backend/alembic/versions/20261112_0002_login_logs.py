"""record each successful login"""

from alembic import op

from app.models.tables import LoginLog

revision = "20261112_0002"
down_revision = "20261111_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    LoginLog.__table__.create(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    op.drop_table("login_logs")

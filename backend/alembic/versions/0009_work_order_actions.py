"""Registra acoes da OS sem inferir reparos a partir do diagnostico."""
from alembic import op
import sqlalchemy as sa

revision = "0009_work_order_actions"
down_revision = "0008_alert_recurrence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("work_orders", sa.Column("actions_taken", sa.String(1000), nullable=True))


def downgrade() -> None:
    op.drop_column("work_orders", "actions_taken")

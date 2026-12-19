"""add rooms and link devices

Revision ID: 0003
Revises: 0002
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    if not inspector.has_table("room"):
        op.create_table(
            "room",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("slug", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=100), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_room")),
            sa.UniqueConstraint("slug", name="uq_room_slug"),
        )

    inspector = inspect(bind)
    device_foreign_keys = inspector.get_foreign_keys("device")
    if not any(fk.get("name") == "fk_device_room_id_room" for fk in device_foreign_keys):
        op.create_foreign_key("fk_device_room_id_room", "device", "room", ["room_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    foreign_keys = inspector.get_foreign_keys("device")
    if any(fk.get("name") == "fk_device_room_id_room" for fk in foreign_keys):
        op.drop_constraint("fk_device_room_id_room", "device", type_="foreignkey")
    if inspector.has_table("room"):
        op.drop_table("room")

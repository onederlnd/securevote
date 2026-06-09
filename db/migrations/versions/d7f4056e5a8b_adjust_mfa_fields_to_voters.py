"""adjust mfa fields to voters

Revision ID: d7f4056e5a8b
Revises: b5ea83effacf
Create Date: 2026-06-09 10:13:28.934820

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d7f4056e5a8b"
down_revision: Union[str, Sequence[str], None] = "b5ea83effacf"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.add_column("voters", sa.Column("totp_secret", sa.String(), nullable=True))
    op.add_column(
        "voters",
        sa.Column("totp_enabled", sa.Boolean(), nullable=False, server_default="0"),
    )
    op.add_column("voters", sa.Column("backup_codes", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("voters", "backup_codes")
    op.drop_column("voters", "totp_enabled")
    op.drop_column("voters", "totp_secret")

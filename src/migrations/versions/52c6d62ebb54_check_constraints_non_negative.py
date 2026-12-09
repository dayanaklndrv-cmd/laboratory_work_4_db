"""check constraints non negative

Revision ID: 52c6d62ebb54
Revises: 
Create Date: 2026-12-08 18:25:45.909098

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '52c6d62ebb54'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_check_constraint(
        "ck_users_balance_non_negative", "users", "balance >= 0"
    )
    op.create_check_constraint(
        "ck_products_stock_non_negative", "products", "stock >= 0"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("ck_products_stock_non_negative", "products", type_="check")
    op.drop_constraint("ck_users_balance_non_negative", "users", type_="check")

"""Add performance indexes

Revision ID: 002_perf_idx
Revises: 15bd6d96fa92
Create Date: 2026-04-22 00:33:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '002_perf_idx'
down_revision: Union[str, Sequence[str], None] = '15bd6d96fa92'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Holdings indexes (portfolio_id and stock_symbol)
    op.create_index("idx_holdings_portfolio_id", "holdings", ["portfolio_id"])
    op.create_index("idx_holdings_symbol", "holdings", ["stock_symbol"])
    
    # 2. Risk Reports compound index for fast "get latest" lookups
    op.create_index("idx_risk_reports_portfolio_date", "risk_reports", ["portfolio_id", "generated_at"])
    
    # 3. Risk Alerts compound index for fast unread count by portfolio
    op.create_index("idx_risk_alerts_portfolio_read", "risk_alerts", ["portfolio_id", "is_read"])
    
    # 4. Triggered at index for chronological alert lists
    op.create_index("idx_risk_alerts_triggered_at", "risk_alerts", ["triggered_at"])
    
    # 5. Owner ID index for fast user portfolio retrieval
    op.create_index("idx_portfolios_owner_id", "portfolios", ["owner_id"])
    
    # 6. Alert Configs portfolio lookup
    op.create_index("idx_alert_configs_portfolio_id", "alert_configs", ["portfolio_id"])


def downgrade() -> None:
    op.drop_index("idx_alert_configs_portfolio_id", "alert_configs")
    op.drop_index("idx_portfolios_owner_id", "portfolios")
    op.drop_index("idx_risk_alerts_triggered_at", "risk_alerts")
    op.drop_index("idx_risk_alerts_portfolio_read", "risk_alerts")
    op.drop_index("idx_risk_reports_portfolio_date", "risk_reports")
    op.drop_index("idx_holdings_symbol", "holdings")
    op.drop_index("idx_holdings_portfolio_id", "holdings")

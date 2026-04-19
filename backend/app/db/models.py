"""
RiskLoom – SQLAlchemy 2.0 ORM Models
All tables use UUID primary keys, timezone-aware datetimes, and full cascade rules.
"""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


# ── Python Enums (also registered as native PostgreSQL ENUM types) ─────────────

class UserRole(str, enum.Enum):
    GUEST    = "GUEST"
    INVESTOR = "INVESTOR"
    ANALYST  = "ANALYST"
    ADMIN    = "ADMIN"


class RiskLevel(str, enum.Enum):
    LOW      = "LOW"
    MODERATE = "MODERATE"
    HIGH     = "HIGH"
    CRITICAL = "CRITICAL"


class AlertType(str, enum.Enum):
    VOLATILITY_SPIKE    = "VOLATILITY_SPIKE"
    VAR_BREACH          = "VAR_BREACH"
    DRAWDOWN_LIMIT      = "DRAWDOWN_LIMIT"
    CONCENTRATION_RISK  = "CONCENTRATION_RISK"
    RSI_LEVEL           = "RSI_LEVEL"


# ── Helper: reusable UUID column factory ──────────────────────────────────────

def _uuid_pk() -> Mapped[uuid.UUID]:
    """Shorthand: UUID primary key with a Python-side uuid4 default."""
    return mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


# ══════════════════════════════════════════════════════════════════════════════
# TABLE 1 — users
# ══════════════════════════════════════════════════════════════════════════════

class User(Base):
    """Application user, authenticated via Firebase."""

    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_firebase_uid", "firebase_uid"),
        Index("ix_users_email", "email"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    firebase_uid: Mapped[str] = mapped_column(
        String(128), unique=True, nullable=False
    )
    username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="userrole", create_type=True),
        nullable=False,
        default=UserRole.INVESTOR,
        server_default=UserRole.INVESTOR.value,
    )
    base_currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="USD", server_default="USD"
    )
    email_alerts: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_login: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ── Relationships ────────────────────────────────────────────────────────
    portfolios: Mapped[List["Portfolio"]] = relationship(
        "Portfolio",
        back_populates="owner",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<User id={self.user_id} email={self.email!r} role={self.role}>"


# ══════════════════════════════════════════════════════════════════════════════
# TABLE 2 — portfolios
# ══════════════════════════════════════════════════════════════════════════════

class Portfolio(Base):
    """A named collection of stock holdings belonging to a user."""

    __tablename__ = "portfolios"
    __table_args__ = (
        Index("ix_portfolios_owner_id", "owner_id"),
    )

    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    base_currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="USD", server_default="USD"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_updated: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ── Relationships ────────────────────────────────────────────────────────
    owner: Mapped["User"] = relationship("User", back_populates="portfolios")
    holdings: Mapped[List["Holding"]] = relationship(
        "Holding",
        back_populates="portfolio",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    risk_reports: Mapped[List["RiskReport"]] = relationship(
        "RiskReport",
        back_populates="portfolio",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="RiskReport.generated_at.desc()",
    )
    alert_configs: Mapped[List["AlertConfig"]] = relationship(
        "AlertConfig",
        back_populates="portfolio",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    risk_alerts: Mapped[List["RiskAlert"]] = relationship(
        "RiskAlert",
        back_populates="portfolio",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="RiskAlert.triggered_at.desc()",
    )

    def __repr__(self) -> str:
        return f"<Portfolio id={self.portfolio_id} name={self.name!r}>"


# ══════════════════════════════════════════════════════════════════════════════
# TABLE 3 — holdings
# ══════════════════════════════════════════════════════════════════════════════

class Holding(Base):
    """A single stock position inside a portfolio."""

    __tablename__ = "holdings"
    __table_args__ = (
        Index("ix_holdings_portfolio_id", "portfolio_id"),
        Index("ix_holdings_symbol", "stock_symbol"),
    )

    holding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("portfolios.portfolio_id", ondelete="CASCADE"),
        nullable=False,
    )
    stock_symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(15, 4), nullable=False)
    avg_buy_price: Mapped[Decimal] = mapped_column(Numeric(15, 4), nullable=False)
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # ── Relationships ────────────────────────────────────────────────────────
    portfolio: Mapped["Portfolio"] = relationship("Portfolio", back_populates="holdings")

    def __repr__(self) -> str:
        return (
            f"<Holding id={self.holding_id} symbol={self.stock_symbol!r} "
            f"qty={self.quantity}>"
        )


# ══════════════════════════════════════════════════════════════════════════════
# TABLE 4 — risk_reports
# ══════════════════════════════════════════════════════════════════════════════

class RiskReport(Base):
    """A point-in-time snapshot of portfolio risk metrics and AI narrative."""

    __tablename__ = "risk_reports"
    __table_args__ = (
        Index("ix_risk_reports_portfolio_id", "portfolio_id"),
        Index("ix_risk_reports_generated_at", "generated_at"),
    )

    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("portfolios.portfolio_id", ondelete="CASCADE"),
        nullable=False,
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # ── Quantitative metrics ─────────────────────────────────────────────────
    volatility:            Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True)
    sharpe_ratio:          Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    beta:                  Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True)
    var_95:                Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 4), nullable=True)
    var_99:                Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 4), nullable=True)
    max_drawdown:          Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True)
    diversification_index: Mapped[Optional[Decimal]] = mapped_column(Numeric(5,  4), nullable=True)
    risk_score:            Mapped[Optional[Decimal]] = mapped_column(Numeric(5,  2), nullable=True)

    # ── Categorical & narrative ───────────────────────────────────────────────
    risk_level: Mapped[Optional[RiskLevel]] = mapped_column(
        SAEnum(RiskLevel, name="risklevel", create_type=True), nullable=True
    )
    ai_narrative: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pdf_path:     Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    # ── Relationships ────────────────────────────────────────────────────────
    portfolio: Mapped["Portfolio"] = relationship(
        "Portfolio", back_populates="risk_reports"
    )

    def __repr__(self) -> str:
        return (
            f"<RiskReport id={self.report_id} portfolio={self.portfolio_id} "
            f"score={self.risk_score} level={self.risk_level}>"
        )


# ══════════════════════════════════════════════════════════════════════════════
# TABLE 5 — alert_configs
# ══════════════════════════════════════════════════════════════════════════════

class AlertConfig(Base):
    """User-defined threshold rule that triggers a RiskAlert when breached."""

    __tablename__ = "alert_configs"
    __table_args__ = (
        Index("ix_alert_configs_portfolio_id", "portfolio_id"),
    )

    config_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("portfolios.portfolio_id", ondelete="CASCADE"),
        nullable=False,
    )
    alert_type: Mapped[AlertType] = mapped_column(
        SAEnum(AlertType, name="alerttype", create_type=True), nullable=False
    )
    threshold_value: Mapped[Decimal] = mapped_column(Numeric(15, 4), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    # ── Relationships ────────────────────────────────────────────────────────
    portfolio: Mapped["Portfolio"] = relationship(
        "Portfolio", back_populates="alert_configs"
    )
    risk_alerts: Mapped[List["RiskAlert"]] = relationship(
        "RiskAlert",
        back_populates="config",
        # Do NOT cascade delete — keep historical alerts even if config removed
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return (
            f"<AlertConfig id={self.config_id} type={self.alert_type} "
            f"threshold={self.threshold_value} active={self.is_active}>"
        )


# ══════════════════════════════════════════════════════════════════════════════
# TABLE 6 — risk_alerts
# ══════════════════════════════════════════════════════════════════════════════

class RiskAlert(Base):
    """A fired alert event — immutable audit record of a threshold breach."""

    __tablename__ = "risk_alerts"
    __table_args__ = (
        Index("ix_risk_alerts_portfolio_id", "portfolio_id"),
        Index("ix_risk_alerts_triggered_at", "triggered_at"),
        Index("ix_risk_alerts_is_read", "is_read"),          # speeds up "unread" queries
    )

    alert_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    portfolio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("portfolios.portfolio_id", ondelete="CASCADE"),
        nullable=False,
    )
    # config_id is nullable — alerts can be fired programmatically without a config
    config_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("alert_configs.config_id", ondelete="SET NULL"),
        nullable=True,
    )
    alert_type: Mapped[AlertType] = mapped_column(
        SAEnum(AlertType, name="alerttype", create_type=False),  # reuse existing type
        nullable=False,
    )
    current_value:   Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 4), nullable=True)
    threshold_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 4), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    triggered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    # ── Relationships ────────────────────────────────────────────────────────
    portfolio: Mapped["Portfolio"] = relationship(
        "Portfolio", back_populates="risk_alerts"
    )
    config: Mapped[Optional["AlertConfig"]] = relationship(
        "AlertConfig", back_populates="risk_alerts"
    )

    def __repr__(self) -> str:
        return (
            f"<RiskAlert id={self.alert_id} type={self.alert_type} "
            f"read={self.is_read} at={self.triggered_at}>"
        )

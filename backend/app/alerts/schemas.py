from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from app.db.models import AlertType


class AlertConfigBase(BaseModel):
    alert_type: AlertType
    threshold_value: Decimal
    is_active: bool = True


class AlertConfigCreate(AlertConfigBase):
    pass


class AlertConfigResponse(AlertConfigBase):
    config_id: uuid.UUID
    portfolio_id: uuid.UUID

    class Config:
        from_attributes = True


class RiskAlertResponse(BaseModel):
    alert_id: uuid.UUID
    portfolio_id: uuid.UUID
    config_id: Optional[uuid.UUID] = None
    alert_type: AlertType
    current_value: Optional[Decimal] = None
    threshold_value: Optional[Decimal] = None
    message: str
    triggered_at: datetime
    is_read: bool

    class Config:
        from_attributes = True


class AlertHistoryResponse(BaseModel):
    items: List[RiskAlertResponse]
    total: int
    page: int
    limit: int

from __future__ import annotations
import logging
from typing import List, TYPE_CHECKING
from app.db.models import Portfolio
from notifications.email import EmailService

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.db.models import User, RiskAlert

logger = logging.getLogger(__name__)

class NotificationService:
    def notify(self, user: User, portfolio_id: str, alerts: List[RiskAlert], db_session: Session) -> None:
        """
        Orchestrates notifications based on user preferences.
        Currently supports email alerts via SendGrid.
        """
        if not alerts:
            return

        logger.info(f"Processing notifications for user {user.email} and portfolio {portfolio_id}")
        
        # Determine portfolio name for context
        portfolio = db_session.query(Portfolio).filter_by(portfolio_id=portfolio_id).first()
        portfolio_name = portfolio.name if portfolio else "Your Portfolio"

        # Check user preferences for email alerts
        if user.email_alerts:
            email_svc = EmailService()
            success = email_svc.send_alert_email(
                user.email, 
                user.username, 
                alerts, 
                portfolio_name
            )
            if success:
                logger.info(f"Email notification successfully sent to {user.email}")
            else:
                logger.error(f"Failed to send email notification to {user.email}")
        else:
            logger.info(f"Email alerts disabled for user {user.email}")

        # Note: Database alerts are already saved by AlertEvaluator in the analysis pipeline.

from __future__ import annotations
import logging
from typing import List, TYPE_CHECKING
from decimal import Decimal

from app.db.models import AlertConfig, RiskAlert, Holding, AlertType
from analytics.risk_engine import RiskResult
from analytics.technical import TechResult

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

class AlertEvaluator:
    def evaluate(self, portfolio_id: str, risk_result: RiskResult, tech_results: List[TechResult], db_session: Session) -> List[RiskAlert]:
        """
        Evaluates portfolio risk and technical results against active alert configurations.
        Triggers alerts and saves them to the database.
        """
        logger.info(f"Evaluating alerts for portfolio {portfolio_id}")
        
        configs = db_session.query(AlertConfig).filter_by(
            portfolio_id=portfolio_id, 
            is_active=True
        ).all()
        
        triggered = []
        
        for config in configs:
            breached = False
            current_value = None
            message = ""
            
            try:
                if config.alert_type == AlertType.VOLATILITY_SPIKE:
                    # RiskResult.volatility is 0.23 for 23%
                    current_value = round(risk_result.volatility * 100, 2) if risk_result.volatility is not None else None
                    if current_value is not None:
                        breached = current_value > float(config.threshold_value)
                        message = f"Portfolio volatility {current_value}% exceeded your threshold of {config.threshold_value}%"
                
                elif config.alert_type == AlertType.VAR_BREACH:
                    # var_95 is negative $ amount. Convert to absolute % of total value.
                    if risk_result.var_95 is not None and risk_result.total_value > 0:
                        val_pct = (abs(risk_result.var_95) / risk_result.total_value) * 100
                        current_value = round(val_pct, 2)
                        breached = current_value > float(config.threshold_value)
                        message = f"1-day VaR (95%) is {current_value}% of portfolio — above your {config.threshold_value}% limit"
                
                elif config.alert_type == AlertType.DRAWDOWN_LIMIT:
                    # max_drawdown is negative fraction e.g. -0.23
                    current_value = round(abs(risk_result.max_drawdown) * 100, 2) if risk_result.max_drawdown is not None else None
                    if current_value is not None:
                        breached = current_value > float(config.threshold_value)
                        message = f"Max drawdown {current_value}% has exceeded your limit of {config.threshold_value}%"
                
                elif config.alert_type == AlertType.CONCENTRATION_RISK:
                    holdings = db_session.query(Holding).filter_by(portfolio_id=portfolio_id).all()
                    if holdings:
                        total_cost = sum(float(h.quantity) * float(h.avg_buy_price) for h in holdings)
                        if total_cost > 0:
                            max_weight = max((float(h.quantity) * float(h.avg_buy_price) / total_cost * 100 for h in holdings), default=0)
                            current_value = round(max_weight, 2)
                            breached = current_value > float(config.threshold_value)
                            message = f"Top holding is {current_value}% of portfolio — above your {config.threshold_value}% concentration limit"
                
                elif config.alert_type == AlertType.RSI_LEVEL:
                    for tech in tech_results:
                        if tech.rsi and tech.rsi > float(config.threshold_value):
                            current_value = round(tech.rsi, 2)
                            breached = True
                            message = f"{tech.symbol} RSI is {current_value} — overbought above your threshold of {config.threshold_value}"
                            break
                
                if breached and current_value is not None:
                    alert = RiskAlert(
                        portfolio_id=portfolio_id,
                        config_id=config.config_id,
                        alert_type=config.alert_type,
                        current_value=Decimal(str(current_value)),
                        threshold_value=config.threshold_value,
                        message=message
                    )
                    db_session.add(alert)
                    triggered.append(alert)
                    logger.info(f"Alert triggered: {message}")
                    
            except Exception as e:
                logger.error(f"Error evaluating alert config {config.config_id}: {str(e)}")
        
        if triggered:
            db_session.commit()
            
        return triggered

import uuid
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import jinja2
import weasyprint
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Portfolio, Holding, RiskReport, RiskAlert
from analytics.risk_engine import RiskResult
from analytics.technical import TechnicalAnalyzer
from app.market.client import MarketDataService
from ai.explainer import AIExplainer

logger = logging.getLogger(__name__)

def risk_to_result(report: RiskReport) -> RiskResult:
    """Helper to convert RiskReport DB model to RiskResult dataclass for AI Explainer."""
    return RiskResult(
        portfolio_id=str(report.portfolio_id),
        volatility=float(report.volatility) if report.volatility else None,
        var_95=float(report.var_95) if report.var_95 else None,
        var_99=float(report.var_99) if report.var_99 else None,
        sharpe_ratio=float(report.sharpe_ratio) if report.sharpe_ratio else None,
        beta=float(report.beta) if report.beta else None,
        max_drawdown=float(report.max_drawdown) if report.max_drawdown else None,
        diversification_index=float(report.diversification_index) if report.diversification_index else None,
        risk_score=float(report.risk_score) if report.risk_score else None,
        risk_level=report.risk_level.name if report.risk_level else None,
    )

class ReportGenerator:
    def generate(self, portfolio_id: str, db_session: Session, include_ai: bool = False) -> str:
        """
        Generates a professional PDF risk report for a portfolio.
        Saves locally and returns the absolute path.
        """
        logger.info(f"Generating PDF report for portfolio {portfolio_id}")

        # 1. Fetch data
        portfolio = db_session.query(Portfolio).filter_by(portfolio_id=portfolio_id).first()
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")

        holdings = db_session.query(Holding).filter_by(portfolio_id=portfolio_id).all()
        risk_report = db_session.query(RiskReport).filter_by(portfolio_id=portfolio_id).order_by(RiskReport.generated_at.desc()).first()
        recent_alerts = db_session.query(RiskAlert).filter_by(portfolio_id=portfolio_id).order_by(RiskAlert.triggered_at.desc()).limit(20).all()
        
        # We need technicals for the table even if not doing AI narrative
        analyzer = TechnicalAnalyzer()
        market_service = MarketDataService()
        tech_results = analyzer.compute_for_portfolio(portfolio_id, db_session, market_service)
        
        ai_data = {}
        if include_ai and risk_report:
            explainer = AIExplainer()
            ai_data = explainer.explain(
                portfolio.name, 
                len(holdings), 
                risk_to_result(risk_report), 
                tech_results
            )
        
        # 2. Render HTML Template
        template_dir = Path(__file__).parent / "templates"
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(template_dir)))
        template = env.get_template("report.html")
        
        html_out = template.render(
            portfolio=portfolio,
            holdings=holdings,
            risk=risk_report,
            technicals=tech_results,
            alerts=recent_alerts,
            ai=ai_data,
            include_ai=include_ai,
            generated_at=datetime.utcnow().strftime("%B %d, %Y %H:%M UTC")
        )
        
        # 3. Convert to PDF
        report_id = str(uuid.uuid4())
        # Use /app/reports for production, fallback to local reports dir for dev
        base_dir = "/app/reports"
        if not Path(base_dir).exists():
            base_dir = str(Path(__file__).parent.parent.parent / "reports_local")
            Path(base_dir).mkdir(exist_ok=True)
            
        pdf_filename = f"{report_id}.pdf"
        pdf_path = f"{base_dir}/{pdf_filename}"
        
        logger.info(f"Writing PDF to {pdf_path}")
        weasyprint.HTML(string=html_out).write_pdf(pdf_path)
        
        # 4. Update the DB record with the PDF path
        if risk_report:
            # Store the relative path or the filename so the API can serve it
            risk_report.pdf_path = pdf_filename
            db_session.commit()
            
        return pdf_path

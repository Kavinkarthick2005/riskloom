from workers.celery_app import app as celery_app
from app.core.config import settings
from app.db.models import User, Portfolio
from app.market.client import MarketDataService

# Core business logic imports (ensure these modules exist in app/risk, app/reporting, etc.)
# If they are not yet implemented, you will need to create them.
try:
    from analytics.risk_engine import RiskEngine
    from analytics.technical import TechnicalAnalyzer
    from app.alerts.evaluator import AlertEvaluator
    from ai.explainer import AIExplainer
    from reports.generator import ReportGenerator
    from notifications.service import NotificationService
except ImportError as e:
    # During initial setup, we might not have all modules.
    # Logging the error but letting the module load so the user can see the tasks.
    import logging
    logging.warning(f"Could not import business logic components: {e}")
    # Define stubs so the tasks don't crash on load
    class RiskEngine: 
        def compute(self, *args): pass
    class TechnicalAnalyzer:
        def compute_for_portfolio(self, *args): pass
    class AlertEvaluator:
        def evaluate(self, *args): pass
    class AIExplainer:
        def explain(self, *args): return {"summary": "", "recommendations": [], "full_text": ""}
    class ReportGenerator:
        def generate(self, *args): return "report_placeholder.pdf"
    class NotificationService:
        def notify(self, *args): pass

@celery_app.task(bind=True, max_retries=3, name="workers.tasks.run_risk_analysis")
def run_risk_analysis(self, portfolio_id: str):
    try:
        # Create synchronous SQLAlchemy session (NOT async — Celery is sync)
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        
        # Replace async driver with sync driver for SQLAlchemy 2.0 sync session
        sync_db_url = settings.DATABASE_URL.replace("postgresql+asyncpg", "postgresql+psycopg2")
        engine = create_engine(sync_db_url)
        Session = sessionmaker(bind=engine)
        db = Session()
        
        try:
            market_service = MarketDataService()
            
            risk_result = RiskEngine().compute(portfolio_id, db, market_service)
            tech_results = TechnicalAnalyzer().compute_for_portfolio(portfolio_id, db, market_service)
            
            # Phase 3: AI Explanation (Groq)
            portfolio = db.query(Portfolio).filter(Portfolio.portfolio_id == portfolio_id).first()
            holdings_count = db.query(Holding).filter(Holding.portfolio_id == portfolio_id).count()
            
            ai_data = AIExplainer().explain(
                portfolio.name if portfolio else "Unknown Portfolio",
                holdings_count,
                risk_result,
                tech_results
            )
            
            # Update the latest RiskReport with the narrative
            report = db.query(RiskReport).filter(RiskReport.portfolio_id == portfolio_id).order_by(RiskReport.generated_at.desc()).first()
            if report:
                report.ai_narrative = ai_data.get("full_text")
                db.commit()

            # Phase 4: Alerts
            alerts = AlertEvaluator().evaluate(portfolio_id, risk_result, tech_results, db)
            
            if alerts:
                user = db.query(User).join(Portfolio).filter(Portfolio.portfolio_id == portfolio_id).first()
                if user:
                    NotificationService().notify(user, portfolio_id, alerts, db)
            
            return {
                "status": "complete", 
                "portfolio_id": portfolio_id, 
                "risk_score": float(risk_result.risk_score) if risk_result and hasattr(risk_result, 'risk_score') and risk_result.risk_score else None
            }
        finally:
            db.close()
            
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)

@celery_app.task(name="workers.tasks.generate_report_task")
def generate_report_task(portfolio_id: str, include_ai: bool):
    # sync session same as above
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    
    sync_db_url = settings.DATABASE_URL.replace("postgresql+asyncpg", "postgresql+psycopg2")
    engine = create_engine(sync_db_url)
    Session = sessionmaker(bind=engine)
    db = Session()
    
    try:
        pdf_path = ReportGenerator().generate(portfolio_id, db, include_ai)
        return {"status": "complete", "pdf_path": pdf_path}
    finally:
        db.close()

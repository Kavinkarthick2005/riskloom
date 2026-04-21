from celery import Celery
from app.core.config import settings

# Celery instance setup
app = Celery(
    "riskloom",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.REDIS_URL,
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# Optional: task routing
app.conf.task_routes = {
    "workers.tasks.run_risk_analysis": {"queue": "celery"},
    "workers.tasks.generate_report_task": {"queue": "celery"},
}

# Autodiscover tasks from the workers directory
app.autodiscover_tasks(["workers"])

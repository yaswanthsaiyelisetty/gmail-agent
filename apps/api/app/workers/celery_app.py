from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "gmail_support",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks.health"],
)
celery_app.conf.update(
    accept_content=["json"],
    task_serializer="json",
    result_serializer="json",
    enable_utc=True,
    timezone="UTC",
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_default_queue="default",
    task_routes={
        "app.workers.tasks.health.*": {"queue": "maintenance"},
    },
)

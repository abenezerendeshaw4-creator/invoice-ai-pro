from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery("invoice_ai_pro", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,  # re-deliver if a worker dies mid-task
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_always_eager=settings.celery_always_eager,
    task_serializer="json",
    accept_content=["json"],
    imports=["app.worker.tasks"],
)

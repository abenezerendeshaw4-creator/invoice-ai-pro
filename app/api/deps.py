import uuid
from collections.abc import Callable

from app.core.config import get_settings
from app.services.storage import LocalStorage

Enqueue = Callable[[uuid.UUID], None]


def get_storage() -> LocalStorage:
    return LocalStorage(get_settings().storage_dir)


def get_enqueuer() -> Enqueue:
    """Indirection so tests can process synchronously without a broker."""
    from app.worker.tasks import enqueue_processing

    return enqueue_processing

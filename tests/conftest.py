import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from fpdf import FPDF
from sqlalchemy.orm import Session

from app.api.deps import get_enqueuer, get_storage
from app.db import session as db_session
from app.db.base import Base
from app.extraction.rules import RuleBasedExtractor
from app.main import create_app
from app.services.processing import process_document
from app.services.storage import LocalStorage

FIXTURES = Path(__file__).parent / "fixtures"

# Postgres in CI (TEST_DATABASE_URL), SQLite locally for zero-setup runs.
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///./test.db")


@pytest.fixture
def db() -> Iterator[Session]:
    db_session.configure(TEST_DATABASE_URL)
    engine = db_session.get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with db_session.session_factory()() as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def storage(tmp_path: Path) -> LocalStorage:
    return LocalStorage(tmp_path / "storage")


@pytest.fixture
def enqueued() -> list[uuid.UUID]:
    return []


@pytest.fixture
def client(db: Session, storage: LocalStorage, enqueued: list[uuid.UUID]) -> Iterator[TestClient]:
    """API client whose 'queue' processes documents synchronously with the rules extractor."""

    def run_inline(document_id: uuid.UUID) -> None:
        enqueued.append(document_id)
        with db_session.session_factory()() as worker_db:
            process_document(worker_db, document_id, RuleBasedExtractor())

    app = create_app()
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_enqueuer] = lambda: run_inline
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_text() -> str:
    return (FIXTURES / "sample_invoice.txt").read_text()


@pytest.fixture
def sample_pdf(sample_text: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Courier", size=9)
    for line in sample_text.splitlines():
        pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())

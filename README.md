# InvoiceAI Pro

A backend for turning invoice files into structured, queryable data.

You upload a PDF or text invoice and get a `202 Accepted` back right away. A Celery worker then extracts the vendor, number, dates, totals and line items, cross-checks the arithmetic, and stores the result in PostgreSQL with a confidence score.

## Stack

FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL · Celery + Redis · pypdf · Claude API (optional) · pytest · Docker · GitHub Actions

## How it works

```
POST /documents ─► validate type/size ─► content-addressed storage (sha256) ─► documents row ─► Celery
                                                                                                 │
                       ┌─────────────────────────────────────────────────────────────────────────┘
                       ▼
              extract text (pypdf / plain text)
                       ▼
              extractor: rules (regex, offline)  or  llm (Claude → falls back to rules)
                       ▼
              validate: subtotal + tax = total, Σ line items = subtotal, qty × price = amount
                       ▼
              invoices + line_items rows, confidence 0..1, warnings[]
```

Design points:

- **Duplicate uploads are free.** Files are stored under their SHA-256, and re-uploading the same bytes returns the existing document (`200`) without queueing more work. A unique constraint also covers concurrent uploads.
- **Idempotent, retryable tasks.** `acks_late` means a crashed worker's task is redelivered. Processing an already-extracted document is a no-op. Bad input (no text layer, unreadable PDF) is marked `FAILED` with a reason. Unexpected errors retry with exponential backoff, and the document is marked `FAILED` only after the last retry.
- **Pluggable extractors.** The rule-based extractor needs no network access and is fully tested. The Claude extractor handles messy layouts, its JSON output is validated with Pydantic, and it falls back to rules if the call fails.
- **Money is `Decimal`/`NUMERIC`** end to end.

## API

| Method | Path | |
| --- | --- | --- |
| `POST` | `/documents` | multipart upload (`application/pdf`, `text/plain`, max 10 MB) |
| `GET` | `/documents/{id}` | status (`UPLOADED`, `PROCESSING`, `EXTRACTED`, `FAILED`) plus the invoice when ready |
| `POST` | `/documents/{id}/reprocess` | re-run extraction, for example after switching extractors |
| `GET` | `/invoices` | filter by `vendor`, `date_from`, `date_to`, `min_confidence`; paginated |
| `GET` | `/invoices/{id}` | single invoice with line items |
| `GET` | `/health` | DB check |

Interactive docs are at `/docs` once it's running.

## Running

```bash
cp .env.example .env
docker compose up --build
curl -F "file=@tests/fixtures/sample_invoice.txt;type=text/plain" localhost:8000/documents
```

To use Claude for extraction, set `EXTRACTOR=llm` and `ANTHROPIC_API_KEY` before `docker compose up`.

Local development:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev,llm]"
docker compose up -d postgres redis
alembic upgrade head
uvicorn app.main:app --reload
celery -A app.worker.celery_app worker -l info
```

## Tests

```bash
pytest                                     # SQLite, no setup needed
TEST_DATABASE_URL=postgresql+psycopg://... pytest   # what CI runs
```

The API tests swap the Celery queue for an inline runner, so the whole flow runs synchronously: upload → extraction → stored invoice. The PDF test generates a real PDF with fpdf2 and runs it through pypdf.

## Layout

```
app/
  api/          routes (documents, invoices, health) and dependencies
  core/         settings
  db/           engine/session management, declarative base
  extraction/   text extraction, rules + LLM extractors, validation, pipeline
  models/       SQLAlchemy models
  schemas/      Pydantic response models
  services/     storage, document lifecycle, processing
  worker/       Celery app and tasks
migrations/     Alembic
tests/
```

## Roadmap

Known gaps are listed in [docs/ISSUES.md](docs/ISSUES.md). A Next.js review UI is next.

## License

MIT

# Known gaps / planned work

Each item below can be opened as a GitHub issue.

## Bugs

### Currency detection matches "Br" inside ordinary words
`detect_currency` falls back to substring checks for symbols, and `"Br"` (Ethiopian birr) matches words like "Bring", "Brother" or "Broadway". An invoice with no ISO code but a vendor called "Brown & Co" is tagged `ETB`.
**Done when:** symbol matching only fires next to an amount (for example `Br 1,200.00` or `1,200.00 Br`), with regression tests.

### Documents stay UPLOADED forever if enqueueing fails
The document row is committed, then `enqueue()` is called. If Redis is down at that moment, the request errors but the document exists and is never processed. A retry of the upload hits the dedupe path and returns `200` without queueing anything.
**Done when:** a document that is still `UPLOADED` gets re-enqueued, either by a periodic sweeper or by enqueueing from the dedupe path. This needs a test.

### Documents can get stuck in PROCESSING
If a worker is killed after setting `PROCESSING` and the broker doesn't redeliver (for example, the visibility timeout expired), `/reprocess` refuses with `409` forever.
**Done when:** `PROCESSING` older than a configurable timeout counts as stale and can be reprocessed.

## Features

- **OCR for scanned PDFs and images.** Currently these fail with "no extractable text". Add Tesseract (or Claude vision) behind the same extractor interface.
- **S3/MinIO storage backend** alongside `LocalStorage`, so the API and worker don't need a shared volume.
- **Next.js review UI.** List low-confidence invoices, show warnings, and let a person correct the fields. Corrections should be stored separately from the extracted values.
- **API authentication and per-tenant isolation.**

## Quality

- The line-item regex silently drops valid rows: quantities with thousands separators ("Screws 1,000 0.50 500.00") and descriptions that start with a digit ("1TB SSD 2 4,000.00 8,000.00"). Both come back with no line items, which then shows up as a "line items sum" warning. Add fixture invoices and parameterised tests, then fix the pattern.

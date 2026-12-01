def upload(client, content: bytes, content_type: str, name: str = "invoice"):
    return client.post("/documents", files={"file": (name, content, content_type)})


def test_pdf_upload_is_processed_into_an_invoice(client, sample_pdf):
    res = upload(client, sample_pdf, "application/pdf", "inv.pdf")
    assert res.status_code == 202

    doc = client.get(f"/documents/{res.json()['id']}").json()
    assert doc["status"] == "EXTRACTED"
    invoice = doc["invoice"]
    assert invoice["invoice_number"] == "INV-2025-0147"
    assert invoice["total"] == "20700.00"
    assert len(invoice["line_items"]) == 3
    assert invoice["confidence"] == 1.0
    assert invoice["extractor"] == "rules"


def test_duplicate_upload_returns_existing_document_without_reprocessing(
    client, sample_text, enqueued
):
    first = upload(client, sample_text.encode(), "text/plain")
    second = upload(client, sample_text.encode(), "text/plain")

    assert first.status_code == 202
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert len(enqueued) == 1


def test_rejects_unsupported_types(client):
    res = upload(client, b"\x89PNG....", "image/png")
    assert res.status_code == 415


def test_rejects_empty_files(client):
    assert upload(client, b"", "text/plain").status_code == 400


def test_rejects_files_over_the_size_limit(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "max_upload_bytes", 10)
    assert upload(client, b"x" * 11, "text/plain").status_code == 413


def test_document_without_text_is_marked_failed(client):
    res = upload(client, b"   \n  short  \n", "text/plain")
    doc = client.get(f"/documents/{res.json()['id']}").json()

    assert doc["status"] == "FAILED"
    assert "no extractable text" in doc["error"]
    assert doc["invoice"] is None


def test_reprocess_replaces_the_invoice(client, sample_text, enqueued):
    doc_id = upload(client, sample_text.encode(), "text/plain").json()["id"]
    first_invoice = client.get(f"/documents/{doc_id}").json()["invoice"]["id"]

    res = client.post(f"/documents/{doc_id}/reprocess")
    assert res.status_code == 202

    doc = client.get(f"/documents/{doc_id}").json()
    assert doc["status"] == "EXTRACTED"
    assert doc["attempts"] == 2
    assert doc["invoice"]["id"] != first_invoice
    assert len(enqueued) == 2


def test_unknown_document_is_404(client):
    assert client.get("/documents/00000000-0000-0000-0000-000000000000").status_code == 404

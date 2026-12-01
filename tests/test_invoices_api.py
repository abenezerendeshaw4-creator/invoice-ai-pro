INVOICE_TEMPLATE = """{vendor}
Invoice No: {number}
Invoice Date: {date}
Subtotal: USD {total}
Total: USD {total}
"""


def seed(client, vendor: str, number: str, date: str, total: str) -> None:
    text = INVOICE_TEMPLATE.format(vendor=vendor, number=number, date=date, total=total)
    res = client.post("/documents", files={"file": (f"{number}.txt", text.encode(), "text/plain")})
    assert res.status_code == 202


def test_lists_invoices_newest_first_with_pagination(client):
    seed(client, "Alpha Trading", "A-1", "2025-01-10", "100.00")
    seed(client, "Beta Logistics", "B-1", "2025-03-01", "200.00")
    seed(client, "Alpha Trading", "A-2", "2025-02-15", "300.00")

    page = client.get("/invoices", params={"limit": 2}).json()

    assert page["total"] == 3
    assert [i["invoice_number"] for i in page["items"]] == ["B-1", "A-2"]


def test_filters_by_vendor_and_date_range(client):
    seed(client, "Alpha Trading", "A-1", "2025-01-10", "100.00")
    seed(client, "Alpha Trading", "A-2", "2025-02-15", "300.00")
    seed(client, "Beta Logistics", "B-1", "2025-02-20", "200.00")

    res = client.get(
        "/invoices", params={"vendor": "alpha", "date_from": "2025-02-01", "date_to": "2025-02-28"}
    ).json()

    assert [i["invoice_number"] for i in res["items"]] == ["A-2"]


def test_get_invoice_by_id(client):
    seed(client, "Gamma", "G-1", "2025-05-05", "50.00")
    invoice_id = client.get("/invoices").json()["items"][0]["id"]

    assert client.get(f"/invoices/{invoice_id}").json()["vendor_name"] == "Gamma"


def test_validates_query_params(client):
    assert client.get("/invoices", params={"limit": 1000}).status_code == 422

from fastapi import FastAPI

from app.api import documents, health, invoices


def create_app() -> FastAPI:
    app = FastAPI(
        title="InvoiceAI Pro",
        version="0.1.0",
        description="Upload invoices, extract structured data asynchronously, query the results.",
    )
    app.include_router(health.router)
    app.include_router(documents.router)
    app.include_router(invoices.router)
    return app


app = create_app()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sky_leap.api.v1.endpoints import (
    admin,
    admin_contact,
    chat,
    contact,
    documents,
    owner,
    portfolio,
    health
)
from sky_leap.core.exceptions import StorageError


def _create_app() -> FastAPI:
    app = FastAPI()
    app.include_router(documents.router)
    app.include_router(chat.router)
    app.include_router(owner.router)
    app.include_router(portfolio.router)
    app.include_router(admin.router)
    app.include_router(contact.router)
    app.include_router(admin_contact.router)
    app.include_router(health.router)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "https://skyleap.in",  "https://www.skyleap.in"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "If-Match", "If-None-Match"],
        expose_headers=["ETag"],
    )

    @app.exception_handler(StorageError)
    async def storage_error_handler(request: Request, exc: StorageError) -> JSONResponse:
        return JSONResponse(status_code=502, content={"detail": "Could not store the file"})

    @app.get("/")
    async def root():
        return {"message": "Hello from Arun!"}

    return app


def create_dev_app() -> FastAPI:
    """Return the local application with the same authorization as production."""
    return _create_app()


app = _create_app()

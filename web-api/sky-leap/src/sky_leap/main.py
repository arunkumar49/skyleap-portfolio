from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sky_leap.api.v1.endpoints import admin, chat, documents, owner, portfolio
from sky_leap.core.exceptions import StorageError


def _create_app() -> FastAPI:
    app = FastAPI()
    app.include_router(documents.router)
    app.include_router(chat.router)
    app.include_router(owner.router)
    app.include_router(portfolio.router)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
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
        return {"message": "Hello Bigger Applications!"}

    return app


def create_dev_app() -> FastAPI:
    """Local preview only, until the admin routes have owner authorization."""
    dev_app = _create_app()
    dev_app.include_router(admin.router)
    return dev_app


app = _create_app()

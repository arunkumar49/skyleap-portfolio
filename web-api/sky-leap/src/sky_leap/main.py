from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sky_leap.api.v1.endpoints import chat, documents, owner, portfolio
from sky_leap.core.exceptions import StorageError

app = FastAPI()

app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(owner.router)
app.include_router(portfolio.router)


origins = [
    "http://localhost:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.exception_handler(StorageError)
async def storage_error_handler(request: Request, exc: StorageError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": "Could not store the file"})


@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}
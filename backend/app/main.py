"""AIIX RADAR — API (FastAPI)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .db import close_pool, tx
from .i18n import traduzir_erros_validacao
from .routers import admin, agent, auth, companies, dashboard, lists, meta


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    close_pool()


app = FastAPI(title="AIIX RADAR API", version="0.1.0", lifespan=lifespan,
              description="Plataforma de Inteligência Comercial B2B — do Grupo GDS",
              docs_url="/docs" if settings.is_dev else None, redoc_url=None)

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.exception_handler(RequestValidationError)
async def validation_pt(request: Request, exc: RequestValidationError):
    """Erros de validação (422) em português, no mesmo formato de lista que o FastAPI usa."""
    return JSONResponse(status_code=422, content={"detail": traduzir_erros_validacao(exc.errors())})


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    import logging
    logging.getLogger("aiix").exception("Erro não tratado em %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Erro interno. A equipe foi notificada pelos logs."})


for r in (agent.router, auth.router, companies.router, lists.router, meta.router, dashboard.router, admin.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health")
def health():
    with tx() as c:
        c.execute("SELECT 1")
    return {"status": "ok"}

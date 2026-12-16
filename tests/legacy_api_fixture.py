"""Historical synthetic handler assertions, NOT security or deployment evidence.

Only tests reconstruct old routes. The application module exposes no callable
legacy app. No original background lifespan or hospital jobs are retained.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pathlib import Path
from src.clinloop_engine import api as _api
_secure_app=_api.app
_legacy_path=Path(__file__).with_name('legacy_api_handlers.py')
# Frozen repository source only; no uploaded/caller code is executed.
exec(compile(_legacy_path.read_text(),str(_legacy_path),'exec'),_api.__dict__)
_legacy_regression_spec=_api._legacy_regression_spec
_api.app=_secure_app
@asynccontextmanager
async def lifespan(app):
    from src.clinloop_engine import demo
    from src.clinloop_engine.loop_store import LoopStore
    if demo.enabled():
        demo.disconnect_hospital()
        demo.seed(LoopStore(":memory:"))
    yield
routes,handlers,middleware=_legacy_regression_spec
app=FastAPI(routes=list(routes),exception_handlers=dict(handlers),middleware=list(middleware),lifespan=lifespan,openapi_url=None,docs_url=None,redoc_url=None)

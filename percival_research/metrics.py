"""Métricas: log_query_safe + endpoint /metrics.

A classe `Metrics` em si vive em `utils.py` (histórico); este módulo
exporta a função utilitária `log_query_safe` e o endpoint HTTP.
"""

from fastapi.responses import JSONResponse
from loguru import logger

from percival_research.app import mcp
from percival_research.app import metrics as _global_metrics


def log_query_safe(operation: str, query: str, cid: str) -> None:
    """Log only metadata: queries may contain credentials or private data."""
    logger.info(f"[{cid}] {operation} starting")


@mcp.custom_route("/metrics", methods=["GET"])
async def metrics_endpoint(request):
    return JSONResponse(_global_metrics.snapshot())

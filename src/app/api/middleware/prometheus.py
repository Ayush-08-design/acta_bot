import logging
import time

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.routing import Match

from src.app.observability.metrics import (
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_IN_PROGRESS,
    HTTP_REQUESTS_TOTAL,
)

logger = logging.getLogger(__name__)


def get_route_path(request: Request) -> str:
    route = request.scope.get("route")
    if route and hasattr(route, "path"):
        return route.path
    for r in request.app.routes:
        match, _ = r.matches(request.scope)
        if match == Match.FULL and hasattr(r, "path"):
            return r.path
    return "unmatched"


# HTTP Metrics Middleware
class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/metrics", "/health"):
            return await call_next(request)

        method = request.method
        handler = get_route_path(request)

        HTTP_REQUESTS_IN_PROGRESS.labels(method=method, handler=handler).inc()
        start_time = time.perf_counter()
        status_code = 500

        try:
            response: Response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception:
            logger.exception("Unhandled error during request %s %s", method, handler)
            raise  # Re-raise so FastAPI exception handlers still return a 500 response
        finally:
            latency = time.perf_counter() - start_time
            HTTP_REQUESTS_IN_PROGRESS.labels(method=method, handler=handler).dec()
            HTTP_REQUESTS_TOTAL.labels(
                method=method, handler=handler, status_code=status_code
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=method, handler=handler
            ).observe(latency)

"""Request logging middleware."""

import time
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import get_logger

logger = get_logger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log all incoming requests and their processing time."""

    async def dispatch(self, request: Request, call_next):
        """Log request details and timing."""
        request_id = str(uuid4())[:8]
        start_time = time.time()

        # Log incoming request
        logger.info(
            f"[{request_id}] {request.method} {request.url.path} - Started"
        )

        response = await call_next(request)

        # Log completion
        duration = time.time() - start_time
        logger.info(
            f"[{request_id}] {request.method} {request.url.path} - "
            f"Completed {response.status_code} in {duration:.3f}s"
        )

        response.headers["X-Request-ID"] = request_id
        return response

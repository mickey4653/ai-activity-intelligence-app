"""Application middleware: logging and error handling."""

import time
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log all requests with timing and correlation IDs."""

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid4())[:8]
        start_time = time.time()

        try:
            response = await call_next(request)
            duration = (time.time() - start_time) * 1000

            # Log request (skip health checks to reduce noise)
            if "/health" not in request.url.path:
                print(
                    f"[{request_id}] {request.method} {request.url.path} "
                    f"→ {response.status_code} ({duration:.0f}ms)"
                )

            response.headers["X-Request-ID"] = request_id
            return response

        except Exception as exc:
            duration = (time.time() - start_time) * 1000
            print(
                f"[{request_id}] {request.method} {request.url.path} "
                f"→ 500 ERROR ({duration:.0f}ms): {str(exc)}"
            )
            return JSONResponse(
                status_code=500,
                content={
                    "detail": "Internal server error",
                    "request_id": request_id,
                },
                headers={"X-Request-ID": request_id},
            )

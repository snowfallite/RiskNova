import asyncio

from backend.app.core.logging import get_logger

logger = get_logger(__name__)

RETRY_EXCEPTIONS = (Exception,)
MAX_RETRIES = 3


class TInvestError(Exception):
    pass


class TInvestConnectionError(TInvestError):
    pass


class TInvestAuthError(TInvestError):
    pass


class TInvestRateLimitError(TInvestError):
    pass


async def with_retry(coro_func, *args, **kwargs):
    for attempt in range(MAX_RETRIES):
        try:
            return await coro_func(*args, **kwargs)
        except Exception as e:
            err_name = type(e).__name__
            if "RateLimitError" in err_name:
                wait = 2 ** attempt
                logger.warning("rate_limit_hit", attempt=attempt, wait=wait)
                await asyncio.sleep(wait)
            elif "UnauthenticatedError" in err_name:
                raise TInvestAuthError(str(e))
            elif "AioRequestError" in err_name:
                if attempt == MAX_RETRIES - 1:
                    raise TInvestConnectionError(str(e))
                await asyncio.sleep(1)
            else:
                raise
    raise TInvestError("Max retries exceeded")

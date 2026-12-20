"""Background sweeps. Without them confirmations never expire and unacknowledged commands stay `dispatched` forever."""

import asyncio
import logging

from backend_engine_python.modules.commands.service import CommandService

log = logging.getLogger(__name__)


async def run_maintenance(service: CommandService, *, interval: float, ack_timeout: int) -> None:
    """Runs until cancelled. One failed sweep (DB or broker hiccup) never stops the loop."""
    while True:
        try:
            expired = await service.expire_confirmations()
            timed_out = await service.timeout_dispatched(ack_timeout)
            redelivered = await service.redeliver_approved(min_age_seconds=max(interval * 2, 10.0))
            if expired or timed_out or redelivered:
                log.info("maintenance: expired=%d timed_out=%d redelivered=%d", expired, timed_out, redelivered)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("maintenance sweep failed")
        await asyncio.sleep(interval)

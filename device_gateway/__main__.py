"""Run: GATEWAY_API_TOKEN=ss_... python -m device_gateway"""

import asyncio
import logging
import signal
import ssl

import aiomqtt
import httpx

from device_gateway.ack_store import SQLiteAckStore
from device_gateway.backend import BackendClient
from device_gateway.config import GatewayConfig
from device_gateway.handler import GatewayHandler

log = logging.getLogger("device_gateway")


async def serve(handler: GatewayHandler, cfg: GatewayConfig, *, identifier: str = "smart-space-gateway") -> None:
    """MQTT loop: reconnects forever with capped exponential backoff."""
    delay = 1.0
    while True:
        try:
            async with aiomqtt.Client(
                hostname=cfg.mqtt_host,
                port=cfg.mqtt_port,
                username=cfg.mqtt_username,
                password=cfg.mqtt_password,
                tls_context=ssl.create_default_context() if cfg.mqtt_tls else None,
                keepalive=cfg.mqtt_keepalive,
                identifier=identifier,
            ) as client:
                for sub in handler.subscriptions:
                    await client.subscribe(sub, qos=1)
                log.info("connected to %s:%s, listening on %s", cfg.mqtt_host, cfg.mqtt_port, handler.subscriptions)
                delay = 1.0
                async for message in client.messages:
                    await handler.handle(str(message.topic), bytes(message.payload))  # type: ignore[arg-type]
        except aiomqtt.MqttError as exc:
            log.warning("MQTT connection lost (%s); retrying in %.0fs", exc, delay)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30.0)


async def retry_pending_acks(handler: GatewayHandler, *, interval: float = 5.0) -> None:
    """Retry persisted ACKs independently from the MQTT receive loop."""
    while True:
        try:
            await handler.flush_pending_acks()
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("failed to replay pending device ACKs")
        await asyncio.sleep(interval)


async def run(cfg: GatewayConfig) -> None:
    async with httpx.AsyncClient(
        base_url=cfg.api_url,
        headers={"Authorization": f"Bearer {cfg.api_token}"},
        timeout=httpx.Timeout(5.0, connect=3.0),
    ) as http:
        store = SQLiteAckStore(cfg.ack_store_path)
        handler = GatewayHandler(
            BackendClient(http),
            topic_prefix=cfg.topic_prefix,
            heartbeat_seconds=cfg.heartbeat_seconds,
            ack_store=store,
        )
        retry_task = asyncio.create_task(retry_pending_acks(handler))
        try:
            await serve(handler, cfg)
        finally:
            retry_task.cancel()
            try:
                await retry_task
            except asyncio.CancelledError:
                pass
            store.close()


async def _main(cfg: GatewayConfig) -> None:
    """Run until SIGTERM/SIGINT (docker stop) and shut down cleanly."""
    task = asyncio.create_task(run(cfg))
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, task.cancel)
        except NotImplementedError:
            pass
    try:
        await task
    except asyncio.CancelledError:
        log.info("stopped")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        asyncio.run(_main(GatewayConfig.from_env()))
    except KeyboardInterrupt:
        log.info("stopped")


if __name__ == "__main__":
    main()

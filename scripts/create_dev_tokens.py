"""Create development API tokens and write them to the shared Docker volume."""

import asyncio
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select

from backend_engine_python.shared.auth.tokens import ApiTokenEntity, generate_token, hash_token
from backend_engine_python.shared.config import Settings
from backend_engine_python.shared.storage.database import create_engine, create_session_factory


TOKEN_DIR = Path("/var/lib/smart-space/dev-tokens")


async def ensure_token(name: str, role: str, filename: str) -> str:
    path = TOKEN_DIR / filename
    existing_raw = path.read_text(encoding="utf-8").strip() if path.exists() else ""

    engine = create_engine(Settings.from_env())
    try:
        factory = create_session_factory(engine)
        async with factory() as session:
            async with session.begin():
                if existing_raw:
                    row = await session.scalar(
                        select(ApiTokenEntity).where(ApiTokenEntity.token_hash == hash_token(existing_raw))
                    )
                    if (
                        row is not None
                        and row.role == role
                        and row.revoked_at is None
                        and (row.expires_at is None or row.expires_at > datetime.now(timezone.utc))
                    ):
                        return existing_raw

                raw, token_hash = generate_token()
                session.add(ApiTokenEntity(name=name, token_hash=token_hash, role=role))
                path.write_text(raw, encoding="utf-8")
                return raw
    finally:
        await engine.dispose()


async def main() -> None:
    TOKEN_DIR.mkdir(parents=True, exist_ok=True)
    gateway = await ensure_token("docker-gateway", "gateway", "gateway.token")
    admin = await ensure_token("docker-admin", "admin", "admin.token")
    print("Development tokens ready:")
    print(f"Gateway token: {gateway}")
    print(f"Admin token:   {admin}")


if __name__ == "__main__":
    asyncio.run(main())

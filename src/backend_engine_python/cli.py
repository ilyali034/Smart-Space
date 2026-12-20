"""Create an API token. The raw token is printed once; only its hash is stored.

    smart-space-token --name admin --role admin [--days 365]
"""

import argparse
import asyncio
from datetime import datetime, timedelta, timezone

from backend_engine_python.shared.auth.principal import Role
from backend_engine_python.shared.auth.tokens import ApiTokenEntity, generate_token
from backend_engine_python.shared.config import Settings
from backend_engine_python.shared.storage.database import create_engine, create_session_factory


async def _create(name: str, role: str, days: int | None) -> str:
    raw, token_hash = generate_token()
    expires = datetime.now(timezone.utc) + timedelta(days=days) if days else None
    engine = create_engine(Settings.from_env())
    try:
        factory = create_session_factory(engine)
        async with factory() as session, session.begin():
            session.add(ApiTokenEntity(name=name, token_hash=token_hash, role=role, expires_at=expires))
    finally:
        await engine.dispose()
    return raw


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True)
    parser.add_argument("--role", required=True, choices=[r.value for r in Role])
    parser.add_argument("--days", type=int, default=None, help="lifetime; omit for no expiry")
    args = parser.parse_args()
    print(f"token (shown once): {asyncio.run(_create(args.name, args.role, args.days))}")


if __name__ == "__main__":
    main()

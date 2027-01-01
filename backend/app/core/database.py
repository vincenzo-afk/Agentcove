from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator
from contextvars import ContextVar
from typing import Any
from urllib.parse import unquote, urlparse

from redis.asyncio import Redis
from redis.asyncio.cluster import RedisCluster
from redis.cluster import ClusterNode
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

class NoRedis(ConnectionError):
    """This server was set up without Redis. Whoever asks for it does without, as when Redis is down."""


def engine_options(url: str, serverless: bool) -> dict[str, Any]:
    """How to connect. A pooler in front of the database gives each transaction another connection, so nothing may be prepared under a fixed name."""
    if not serverless and "-pooler." not in url:
        return {"pool_size": 20, "max_overflow": 10}
    connect: dict[str, Any] = {"statement_cache_size": 0, "prepared_statement_cache_size": 0, "prepared_statement_name_func": lambda: f"__fyndagent_{uuid.uuid4().hex}__"}
    if "-pooler." in url:
        return {"pool_size": 3, "max_overflow": 4, "pool_pre_ping": True, "pool_recycle": 240, "connect_args": connect}  # the process may have slept in between
    # Every copy of the server takes from the few connections the database has (20 on Aiven's free plan). A copy that was put
    # to sleep cannot give its own back, so the database takes them.
    connect["server_settings"] = {"idle_session_timeout": "60000"}
    return {"pool_size": 4, "max_overflow": 1, "pool_timeout": 15, "pool_pre_ping": True, "pool_recycle": 50, "connect_args": connect}


_engine = None
_session_factory = None
_engine_behind = None
_factory_behind = None
# Set for work that nobody waits for. It may hold a connection for minutes while it reads the web, so it has its own two
# and can never take the last one from a visitor.
BEHIND: ContextVar[bool] = ContextVar("behind", default=False)
_redis_client: Redis | RedisCluster | None = None


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            echo=False,
            **engine_options(settings.database_url, settings.serverless),
        )
    return _engine


def get_session_factory():
    global _session_factory, _engine_behind, _factory_behind
    settings = get_settings()
    if BEHIND.get() and settings.serverless:
        if _factory_behind is None:
            few = {**engine_options(settings.database_url, True), "pool_size": 1, "max_overflow": 1, "pool_timeout": 120}
            _engine_behind = create_async_engine(settings.database_url, echo=False, **few)
            _factory_behind = async_sessionmaker(_engine_behind, class_=AsyncSession, expire_on_commit=False)
        return _factory_behind
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_redis() -> Redis | RedisCluster:
    global _redis_client
    if _redis_client is None:
        settings = get_settings()
        cluster_urls = [url.strip() for url in settings.redis_cluster_urls.split(",") if url.strip()]
        if cluster_urls:
            nodes = []
            cluster_options = {}
            for url in cluster_urls:
                parsed = urlparse(url)
                if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
                    raise ValueError("Invalid Redis Cluster startup URL; expected redis:// or rediss://host:port")
                nodes.append(ClusterNode(parsed.hostname, parsed.port or 6379))
                if not cluster_options:
                    cluster_options = {
                        "ssl": parsed.scheme == "rediss",
                        "username": unquote(parsed.username) if parsed.username else None,
                        "password": unquote(parsed.password) if parsed.password else None,
                    }
            _redis_client = RedisCluster(
                startup_nodes=nodes,
                decode_responses=True,
                require_full_coverage=False,
                **cluster_options,
            )
        elif not settings.redis_url:
            raise NoRedis("no Redis is configured")
        else:
            _redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


async def close_connections():
    global _engine, _session_factory, _engine_behind, _factory_behind, _redis_client
    if _engine_behind:
        await _engine_behind.dispose()
        _engine_behind = _factory_behind = None
    if _engine:
        await _engine.dispose()
        _engine = _session_factory = None  # the factory holds on to its engine
    if _redis_client:
        await _redis_client.close()
        _redis_client = None

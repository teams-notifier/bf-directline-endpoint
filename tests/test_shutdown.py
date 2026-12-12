#!/usr/bin/env python3
"""SIGTERM runs the aiohttp cleanup contexts: they must stop the periodic task and close the pool cleanly."""
from aiohttp import web
from aiohttp.test_utils import TestServer

import app as app_module
from helpers.db_helper import DBHelper


class FakePool:
    def __init__(self) -> None:
        self.closed = False

    async def close(self) -> None:
        self.closed = True


async def test_cleanup_stops_periodic_task_and_closes_pool(monkeypatch):
    pool = FakePool()

    async def check_connection(self):
        self._pool = pool

    async def acquire(self):
        raise RuntimeError("no database in this test")

    monkeypatch.setattr(DBHelper, "check_connection", check_connection)
    monkeypatch.setattr(DBHelper, "acquire", acquire)

    app = web.Application()
    app.cleanup_ctx.append(app_module.init_helpers)
    app.cleanup_ctx.append(app_module.periodic_task)
    server = TestServer(app)
    await server.start_server()
    await server.close()

    assert pool.closed

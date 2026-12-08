#!/usr/bin/env python3
"""The public /api/messages route inflates request bodies before any authentication.

A compressed body must be refused without exhausting memory (CVE-2025-69223) or the
event loop (CVE-2026-128131).
"""
import gzip
import time
import tracemalloc
import zlib

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient
from aiohttp.test_utils import TestServer

import app as app_module

ENCODINGS = {
    "gzip": lambda data: gzip.compress(data, compresslevel=9),
    "deflate": lambda data: zlib.compress(data, 9),
}


@pytest.fixture
async def client():
    # app.APP's middlewares and body limit, without its DB-bound startup hooks: the body is
    # decompressed before any authentication, so the DoS needs nothing else.
    app = web.Application(
        middlewares=app_module.APP.middlewares, client_max_size=app_module.APP._client_max_size
    )
    app.router.add_post("/api/messages", app_module.messages)
    async with TestClient(TestServer(app)) as client:
        yield client


async def post(client, body: bytes, encoding: str):
    return await client.post(
        "/api/messages",
        data=body,
        headers={"Content-Type": "application/json", "Content-Encoding": encoding},
    )


@pytest.mark.parametrize("encoding", ENCODINGS)
async def test_compression_bomb_is_rejected_without_inflating_it(client, encoding):
    # CVE-2025-69223: 256 MiB of zeros compresses to ~250 KiB.
    body = ENCODINGS[encoding](b"0" * (256 * 1024 * 1024))
    tracemalloc.start()
    try:
        resp = await post(client, body, encoding)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert resp.status == 413
    assert peak < 32 * 1024 * 1024, f"peak {peak / 2**20:.0f} MiB while decompressing"


@pytest.mark.parametrize("encoding", ENCODINGS)
async def test_concatenated_empty_members_are_cut_short(client, encoding):
    # CVE-2026-128131: empty members inflate to nothing, so client_max_size never trips;
    # 3.13.3 to 3.14.3 burn seconds of event loop on a few MiB of them.
    body = ENCODINGS[encoding](b"") * 1_000_000
    start = time.monotonic()
    try:
        resp = await post(client, body, encoding)
        # botbuilder's error middleware turns aiohttp's decoding error into a 500.
        assert resp.status >= 400
    except aiohttp.ClientError:
        pass  # the server dropped the connection mid-upload: rejected, as wanted
    elapsed = time.monotonic() - start
    assert elapsed < 1, f"{elapsed:.1f}s to process {len(body) / 2**20:.0f} MiB"

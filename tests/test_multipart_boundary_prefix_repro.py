"""
Regression test: BodyPartReader._read_chunk_from_stream() must verify that a
candidate boundary match (b"\r\n" + self._boundary) is actually terminated
as a valid RFC 2046 boundary delimiter (followed by optional LWSP + CRLF/LF,
closing "--", or EOF) rather than merely sharing a prefix with body content
such as b"--a-bx" or a nested boundary b"--a-b-nested".
"""
from __future__ import annotations

import asyncio
from unittest import mock

import pytest

from aiohttp import MultipartReader, StreamReader
from aiohttp.base_protocol import BaseProtocol


@pytest.mark.parametrize(
    "body_bytes",
    [
        b"--a-bx",
        b"prefix\r\n--a-bx\r\nsuffix",
        b"prefix\r\n--a-b-nested\r\nhello\r\n--a-b-nested--",
        b"--a-b--not-close",
    ],
)
@pytest.mark.parametrize("feed_step", [1, 3, 1024])
def test_multipart_body_containing_boundary_prefix(body_bytes: bytes, feed_step: int) -> None:
    boundary = "a-b"
    wire = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="p0"\r\n\r\n'
    ).encode() + body_bytes + f"\r\n--{boundary}--\r\n".encode()

    async def run() -> list[bytes]:
        loop = asyncio.get_running_loop()
        proto = BaseProtocol(loop)
        proto.transport = mock.Mock()
        sr = StreamReader(proto, limit=65536, loop=loop)

        async def feeder() -> None:
            for i in range(0, len(wire), feed_step):
                sr.feed_data(wire[i : i + feed_step])
                await asyncio.sleep(0)
            sr.feed_eof()

        ft = asyncio.create_task(feeder())
        reader = MultipartReader(
            {"Content-Type": f"multipart/form-data; boundary={boundary}"}, sr
        )
        parts: list[bytes] = []
        while True:
            part = await reader.next()
            if part is None:
                break
            parts.append(await part.read())
        await ft
        return parts

    assert asyncio.run(run()) == [body_bytes]

import asyncio

import grpc
import pytest
from fastapi import HTTPException
from marketplace import fetch_recommendations


class FakeErrorStub:
    def __init__(self, code, details):
        self._code = code
        self._details = details

    async def Recommend(self, request, timeout=None):
        raise grpc.aio.AioRpcError(
            code=self._code,
            initial_metadata=grpc.aio.Metadata(),
            trailing_metadata=grpc.aio.Metadata(),
            details=self._details,
        )


def test_fetch_recommendations_invalid_argument_returns_400():
    stub = FakeErrorStub(grpc.StatusCode.INVALID_ARGUMENT, "max_results must be positive")
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(fetch_recommendations(stub, user_id=1, category="mystery", max_results=0))
    assert exc_info.value.status_code == 400


def test_fetch_recommendations_unavailable_returns_503():
    stub = FakeErrorStub(grpc.StatusCode.UNAVAILABLE, "connection refused")
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(fetch_recommendations(stub, user_id=1, category="mystery", max_results=3))
    assert exc_info.value.status_code == 503

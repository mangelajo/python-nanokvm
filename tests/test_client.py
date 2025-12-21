from unittest.mock import AsyncMock

from aiohttp import ClientSession
from aioresponses import aioresponses

from nanokvm.client import NanoKVMApiError, NanoKVMClient
from nanokvm.models import ApiResponseCode


async def test_client() -> None:
    """Test the NanoKVMClient."""
    async with ClientSession() as session:
        client = NanoKVMClient("http://localhost:8888/api/", session)
        assert client is not None


async def test_get_images_success() -> None:
    """Test get_images with a successful response."""
    async with ClientSession() as session:
        client = NanoKVMClient(
            "http://localhost:8888/api/", session, token="test-token"
        )

        with aioresponses() as m:
            m.get(
                "http://localhost:8888/api/storage/image",
                payload={
                    "code": 0,
                    "msg": "success",
                    "data": {
                        "files": [
                            "/data/alpine-standard-3.23.2-x86_64.iso",
                            "/data/cs10-js.iso",
                        ]
                    },
                },
            )

            response = await client.get_images()

            assert response is not None
            assert len(response.files) == 2
            assert "/data/alpine-standard-3.23.2-x86_64.iso" in response.files
            assert "/data/cs10-js.iso" in response.files


async def test_get_images_empty() -> None:
    """Test get_images with an empty list."""
    async with ClientSession() as session:
        client = NanoKVMClient(
            "http://localhost:8888/api/", session, token="test-token"
        )

        with aioresponses() as m:
            m.get(
                "http://localhost:8888/api/storage/image",
                payload={"code": 0, "msg": "success", "data": {"files": []}},
            )

            response = await client.get_images()

            assert response is not None
            assert len(response.files) == 0


async def test_get_images_api_error() -> None:
    """Test get_images with an API error response."""
    async with ClientSession() as session:
        client = NanoKVMClient(
            "http://localhost:8888/api/", session, token="test-token"
        )

        with aioresponses() as m:
            m.get(
                "http://localhost:8888/api/storage/image",
                payload={"code": -1, "msg": "failed to list images", "data": None},
            )

            try:
                await client.get_images()
                raise AssertionError("Expected NanoKVMApiError to be raised")
            except NanoKVMApiError as e:
                assert e.code == ApiResponseCode.FAILURE
                assert "failed to list images" in e.msg

async def test_client_context_manager_with_session() -> None:
    """Test the NanoKVMClient as async context manager with provided session."""
    async with ClientSession() as session:
        async with NanoKVMClient(
            "http://localhost:8888/api/", session, token="test-token"
        ) as client:
            assert client is not None
            assert client.session is session
            # Mock WebSocket to test cleanup
            mock_ws = AsyncMock()
            mock_ws.closed = False
            client._ws = mock_ws

        # After exiting context, WebSocket should be closed
        mock_ws.close.assert_called_once()
        # Session should not be closed (we don't own it)
        assert not session.closed


async def test_client_context_manager_without_session() -> None:
    """Test the NanoKVMClient creates and manages session automatically."""
    async with NanoKVMClient(
        "http://localhost:8888/api/", token="test-token"
    ) as client:
        assert client is not None
        assert client.session is not None
        assert isinstance(client.session, ClientSession)
        session = client.session
        # Mock WebSocket to test cleanup
        mock_ws = AsyncMock()
        mock_ws.closed = False
        client._ws = mock_ws

    # After exiting context, both WebSocket and session should be closed
    mock_ws.close.assert_called_once()
    assert session.closed


async def test_client_without_context_manager_requires_session() -> None:
    """Test that using client without context manager requires explicit session."""
    # This should work with explicit session (backward compatible)
    async with ClientSession() as session:
        client = NanoKVMClient("http://localhost:8888/api/", session)
        assert client is not None
        assert client.session is session

    # Using without session and without context manager should fail on first use
    client_no_session = NanoKVMClient("http://localhost:8888/api/")
    assert client_no_session.session is None

    # Should raise RuntimeError when trying to make a request
    try:
        await client_no_session.get_info()
        raise AssertionError("Expected RuntimeError")
    except RuntimeError as e:
        assert "context manager" in str(e)

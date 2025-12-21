from unittest.mock import AsyncMock

from aiohttp import ClientSession
from aioresponses import aioresponses

from nanokvm.client import NanoKVMApiError, NanoKVMClient
from nanokvm.models import ApiResponseCode


async def test_get_images_success() -> None:
    """Test get_images with a successful response."""
    async with NanoKVMClient(
        "http://localhost:8888/api/", token="test-token"
    ) as client:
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
    async with NanoKVMClient(
        "http://localhost:8888/api/", token="test-token"
    ) as client:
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
    async with NanoKVMClient(
        "http://localhost:8888/api/", token="test-token"
    ) as client:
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


async def test_client_context_manager() -> None:
    """Test the NanoKVMClient as async context manager."""
    async with NanoKVMClient(
        "http://localhost:8888/api/", token="test-token"
    ) as client:
        assert client is not None
        assert client._session is not None
        assert isinstance(client._session, ClientSession)
        session = client._session
        # Mock WebSocket to test cleanup
        mock_ws = AsyncMock()
        mock_ws.closed = False
        client._ws = mock_ws

    # After exiting context, both WebSocket and session should be closed
    mock_ws.close.assert_called_once()
    assert session.closed


async def test_client_without_context_manager_fails() -> None:
    """Test that using client without context manager raises an assertion error."""
    client = NanoKVMClient("http://localhost:8888/api/")
    assert client._session is None

    # Should raise AssertionError when trying to make a request without context manager
    error_raised = False
    try:
        await client.get_info()
    except AssertionError as e:
        error_raised = True
        assert "context manager" in str(e)

    assert error_raised, "Expected AssertionError to be raised"

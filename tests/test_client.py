from unittest.mock import AsyncMock

from aiohttp import ClientSession

from nanokvm.client import NanoKVMClient


async def test_client() -> None:
    """Test the NanoKVMClient."""
    async with ClientSession() as session:
        client = NanoKVMClient("http://localhost:8888/api/", session)
        assert client is not None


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

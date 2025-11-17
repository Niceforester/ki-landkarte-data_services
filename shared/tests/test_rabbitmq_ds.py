import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from aiormq import AMQPConnectionError

from shared.services.rabbitmq_ds import publish_message, run_worker_loop


@pytest.mark.asyncio
async def test_publish_message() -> None:
    """
    Test that `publish_message` declares the queue and publishes the message
    using the provided Mock-channel.
    """
    channel = AsyncMock()
    queue_name = "test_queue"
    message = "hello world"

    await publish_message(channel, queue_name, message)

    channel.declare_queue.assert_awaited_with(queue_name, durable=True)
    channel.default_exchange.publish.assert_awaited()


@pytest.mark.asyncio
async def test_run_worker_loop_handles_connection_errors() -> None:
    """
    Test that `run_worker_loop` handles AMQPConnectionError gracefully.

    Patches `get_channel` to raise AMQPConnectionError on the first call.
    Verifies that the exception is caught and the loop does not crash.
    """
    with patch(
        "shared.services.rabbitmq_ds.get_channel",
        side_effect=AMQPConnectionError("conn error"),
    ) as mock_get_channel:
        # run_worker_loop should catch this and sleep instead of crashing
        task = asyncio.create_task(
            run_worker_loop(
                "input", "output", AsyncMock(return_value="processed"), max_iterations=1
            )
        )
        await asyncio.sleep(0.1)  # allow run_worker_loop to hit the exception
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert mock_get_channel.called

import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from shared.rabbitmq.rabbitmq_ds import run_worker_loop, publish_message
from aiormq import AMQPConnectionError


@pytest.mark.asyncio
async def test_publish_message():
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
async def test_run_worker_loop_handles_connection_errors():
    """
    Test that `run_worker_loop` handles AMQPConnectionError gracefully.

    Patches `get_channel` to raise AMQPConnectionError on the first call.
    Verifies that the exception is caught and the loop does not crash.
    """
    with patch(
        "shared.rabbitmq.rabbitmq_ds.get_channel",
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

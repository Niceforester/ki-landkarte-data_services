import asyncio
import logging
import os
import sys
from typing import Any, Awaitable, Callable, cast

import aio_pika
from aio_pika import connect_robust
from aio_pika.abc import (
    AbstractRobustChannel,
    AbstractRobustConnection,
)
from aiormq import AMQPConnectionError, ChannelClosed
from tenacity import retry, stop_never, wait_fixed

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logger = logging.getLogger(__name__)

RABBITMQ_USERNAME = os.getenv("RABBITMQ_USERNAME", "guest")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_URL = f"amqp://{RABBITMQ_USERNAME}:{RABBITMQ_PASSWORD}@{RABBITMQ_HOST}/"
EXIT_AFTER_PUBLISH = os.getenv("EXIT_AFTER_PUBLISH", "")


@retry(wait=wait_fixed(5), stop=stop_never)
async def get_rabbitmq_connection(*_: Any) -> AbstractRobustConnection:
    """
    Establish and return a robust connection to RabbitMQ.

    :return: A robust aio_pika connection instance.
    """
    logging.info("Connecting to RabbitMQ...")
    return await connect_robust(RABBITMQ_URL)


async def get_channel() -> AbstractRobustChannel:
    """
    Establish and return a channel from a robust connection to RabbitMQ.
    Connect Close and Reconnect logging to the connection.

    :return: The channel from the robust aio_pika connection instance.
    """
    connection = await get_rabbitmq_connection()
    channel = await connection.channel()

    def _on_close(
        _conn: Any,
        exc: BaseException | None,
    ) -> None:
        logging.warning("RabbitMQ connection lost: %s", exc)

    def _on_reconnect(_conn: Any, *_: Any) -> None:
        logging.info("Reconnected to RabbitMQ")

    connection.close_callbacks.add(_on_close, weak=False)
    connection.reconnect_callbacks.add(_on_reconnect, weak=False)

    return cast(AbstractRobustChannel, channel)


async def run_worker_loop(
    input_queue: str,
    output_queue: str,
    process_fn: Callable[[str], Awaitable[str | None]],
    max_iterations: int | None = None,
) -> None:
    """
    Run a worker that continuously listens to a queue, processes a task, and publishes the result.

    :param input_queue: The name of the queue to consume a message from.
    :param output_queue: The name of the queue to publish to.
    :param process_fn: The Function that executes the data services logic.
    :type max_iterations: Number of maximum iterations before stopping (for testing).
    :return: None
    """
    iteration = 0

    try:
        channel = await get_channel()
        logging.info("Connected to RMQ")
        logging.info(f"Started listening on queue: {input_queue}")

        # Only accept one message at a time
        await channel.set_qos(prefetch_count=1)

        queue = await channel.declare_queue(input_queue, durable=True)
        async with queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    try:
                        decoded = message.body.decode()
                        logging.info(f"Received message from {input_queue}: {decoded}")

                        result = await process_fn(decoded)

                        if result is None:
                            logging.info(f"No message published to {output_queue}")
                            continue

                        await publish_message(channel, output_queue, result)
                        logging.info(
                            f"Processed and published message to {output_queue}."
                        )
                        if EXIT_AFTER_PUBLISH:
                            logging.info("Restarting after publish")
                            return None
                    except Exception as e:
                        logging.error(f"Failed to process task with error: {e}")
                        logging.info("Skipping message and ready for next one")
                        return None

                iteration += 1
                if max_iterations is not None and iteration >= max_iterations:
                    logging.warning("Reached max iterations: stopping consumer...")
                    return None
    except (ConnectionRefusedError, AMQPConnectionError, ChannelClosed) as e:
        logging.error(f"Connection error: {e}")
        await asyncio.sleep(2)
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        await asyncio.sleep(2)
        return None
    except asyncio.CancelledError:
        logging.error("Cancelled")
        return None


async def publish_message(
    channel: AbstractRobustChannel, queue_name: str, message: str
) -> None:
    """
    Publish a message to a RabbitMQ queue.

    :param channel: The name of the channel to publish to.
    :param queue_name: The name of the queue to publish to.
    :param message: The message to publish.
    :return: None
    """
    await channel.declare_queue(queue_name, durable=True)
    await channel.default_exchange.publish(
        aio_pika.Message(body=message.encode()),
        routing_key=queue_name,
    )
    logging.info(f"Published message to {queue_name}: {message}")

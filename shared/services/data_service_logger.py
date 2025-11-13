import logging


def setup_logger() -> None:
    """Configures the global logging settings.

    Sets the logging level to INFO and defines a simple log message format.

    Returns:
        None
    """
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

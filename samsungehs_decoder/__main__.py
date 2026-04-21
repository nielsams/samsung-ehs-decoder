"""Entry point for samsungehs_decoder."""

import logging
import os

from .mqtt_client import MQTTClient


def main() -> None:
    level = os.environ.get("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s %(levelname)-8s %(name)s  %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    client = MQTTClient()
    client.run()


if __name__ == "__main__":
    main()

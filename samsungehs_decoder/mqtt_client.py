"""MQTTClient: subscribes to raw frames and publishes decoded JSON."""

from __future__ import annotations

import json
import logging
import os
import signal
import sys
import threading
import time
from typing import Any

import paho.mqtt.client as mqtt

from .frame_buffer import FrameBuffer
from .frame_decoder import FrameDecoder
from .frame_parser import FrameParser

_LOGGER = logging.getLogger(__name__)

# Defaults
DEFAULT_MQTT_PORT = 1883
DEFAULT_TOPIC_RAW = "heatpump/raw"
DEFAULT_TOPIC_DECODED = "heatpump/decoded"
DEFAULT_MESSAGE_EXPIRY = 3600
DEFAULT_BROADCAST_INTERVAL = 10


class MQTTClient:
    """MQTT client that bridges raw NASA frames to decoded JSON."""

    def __init__(self) -> None:
        self._host = os.environ.get("MQTT_HOST", "localhost")
        self._port = int(os.environ.get("MQTT_PORT", str(DEFAULT_MQTT_PORT)))
        self._user = os.environ.get("MQTT_USER", "")
        self._password = os.environ.get("MQTT_PASSWORD", "")
        self._topic_raw = os.environ.get("MQTT_TOPIC_RAW", DEFAULT_TOPIC_RAW)
        self._topic_decoded = os.environ.get("MQTT_TOPIC_DECODED", DEFAULT_TOPIC_DECODED)
        self._message_expiry = int(os.environ.get("DECODED_MESSAGE_EXPIRY", str(DEFAULT_MESSAGE_EXPIRY)))
        self._broadcast_interval = float(os.environ.get("BROADCAST_INTERVAL", str(DEFAULT_BROADCAST_INTERVAL)))

        self._buffer = FrameBuffer()
        self._parser = FrameParser()
        self._decoder = FrameDecoder()
        self._client: mqtt.Client | None = None
        self._running = False

        # Throttle buffer: (source, frame_type) → latest decoded dict
        self._pending: dict[tuple[str, str], dict[str, Any]] = {}
        self._pending_lock = threading.Lock()

    def _on_connect(self, client: mqtt.Client, userdata: object, flags: mqtt.ConnectFlags, rc: mqtt.ReasonCode, properties: mqtt.Properties | None = None) -> None:
        if rc == 0:
            _LOGGER.info("Connected to MQTT broker at %s:%d", self._host, self._port)
            client.subscribe(self._topic_raw)
            _LOGGER.info("Subscribed to %s", self._topic_raw)
        else:
            _LOGGER.error("MQTT connection failed: %s", rc)

    def _on_disconnect(self, client: mqtt.Client, userdata: object, flags: mqtt.DisconnectFlags, rc: mqtt.ReasonCode, properties: mqtt.Properties | None = None) -> None:
        _LOGGER.warning("Disconnected from MQTT broker (rc=%s), will auto-reconnect", rc)

    def _on_message(self, client: mqtt.Client, userdata: object, msg: mqtt.MQTTMessage) -> None:
        try:
            payload = msg.payload
            _LOGGER.debug(
                "Received message on %s (%d bytes, first 40: %s)",
                msg.topic, len(payload), payload[:40],
            )
            packets = self._buffer.add(payload)
            _LOGGER.debug("Extracted %d packet(s) from buffer", len(packets))
            for raw_packet in packets:
                parsed = self._parser.parse(raw_packet)
                if parsed is None:
                    _LOGGER.debug("Parser rejected packet (%d bytes)", len(raw_packet))
                    continue
                decoded = self._decoder.decode(parsed)
                if decoded is None:
                    _LOGGER.debug(
                        "Decoder returned nothing for packet from %s (%d messages, IDs: %s)",
                        parsed.source, len(parsed.messages),
                        [hex(m.message_id) for m in parsed.messages],
                    )
                    continue

                if self._broadcast_interval <= 0:
                    self._publish(client, decoded)
                else:
                    key = (decoded["source"], decoded["frame_type"])
                    with self._pending_lock:
                        self._pending[key] = decoded
        except Exception:
            _LOGGER.exception("Error processing MQTT message")

    def _publish(self, client: mqtt.Client, decoded: dict[str, Any]) -> None:
        payload_json = json.dumps(decoded, separators=(",", ":"))
        props = mqtt.Properties(mqtt.PacketTypes.PUBLISH)
        props.MessageExpiryInterval = self._message_expiry
        client.publish(
            self._topic_decoded,
            payload=payload_json,
            retain=True,
            properties=props,
        )
        _LOGGER.debug("Published %s frame for device %s", decoded["frame_type"], decoded["source"])

    def _flush(self, client: mqtt.Client) -> None:
        """Publish all buffered messages and clear the pending buffer."""
        with self._pending_lock:
            batch = dict(self._pending)
            self._pending.clear()
        for decoded in batch.values():
            self._publish(client, decoded)

    def run(self) -> None:
        """Start the MQTT client loop (blocking)."""
        self._running = True

        def _shutdown(signum: int, frame: object) -> None:
            _LOGGER.info("Received signal %d, shutting down", signum)
            self._running = False

        signal.signal(signal.SIGTERM, _shutdown)
        signal.signal(signal.SIGINT, _shutdown)

        self._client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            protocol=mqtt.MQTTv5,
        )
        if self._user:
            self._client.username_pw_set(self._user, self._password)
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message
        self._client.reconnect_delay_set(min_delay=1, max_delay=30)

        _LOGGER.info(
            "Connecting to MQTT broker at %s:%d (broadcast interval: %gs)",
            self._host, self._port, self._broadcast_interval,
        )
        while self._running:
            try:
                self._client.connect(self._host, self._port)
                self._client.loop_start()
                while self._running:
                    time.sleep(self._broadcast_interval if self._broadcast_interval > 0 else 1)
                    if self._running:
                        self._flush(self._client)
                self._flush(self._client)  # final flush
                self._client.loop_stop()
                self._client.disconnect()
            except OSError as exc:
                if not self._running:
                    break
                _LOGGER.error("MQTT connection error: %s — retrying in 5s", exc)
                time.sleep(5)
            except KeyboardInterrupt:
                break

        _LOGGER.info("MQTT client stopped")
        sys.exit(0)

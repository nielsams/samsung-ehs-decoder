# Samsung EHS Decoder

Lightweight, standalone Python service that decodes Samsung EHS heat pump RS485 frames from MQTT and republishes them as structured JSON. Runs as a Docker container.

## How It Works

```
MQTT (raw topic) → FrameBuffer → FrameParser → FrameDecoder → MQTT (decoded topic)
```

The service subscribes to an MQTT topic carrying raw NASA protocol frames (binary or hex-encoded) from a Samsung EHS heat pump's RS485 bus. It reassembles, validates, and decodes the frames into human-readable JSON, then publishes the result on a separate MQTT topic.

## Quick Start

```bash
# Clone and configure
git clone https://github.com/nielsams/samsung-ehs-decoder.git
cd samsung-ehs-decoder
# Edit docker-compose.yml with your MQTT broker details

# Run
docker compose up -d
```

## Configuration

All settings are environment variables — no config files needed.

| Variable | Default | Description |
|---|---|---|
| `MQTT_HOST` | `localhost` | MQTT broker hostname or IP |
| `MQTT_PORT` | `1883` | MQTT broker port |
| `MQTT_USER` | *(empty)* | MQTT username (omit if no auth) |
| `MQTT_PASSWORD` | *(empty)* | MQTT password |
| `MQTT_TOPIC_RAW` | `heatpump/raw` | Topic to subscribe for raw frames |
| `MQTT_TOPIC_DECODED` | `heatpump/decoded` | Topic to publish decoded JSON |
| `BROADCAST_INTERVAL` | `10` | Seconds between publishes per source/frame_type (0 = immediate) |
| `DECODED_MESSAGE_EXPIRY` | `3600` | TTL in seconds for decoded MQTT messages |
| `LOG_LEVEL` | `INFO` | Log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |

## Output Format

Each decoded message is published as a retained MQTT message with the following structure:

```json
{
  "version": 1.0,
  "source": "outdoor_unit",
  "destination": "broadcast",
  "frame_type": "main",
  "timestamp": "2026-04-20T17:12:00.123Z",
  "raw_length": 64,
  "payload": {
    "outdoor_temperature": 11.8,
    "leaving_water_temperature": 25.2,
    "return_water_temperature": 25.2,
    "flow_rate": 5.4,
    "compressor_frequency": 0,
    "target_compressor_frequency": 0,
    "power_usage": 2.7,
    "energy_consumption": 715662.4,
    "fan_1_speed": 0,
    "eev_position": 2000,
    "condenser_out_temperature": 12.7,
    "tw1_temperature": 24.7,
    "tw2_temperature": 24.7
  }
}
```

### Frame Types

| Type | Description |
|---|---|
| `main` | Primary sensor data (temperatures, compressor, fans) |
| `mode` | Operating mode updates |
| `energy` | Energy/power readings |
| `dhw` | Domestic hot water data |
| `error` | Error condition (includes `error_code` in payload) |

Heartbeat frames are dropped and never published.

### Known Devices

| Address | Name |
|---|---|
| `100000` | `outdoor_unit` |
| `200000` | `indoor_unit` |
| `b000ff` | `broadcast` |
| `b300ff` | `thermostat` |

Unknown addresses fall back to their raw hex representation.

## Decoded Fields

| Field | Unit | Source |
|---|---|---|
| `outdoor_temperature` | °C | Outdoor unit |
| `condenser_in_temperature` | °C | Outdoor unit |
| `condenser_out_temperature` | °C | Outdoor unit |
| `eva_in_temperature` | °C | Outdoor unit |
| `eva_out_temperature` | °C | Outdoor unit |
| `suction_temperature` | °C | Outdoor unit |
| `discharge_target_temperature` | °C | Outdoor unit |
| `tw1_temperature` | °C | Outdoor unit |
| `tw2_temperature` | °C | Outdoor unit |
| `compressor_frequency` | Hz | Outdoor unit |
| `target_compressor_frequency` | Hz | Outdoor unit |
| `fan_1_speed` | RPM | Outdoor unit |
| `fan_2_speed` | RPM | Outdoor unit |
| `eev_position` | steps | Outdoor unit |
| `power_usage` | kW | Outdoor unit |
| `energy_consumption` | kWh | Outdoor unit |
| `leaving_water_temperature` | °C | Indoor unit |
| `return_water_temperature` | °C | Indoor unit |
| `flow_set_point_temperature` | °C | Indoor unit |
| `water_law_target_temperature` | °C | Indoor unit |
| `flow_rate` | L/min | Indoor unit |
| `water_pump_speed` | % | Indoor unit |
| `power_generation` | kW | Indoor unit |
| `energy_generation` | kWh | Indoor unit |
| `error_code` | — | Only present on error frames |

## Development

```bash
pip install -r requirements.txt          # only dependency: paho-mqtt
python -m pytest tests/ -v               # run all tests
python -m samsungehs_decoder             # run locally (needs MQTT broker)
docker build -t samsungehs-decoder .     # build container
```

### Adding New Sensors

Add a `MessageDef` entry to `MESSAGE_REGISTRY` in `samsungehs_decoder/frame_decoder.py`:

```python
0x8204: MessageDef("outdoor_temperature", "temp"),
```

Supported decode types: `temp`, `power`, `energy`, `float`, `int`, `bool`, `enum`, `str`.

## Protocol

This service decodes the Samsung NASA (Network Appliance Serial Architecture) protocol used on the RS485 bus of Samsung EHS heat pumps. The protocol uses `0x32`/`0x34` STX/ETX framing with CRC-16 validation.

## License

[MIT](LICENSE)

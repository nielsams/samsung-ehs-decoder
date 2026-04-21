FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY samsungehs_decoder/ samsungehs_decoder/

ENV MQTT_HOST=localhost \
    MQTT_PORT=1883 \
    MQTT_TOPIC_RAW=heatpump/raw \
    MQTT_TOPIC_DECODED=heatpump/decoded \
    LOG_LEVEL=INFO

CMD ["python", "-m", "samsungehs_decoder"]

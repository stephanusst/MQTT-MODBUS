# config.py

BROKER_HOST = "broker.emqx.io"
BROKER_PORT = 1883
KEEPALIVE = 60
CLIENT_ID = "python_mqtt_client_01"

# Topics
SUBSCRIBE_TOPIC = "iot-2/suhucs1/fmt/json"
WILDCARD_TOPIC  = "iot-2/+/fmt/json"
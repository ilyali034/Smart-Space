#!/bin/sh
# Builds the password file and ACLs from environment variables, then starts Mosquitto.
set -eu

: "${MQTT_BACKEND_PASSWORD:?set MQTT_BACKEND_PASSWORD}"
: "${MQTT_GATEWAY_PASSWORD:?set MQTT_GATEWAY_PASSWORD}"
: "${MQTT_DEVICE_PASSWORD:?set MQTT_DEVICE_PASSWORD}"
P="${MQTT_TOPIC_PREFIX:-smart-space/devices}"

mkdir -p /tmp/mosquitto
rm -f /tmp/mosquitto/passwd
mosquitto_passwd -b -c /tmp/mosquitto/passwd backend "$MQTT_BACKEND_PASSWORD"
mosquitto_passwd -b /tmp/mosquitto/passwd gateway "$MQTT_GATEWAY_PASSWORD"
mosquitto_passwd -b /tmp/mosquitto/passwd device "$MQTT_DEVICE_PASSWORD"

cat > /tmp/mosquitto/acl <<ACL
user backend
topic write $P/+/commands

user gateway
topic read $P/+/status
topic read $P/+/telemetry
topic read $P/+/ack

user device
topic read $P/+/commands
topic write $P/+/status
topic write $P/+/telemetry
topic write $P/+/ack
ACL

# Fault-injection channel of device_simulator: only when explicitly enabled (demo/testing, never in real production)
if [ "${MQTT_SIM_CONTROL:-false}" = "true" ]; then
  printf '\ntopic readwrite %s/_sim/control\n' "$P" >> /tmp/mosquitto/acl
fi

cp /mosquitto/config/mosquitto.conf /tmp/mosquitto/mosquitto.conf
# Optional TLS listener: mount server.crt, server.key and ca.crt into /mosquitto/certs
if [ -f /mosquitto/certs/server.crt ]; then
  cat >> /tmp/mosquitto/mosquitto.conf <<TLS

listener 8883
cafile /mosquitto/certs/ca.crt
certfile /mosquitto/certs/server.crt
keyfile /mosquitto/certs/server.key
tls_version tlsv1.2
TLS
fi
# Mosquitto drops root and runs as "mosquitto": the files must belong to it, and stay unreadable by others.
chown -R mosquitto:mosquitto /tmp/mosquitto 2>/dev/null || chown -R mosquitto /tmp/mosquitto
chmod 0700 /tmp/mosquitto && chmod 0600 /tmp/mosquitto/passwd /tmp/mosquitto/acl
exec mosquitto -c /tmp/mosquitto/mosquitto.conf

#!/bin/sh
# Build Mosquitto users and per-device ACLs, then start the broker.
set -eu

: "${MQTT_BACKEND_PASSWORD:?set MQTT_BACKEND_PASSWORD}"
: "${MQTT_GATEWAY_PASSWORD:?set MQTT_GATEWAY_PASSWORD}"
P="${MQTT_TOPIC_PREFIX:-smart-space/devices}"

mkdir -p /tmp/mosquitto
rm -f /tmp/mosquitto/passwd
mosquitto_passwd -b -c /tmp/mosquitto/passwd backend "$MQTT_BACKEND_PASSWORD"
mosquitto_passwd -b /tmp/mosquitto/passwd gateway "$MQTT_GATEWAY_PASSWORD"

cat > /tmp/mosquitto/acl <<ACL
user backend
topic write $P/+/commands
topic read \$SYS/broker/uptime

user gateway
topic read $P/+/status
topic read $P/+/telemetry
topic read $P/+/ack
ACL

# Real devices authenticate as their own UUID. The username is also the only
# device ID whose topics that credential can access.
if [ -n "${MQTT_DEVICE_CREDENTIALS:-}" ]; then
  printf '%s' "$MQTT_DEVICE_CREDENTIALS" | tr ',' '\n' > /tmp/mosquitto/device_credentials
  while IFS=: read -r device_id password || [ -n "${device_id:-}" ]; do
    [ -n "$device_id" ] || continue
    [ -n "$password" ] || { echo "missing password for MQTT device $device_id" >&2; exit 1; }
    printf '%s\n' "$device_id" | grep -Eq '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$' || {
      echo "invalid UUID in MQTT_DEVICE_CREDENTIALS: $device_id" >&2
      exit 1
    }
    mosquitto_passwd -b /tmp/mosquitto/passwd "$device_id" "$password"
    cat >> /tmp/mosquitto/acl <<ACL

user $device_id
topic read $P/$device_id/commands
topic write $P/$device_id/status
topic write $P/$device_id/telemetry
topic write $P/$device_id/ack
ACL
  done < /tmp/mosquitto/device_credentials
  rm -f /tmp/mosquitto/device_credentials
fi

# Simulator credentials are deliberately broad and exist only in explicit demo mode.
if [ "${MQTT_SIM_CONTROL:-false}" = "true" ]; then
  : "${MQTT_SIMULATOR_PASSWORD:?set MQTT_SIMULATOR_PASSWORD when MQTT_SIM_CONTROL=true}"
  mosquitto_passwd -b /tmp/mosquitto/passwd simulator "$MQTT_SIMULATOR_PASSWORD"
  cat >> /tmp/mosquitto/acl <<ACL

user simulator
topic read $P/+/commands
topic write $P/+/status
topic write $P/+/telemetry
topic write $P/+/ack
topic readwrite $P/_sim/control
ACL
fi

cp /mosquitto/config/mosquitto.conf /tmp/mosquitto/mosquitto.conf
# Optional TLS listener: mount server.crt, server.key and ca.crt into /mosquitto/certs.
if [ -f /mosquitto/certs/server.crt ]; then
  cat >> /tmp/mosquitto/mosquitto.conf <<TLS

listener 8883
cafile /mosquitto/certs/ca.crt
certfile /mosquitto/certs/server.crt
keyfile /mosquitto/certs/server.key
tls_version tlsv1.2
TLS
fi
chown -R mosquitto:mosquitto /tmp/mosquitto 2>/dev/null || chown -R mosquitto /tmp/mosquitto
chmod 0700 /tmp/mosquitto && chmod 0600 /tmp/mosquitto/passwd /tmp/mosquitto/acl
exec mosquitto -c /tmp/mosquitto/mosquitto.conf

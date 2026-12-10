# MQTT command delivery

The backend publishes each approved command to MQTT. Configure the broker with
`MQTT_HOST` (default `localhost`) and optionally `MQTT_PORT` (default `1883`),
`MQTT_USERNAME`, `MQTT_PASSWORD`, `MQTT_TLS` (default `false`),
`MQTT_KEEPALIVE` (default `30` seconds), and `MQTT_TOPIC_PREFIX` (default
`smart-space/devices`).

For a device with ID `d2cf...`, the gateway subscribes to
`smart-space/devices/d2cf.../commands` (or the configured prefix followed by
`/{device_id}/commands`). The backend publishes a UTF-8 JSON object with QoS 1
and `retain=false`:

```json
{
  "command_id": "<idempotency UUID>",
  "device_id": "<device UUID>",
  "action": "turn_on",
  "parameters": {},
  "correlation_id": null
}
```

QoS 1 is at-least-once delivery, so gateways must deduplicate by `command_id`.
Successful broker publication only moves the backend command to `dispatched`;
it does not mean the device executed it. The gateway reports execution via
`POST /api/v1/commands/{command_id}/ack` with
`{"device_id": "<device UUID>", "ok": true|false}`. The backend verifies that
the reporting device is the command target before transitioning it to
`acknowledged` or `failed`. The gateway persists received ACKs in a SQLite
queue on a Docker volume and retries delivery after backend recovery or gateway restart.

The production broker uses a unique MQTT username/password per physical device
(the username is the device UUID), with ACLs restricted to that device's topics.
See [device credential provisioning](mqtt-device-security.md). The simulator's
broader credential is available only in explicit demo mode. Enable TLS for
devices connecting over an untrusted network. The backend currently opens a
broker connection for each approved command; it does not run an MQTT subscriber
or implement the device gateway.


## Реализация (device_gateway)

Gateway из этого документа реализован в `device_gateway/` как отдельный процесс (MQTT → HTTP) и использует
эндпоинты `PUT /devices/{slug}/availability`, `PUT /devices/{slug}/state`, `POST /commands/{id}/ack`.
Запуск и тесты: `docs/simulator.md`.

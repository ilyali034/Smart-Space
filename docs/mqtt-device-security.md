# MQTT device credentials and isolation

The production broker no longer accepts a shared `device` username. Every
physical device must authenticate with its own UUID as the MQTT username.
Its ACL permits access only to:

- `<prefix>/<that-UUID>/commands` (read)
- `<prefix>/<that-UUID>/status`, `telemetry`, and `ack` (write)

## Provision a device

1. Register the device in Smart-Space and copy its UUID from the device API.
2. Generate a unique password on the server:

   ```bash
   openssl rand -hex 24
   ```

3. Add a pair to the `MQTT_DEVICE_CREDENTIALS` setting in `.env`:

   ```dotenv
   MQTT_DEVICE_CREDENTIALS=DEVICE_UUID:DEVICE_PASSWORD
   ```

   For several devices, separate pairs with commas. Do not reuse passwords.
   Passwords must not contain commas or colons.
4. Recreate the broker so its password and ACL files are regenerated:

   ```bash
   docker compose -f docker-compose.prod.yml up -d --force-recreate mqtt
   ```

5. Configure the ESP32 with MQTT username equal to its UUID and the generated
   password. Keep TLS enabled for devices connecting over an untrusted network.

To revoke a device, remove its pair from `MQTT_DEVICE_CREDENTIALS` and
recreate the broker. The device will no longer authenticate.

## Simulator

The simulator intentionally has a broader identity because it emulates multiple
virtual devices. This account is created only when `MQTT_SIM_CONTROL=true`.
The simulator profile then uses the separate `simulator` account and
`MQTT_SIMULATOR_PASSWORD`. Never enable simulator control on a broker exposed
to an untrusted network.

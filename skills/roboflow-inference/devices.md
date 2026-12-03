# Device provisioning, checks and configuration

Use the live tool schemas for parameters and permissions. Device changes require
user authorization; an accepted command or saved patch does not prove it is live.

## Secure gateways

`devices_create` accepts `runtime` and `secure_gateway_id`. Creating a device of
`device_type="secure-gateway"` requires `runtime="docker"`. Attaching a device to
a gateway requires an existing ready gateway. Do not combine `secure_gateway_id`
with offline QR provisioning: the QR payload cannot carry gateway trust. Gateway
enrollment and trust management belong in the Roboflow app.

### Failover and return to primary

For an attached device, use `devices_get(device_id)` to check its last heartbeat
and `rfdm_version`. In Roboflow app device monitoring, check the configured
primary, active gateway, failover state and any return attempt. MCP
`devices_get` does not expose `secure_gateway` or `secure_gateway_return`, so
it cannot verify which gateway is active or whether a return succeeded.
`devices_get_secure_gateway_status` reports gateway bootstrap and cache state;
its `ready` status does not establish the attached device's active gateway.

If app monitoring shows the device using a backup, ask before requesting a
return. Call `devices_send_command(device_id, action="secure_gateway_use_primary")`
without `data`. The device checks that the primary is reachable and restarts
RFDM to reconnect through it; if that check fails, it stays on the backup.
The response `id` and `requestedAt` acknowledge a queued request, not a
successful return. A repeated request while one is pending may return the same
`id`. If the API returns 429, wait for its `retryAfter` interval. Confirm in
app monitoring that the active gateway is the configured primary and
`failed_over` is false before reporting success. An accepted command or a
later heartbeat alone is not proof; if monitoring is unavailable, report the
return as unverified.

The optional `config.secure_gateway.failover_after_seconds` controls how long
the device retries its active gateway before switching to a backup. It accepts
whole seconds from 60 to 86400 on RFDM 0.13.3 or later. First read
`devices_get_config(device_id)`, then set it with
`devices_update_config(device_id, config={"config":{"secure_gateway":{"failover_after_seconds":300}}})`.
Set `failover_after_seconds` to `null` in the same patch shape to clear the
setting; the app shows a default of 180 seconds when it is unset. Check for a
staged proposal or deferred update and read the saved config afterward before
claiming the setting is active. This runtime delay is separate from gateway
bootstrap status.

## Network checks

Use `devices_send_command(action="network_probe", data={...})` for one ping, DNS,
TCP or HTTP probe. `data` needs `kind` (`ping`, `dns`, `tcp`, `http`) and a hostname
or IP `target`, not a URL. `count` is 1-10 and `timeout_s` is 1-15; TCP also needs
`port` (1-65535). HTTP optionally takes `port` and `scheme` (`http` or `https`).
The returned `id` means queued. The device reports the result later in monitoring
under `network_probes[id]`, shown on the device's Networking page in the Roboflow
app. The public tools do not provide a dedicated probe-result read. If that
result is unavailable, report the probe as queued and unverified; do not report
the connection healthy from enqueueing.

## Approval and maintenance windows

Read `devices_get_config` before changing a device. A `devices_update_config`
response with `staged: true` and `configProposal` means the change is waiting for
approval, not active. Maintenance-window `deferred` and `pendingUpdates` are
separate. Unapproved changes remain held through a window, and apply-pending can
return 409 until approval. The same applies to Workflow pins changed by a publish.
Have an eligible person approve in the Roboflow app, then read configuration
again. MCP cannot approve proposals; do not force a change around that approval.

## Captured frames

`devices_streams_capture_frame` can return `status="screening"`. The frame is
held for upload screening; project details identify the requested destination,
not an image already available there. Follow the [image-screening guidance](../roboflow-data-management/SKILL.md#images-held-for-upload-screening)
and use `images_screening_status` when an image ID is available.

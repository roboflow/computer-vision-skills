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

For an attached device, call `devices_get(device_id)` to inspect
`secure_gateway.configured_primary`, `active`, `failed_over`, `failed_over_at`,
and any `secure_gateway_return` attempt. Check the last heartbeat and
`rfdm_version` so an old or offline report is not mistaken for current state.
`devices_get_secure_gateway_status` reports a gateway's bootstrap and cache
state; its `ready` flag does not say which gateway the attached device uses.

If the device reports `secure_gateway.failed_over=true`, ask before requesting
a return. Call `devices_send_command(device_id, action="secure_gateway_use_primary")`
without `data`. The device checks whether its primary is reachable and restarts
RFDM to reconnect through it; if that check fails, it stays on the backup. A
returned command `id` means accepted, not returned. Repeated requests while a
return is pending can coalesce and return the same `id` and `requestedAt`.
Requests are limited to three per device in 10 seconds and three in 60 seconds;
respect `Retry-After` on a 429. A running legacy device manager can block the
request with 409.

Poll `devices_get(device_id)` for `secure_gateway_return` and the current
`secure_gateway` state. Confirm `active` matches `configured_primary` and
`failed_over` is false before reporting a successful return. If the device
state is missing or stale, report the outcome as unverified. A successful
command acknowledgement alone does not establish the active gateway.

The optional `config.secure_gateway.failover_after_seconds` sets how long the
device retries its active gateway before switching to a backup. It accepts an
integer from 60 to 86400 on RFDM 0.13.3 or later. Read
`devices_get_config(device_id)` before patching it with `devices_update_config`;
set the field to `null` to restore the RFDM default, while omission preserves
the saved value. Check for a staged proposal or deferred update, then verify
the active config. This runtime delay is separate from gateway bootstrap
status.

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

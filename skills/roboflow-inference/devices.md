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

For an attached device, check `devices_get(device_id)` for its last heartbeat and
`rfdm_version`. The Roboflow app's device monitoring shows the configured
primary, active gateway, whether the device has failed over, the failover time,
and any return attempt. `devices_get_secure_gateway_status` describes the
gateway's bootstrap and cache state; its `ready` status does not show which
gateway an attached device is using or whether a return succeeded.

If monitoring shows the device using a backup, ask before requesting a return.
Call `devices_send_command(device_id, action="secure_gateway_use_primary")` with
no `data`. The device checks that the primary is reachable and restarts RFDM to
reconnect through it; if the check fails, it stays on the backup. A returned
command `id` only means the request was accepted. A repeated request while the
same return is pending can return the same `id`; requests are rate limited, so
respect `retryAfter` on a 429. Follow the return attempt in device monitoring
and confirm that the active gateway is the configured primary and `failed_over`
is false before reporting a successful return. If monitoring is unavailable,
report the outcome as unverified. `devices_get` exposes the last heartbeat and
RFDM version, but neither the active gateway nor the return attempt; a heartbeat
or accepted command cannot confirm a successful return through MCP.

The optional `config.secure_gateway.failover_after_seconds` sets how long the
device retries its active gateway before switching to a backup. It accepts a
whole number from 60 to 86400 and requires RFDM 0.13.3 or later. Read
`devices_get_config(device_id)` before changing it. Set 300 seconds with
`devices_update_config(device_id, config={"config":{"secure_gateway":{"failover_after_seconds":300}}})`.
To clear an override, send the same patch with `failover_after_seconds` set to
`null`; omitting the field preserves its current value. The app shows 180
seconds when the field is unset. Check for a staged `configProposal` or deferred
update and verify the effective config afterward before calling the setting
active. This runtime delay is separate from a gateway's bootstrap status.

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

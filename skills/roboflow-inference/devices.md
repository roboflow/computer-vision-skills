# Device provisioning, checks and configuration

Use the live tool schemas for parameters and permissions. Device changes require
user authorization; an accepted command or saved patch does not prove it is live.

## Free-plan Roboflow OS Lite

On a free workspace with OS Lite access but without Device Monitoring, create a
camera device with `devices_create(device_name=..., device_type="edge",
os="roboflow-os", os_lite=true)`. The workspace can have up to three OS Lite
devices. Creation returns no install session (`installId: null`). Read
`devices_os_image_get(device_id)` for supported boards, then start the image
build with `devices_os_image_create(device_id, config={"board": ...})`. Poll
`devices_os_image_get` for the job status and download link. Offline QR
provisioning, device duplication, secure gateways and folder placement are
unavailable in this tier.

OS Lite supports camera streams from direct RTSP URLs, USB cameras and test
patterns, plus live viewing and running Workflows on those streams. Use the
device stream tools for supported stream actions. With
`devices_update_config(config=...)`, limit changes to camera streams and their
Workflows, camera viewing controls, timezone or device name. A successful config
save can still be staged or deferred; check `devices_get_config` before treating
it as active.

Device Monitoring is required for Asset Library video streams, industrial
cameras, the RTSP Simulator service, other service and version management,
network probes and PoE resets. An RTSP camera URL is supported on OS Lite;
installing or configuring an RTSP Simulator service is a separate, gated
operation. Paid workspaces retain full device access, and a free workspace with
Device Monitoring has full access.

## Secure gateways

`devices_create` accepts `runtime` and `secure_gateway_id`. Creating a device of
`device_type="secure-gateway"` requires `runtime="docker"`. Attaching a device to
a gateway requires an existing ready gateway. Do not combine `secure_gateway_id`
with offline QR provisioning: the QR payload cannot carry gateway trust. Gateway
enrollment and trust management belong in the Roboflow app.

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

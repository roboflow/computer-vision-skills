# Device provisioning, checks and configuration

Use the live tool schemas for parameters and permissions. Device changes require
user authorization; an accepted command or saved patch does not prove it is live.

## Device access

In the Roboflow app, when device configuration approval is enabled, the platform checks separate
actions: `edit_device_configuration` for configuration and stream changes,
`manage_device_software` for provisioning, service versions and software pins,
and `operate_devices` for restarts and operational commands. Stream commands
that add or terminate a stream need configuration access; other commands use
operation access. A command that overrides Workflow settings can also require
configuration access. Folder write access can further restrict changes. Without
configuration approval, these routes use the legacy `manage_devices` action.
The MCP tool's scope (such as `device:update`) does not replace the platform's
device and folder checks. An eligible person with `approve_device_changes`
approves staged production changes in the Roboflow app.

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

## USB cameras: privilege and proof of frames

Before adding a USB camera stream, read `devices_get(device_id)` for the
device-reported `rfdm_version` and `devices_get_config(device_id)` for the
stream and inference settings, including queued changes. A numeric camera
reference such as `"0"` alone does not require privileged inference. First
check `services.inference`: a nonempty `devices` list **without** `"camera"`
in `device_classes` requires privileged mode, even on OS Lite. If that does
not apply, OS Lite needs no privilege regardless of its reported version.
For other devices, RFDM 0.13.0 or newer needs none; an older, missing or
unparseable RFDM version does. Check whether
`services.inference.privileged` is already true before proposing a change.
In the signed-in agent, use `devices.get` and `devices.getConfig` for the
same checks.

On a workspace with full device access, if this check requires a *new*
privilege setting, explain before confirmation that enabling privileged
inference gives the shared inference service more host hardware access and
reduces container isolation. A continuous stream runs its Workflow on frames;
a triggered stream runs it when triggered. That Workflow may write to external
integrations. An omitted version follows the latest published Workflow in
main MCP and the latest deployed Workflow in the signed-in agent. Confirm the
intended device, camera, stream name, Workflow and version, and the shared
privilege change with the user before saving. Include Workflow inputs, mode
and frame-rate cap: the main MCP and
signed-in agent default to continuous processing, no cap and empty inputs
when omitted. Main MCP also defaults to the calling workspace.
For the main MCP path, `devices_streams_create` does **not** enable
privilege: after authorization, use
`devices_update_config(device_id, config={"services":{"inference":{"privileged":true}}})`
only when needed, then read `devices_get_config` to confirm it took effect
before adding the stream. A staged proposal needs app approval, and a deferred
update must apply first. In the signed-in agent and Device Manager, the USB
stream save can include this setting; inspect the resulting config there too.
Do not turn it on just because `video_reference` is an index.

A free OS Lite workspace without Device Monitoring can save a supported USB
stream through an eligible Device Manager or main MCP path, but cannot change
inference service privilege; an existing privileged setting is preserved. The
signed-in agent requires full Device Management access and Agent Device Stream
Actions for *any* stream write. Its permission check denies a free OS Lite
`devices.createStream` request before confirmation or save. Report that denial,
do not retry the same agent action, and direct the user to an eligible Device
Manager or MCP stream path. If the service has a restricted `devices` list that
excludes the camera class **and privilege is not already enabled**, explain
that the free plan cannot make the required service change and that Device
Monitoring is needed for it. Do not suggest a privilege edit that the server
will refuse. A stream on an older non-OS-Lite agent can also save without
enabling privilege but fail to read frames:
RFDM below 0.12.0 lacks unprivileged USB access, and RFDM 0.12.x lacks the
additional Jetson CSI camera access. Check the reported version and arrange a
supported RFDM update when needed. Treat an unknown version as unverified.
The main MCP stream command and Device Manager's free-plan save do not enable
privilege automatically.

If a privilege patch or stream create returns 403, report the refused write,
check the device and workspace access, and use an eligible path; repeating the
same request will not grant permission. A 409 on a manifest-owned setting
requires the manifest deploy or detach path described below.

After any USB stream save, distinguish *stored* from *working*. A successful
`devices_streams_create` result may be `applied`, `staged` or `queued`; the
signed-in agent may report `success` with a deferred save. Re-read
`devices_get` for the latest reported RFDM version and `devices_get_config`.
Compare the active stream entry and `services.inference` fields (`privileged`,
`devices`, `device_classes`) with `configProposal` and `pendingUpdates`; a
proposed or queued change is not effective yet. Then use
`devices_streams_list(device_id)` and take the stream record's actual `id` into
`devices_streams_get(device_id, stream_id)`; `provisioning` or an accepted
command is not evidence of camera access. Inspect `error_code`,
`error_message` and `error_retryable` when present. An empty list calls for
another config check, not an immediate duplicate create. If neither the active
config nor a proposal or pending update contains the stream, report that no
save is confirmed; check the error and access before asking whether to retry.
When permitted, a frame from
`devices_streams_sample_frame(device_id, stream_id)` confirms that
the camera is readable. A 403 with `CAMERA_STREAM_DISABLED` means viewing is
blocked; another 403 can mean access is missing;
a 504 means no frame arrived in time. Check the stream's error and device
status before retrying, and do not submit another create when a save's outcome
is uncertain until the config and stream list have been checked. Report an
explicit stream error as a failure; otherwise, without an observed frame,
report runtime operation as unverified and offer the device page's Streams tab
(Camera on AI1) at `/{workspace}/deployment-manager/devices/{deviceId}` for a
signed-in check, using the current app origin, actual workspace slug and
URL-encoded device ID.
In the signed-in agent, use `devices.listStreams`, the returned stream `id`
with `devices.getStream`, and `devices.getStreamFrame` with the default live
frame. Its `status: ok` with a current live frame supports camera access; an
old inference frame does not prove current access. `camera_stream_disabled`
means viewing is blocked, `unavailable` leaves frame access unverified, and
`not_found` or `stream_not_found` calls for checking the device, stream ID and
config instead of creating a duplicate.

## Existing edge camera feeds

When a camera, feed or stream might belong to an edge device, use the selected
device and recent conversation before choosing a cloud path. Check plausible
devices with `devices_list`, then their configured streams with
`devices_streams_list(device_id)`; use `devices_streams_get(device_id, stream_id)`
for the selected stream's current state. RTSP alone does not mean the feed is a
Cloud Stream source. An edge feed missing from `cloud_streams_sources_list` is
not necessarily disconnected. No configured managed streams does not prove the
device's inference server or its models are unused; another client may call it.
Use device tools for supported edge operations;
`devices_streams_capture_frame` can save a live or inference frame to a project
when permitted. It does not provide live video preview or recording. If the
requested edge operation is unavailable, explain the limit and offer the
device's Camera page when appropriate. Set up a separate cloud source only if
the user chooses cloud processing.

## Secure gateways

`devices_create` accepts `runtime` and `secure_gateway_id`. Creating a device of
`device_type="secure-gateway"` requires `runtime="docker"`. Attaching a device to
a gateway requires an existing ready gateway. Do not combine `secure_gateway_id`
with offline QR provisioning: the QR payload cannot carry gateway trust. Gateway
enrollment and trust management belong in the Roboflow app.

To use a saved Secure Gateway manifest, set up the gateway first, then save or
deploy the manifest through the Roboflow app. Creating a Secure Gateway from a
manifest is refused. A manifest saved from a Secure Gateway deploys only to
Secure Gateways; a gateway cannot run an edge or AI1 manifest. Deployment is
refused if the target gateway's storage volumes or storage size differ from
the manifest's. The gateway keeps its own address, ports and redirect ports
when a compatible manifest deploys. Check the app's deployment result before
reporting success. The manifest save and deploy routes require an app session
and are not exposed by the current MCP device tools.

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

## Device manifest locks

Call `devices_get_config(device_id)` before `devices_update_config(device_id,
config=...)`. Check the active `manifest` and any manifest deployment in
`pendingUpdates`. A device running a manifest, or waiting for its first
manifest deployment, has a production configuration lock. The API returns 409
for changes to fields frozen by the manifest, including service images and
versions, Workflow and model pins, and other deployment settings. Send only
the intended JSON Merge Patch; do not try to edit `manifest` or
`pendingUpdates` in the payload. `force_apply=true` does not bypass the lock.

Operational edits remain possible: device name, tags and folder; maintenance
schedule and timezone; device network settings; monitor display outputs;
production mode; and restart requests. Camera sources and streams can also be
edited, but streams on a manifest device may run only Workflows and versions
included in its active manifest. A queued deployment may further reject an
immediate stream repointing even if the currently running manifest would allow
it. Read the queued change, wait for deployment, then recheck the config before
editing the stream. The server checks both active and queued configurations,
so a permitted operational edit must remain valid after deployment too.

For a frozen setting, use the Roboflow app to save or update a manifest and
deploy it, or have an authorized user detach the device from its manifest
before making a direct config change. Do not describe a rejected patch as
applied. A manifest lock is separate from production approval and maintenance
window scheduling below.

## Approval and maintenance windows

Read `devices_get_config` before changing a device. A `devices_update_config`
response with `staged: true` and `configProposal` means the change is waiting for
approval, not active. Maintenance-window `deferred` and `pendingUpdates` are
separate. Unapproved changes remain held through a window, and apply-pending can
return 409 until approval. The same applies to Workflow pins changed by a publish.
Have an eligible person approve in the Roboflow app, then read configuration
again. MCP cannot approve proposals; do not force a change around that approval.

For `devices_set_service_version(device_id, service, version, image)`, read
`devices_get_config(device_id)` first. When production approval is enabled,
`image` must match the service image in the approved baseline: include approved
queued updates, but exclude unapproved queued image changes and services that
exist only in those changes. A pin can return `staged: true` with a
`configProposal`; this is awaiting approval, not a live version change. Read
`devices_get_config(device_id)` again to inspect the proposal, have an eligible
person approve it in the Roboflow app, and verify the config afterward. If the
pin returns a stale-image 409, reload that config and recheck the service and
its approved image before trying again; do not reuse the rejected image or
treat the pin as applied.

## Stream credentials in configuration reads

`devices_get_config` can show `stream_credentials_set` and
`stream_credentials_redacted` on streams in active config, `pendingUpdates`, or a
`configProposal`. `stream_credentials_set: true` indicates stored credentials;
`stream_credentials_redacted: true` indicates credentials were removed from the
returned entry, including URL or legacy credential fields. These are read-only
markers, not credential values to send in a config patch. A sanitized URL or
masked token is not a usable secret. When copying a stream to another name or
camera, ask for its credentials again instead of copying markers or `***`.
Keep config reads sensitive: other service settings may still contain secrets.

## Captured frames

`devices_streams_capture_frame` can return `status="screening"`. The frame is
held for upload screening; project details identify the requested destination,
not an image already available there. Follow the [image-screening guidance](../roboflow-data-management/uploading-data.md#images-held-for-upload-screening)
and use `images_screening_status` when an image ID is available.

## Asset Library video streams

After `video_upload` and the client PUT, poll `video_upload_status(video_id=...)` until `uploaded` or `failed`. Upload screening can keep the status `pending` after the PUT while the video has no Source; an approved video may publish with redacted frames, while rejection or failed screening ends as `failed`. Only use the final `videoId` from an `uploaded` response in `devices_streams_create(video_reference="asset://<finalVideoId>")` on a supported edge release. The final ID can differ from the upload ID after deduplication. A held video's screening item may also be visible through `images_screening_status(image_id=...)` when its ID is known, but that verdict does not supply the final video ID. For the RTSP Simulator path, wait for the same final uploaded ID before configuring playback.

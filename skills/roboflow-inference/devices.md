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

## PLC-triggered streams

Open the selected device in Device Manager at
`/{workspace}/deployment-manager/devices/{deviceId}`. Take `deviceId` from the
selected device returned by `devices_list` or `devices_get`, and confirm the
workspace before building the URL. Select the **Streams** tab on V2 devices or
**Camera** on AI1 devices. In the stream editor, a **Triggered** stream
offers **Manual / API** and **PLC Tag** under Trigger Source; the relay and its
tags are under Configuration > PLC Relay. `devices_streams_create(mode="triggered")`
creates the stream mode only. Omitting `mode` creates a continuous stream. A
manual `devices_streams_trigger` call is a separate Workflow execution that can
write to external integrations. Before sending one, confirm the selected
stream's active mode is Triggered and its status allows a trigger (`running`,
`pausing`, `paused`, or `stopped` in Device Manager), explain its Workflow side
effects, and get the user's authorization. If mode, status, or identity cannot
be verified, report the blocker instead of sending the command. Pass `device_id`
and the exact, unchanged `pipeline_id` from the
selected `devices_streams_list` or `devices_streams_get` result. Pass
`stream_id` only when its `id` identifies a real monitoring record. A
configuration-only entry has `provisioning: true` and a synthetic `id` equal to
its stream name. The argument rule for that entry is to omit `stream_id` and
use its exact `pipeline_id`; while it remains `provisioning`, wait for an
eligible status before requesting a trigger. Do not treat that synthetic `id`
as a monitoring record ID. A response `{id}` is a queued command ID, not a stream ID
or proof of execution. Public stream and event reads can show subsequent state
but cannot establish the result of that particular command. If the call errors
or the result is uncertain, inspect the stream state and events before any
retry: the platform may have created a command before a later status update
failed. Report an unverified outcome if no command-correlated evidence is
available, and never retry automatically.

If the stream list is empty, select no target. A missing `pipeline_id`, a mode
that is not Triggered, or an ineligible status means no manual trigger request.
A 403 `CAMERA_STREAM_DISABLED` refusal means camera capture is disabled; ask an
authorized operator to review the applicable workspace, device, or stream
setting. A command that was queued before a later opt-out may also be withheld
at device delivery. Do not suggest a PLC binding change as a way around that
capture policy.

For an existing stream, identify its exact name and mode with
`devices_streams_list(device_id)` and, if needed, `devices_streams_get(device_id,
stream_id)`. For a configuration-only entry, its name can address the read
endpoint, but cross-check the returned `name` and `pipeline_id` because a
monitoring record can have the same `id`. Read
`devices_get_config(device_id)` and inspect `config.stream`, all `plc-relay`
services' `PLC_TAGS`, and any `pendingUpdates` or `configProposal`.
The trigger source is a `trigger_streams` binding on a PLC tag in the relay's
`PLC_TAGS`, not a separate persisted stream field. Resolve a `PLC_TAGS` reference
and inspect every relay that reads the same list. A PLC tag can run only a
stream whose effective mode is Triggered. A leftover binding to a continuous
or absent stream can produce `plc_trigger_failed`; recreating that name
can inherit its old binding. If the device or stream is missing, or the list is
unreadable, report what could not be verified before recommending a source.

Before selecting a tag, check that it is a writable BOOL with a valid address.
For Allen-Bradley, select a writable BOOL tag or one BOOL array element. For a
live Modbus relay it must address one coil (`coil:N`); for live S7 it must
address one bit (for example `DB1.DBX0.0` or `M0.0`). A live bit already used
by another trigger tag on this relay or a relay known to address the same PLC is
unavailable: both tags could poll and reset it. Several streams may share the
*same* tag; one firing runs all of them, so inspect those names before reusing
it. Check the relay's simulation mode and each tag's simulated setting;
simulated tags do not have live-bit collisions when the running relay version
supports per-tag simulation. An older pin may ignore that setting and touch the
live PLC; verify or update the version before relying on it. A tag in a shared
`PLC_TAGS` reference can fire from multiple relays, and a stream save cannot
rewrite a reference or a list another relay reads through a reference. Check
all bindings and known same-PLC relays before
recommending a rename or new tag. If another relay's PLC endpoint is unknown,
do not assume there is no collision. Do not choose an arbitrary process tag: the
relay writes a trigger bit false after the bound runs answer. If no valid tag
remains, name the specific blocker. Changing any relay binding needs full
device access and `edit_device_configuration` (or legacy `manage_devices`);
a new tag also needs a plain, editable `PLC_TAGS` list. Adding a relay further
needs industrial-camera entitlement and `manage_device_software`. Otherwise
offer Manual / API after checking that no old binding will keep firing the
name, or ask an authorized operator to resolve it in Device Manager.

OS Lite and manifest locks prevent editing relay bindings from a stream save.
An older pinned relay may accept a binding while its version cannot fire
streams; a relay-version update needs `manage_device_software` and must be
active before relying on it.
For an editable binding, a stream save normally moves it on rename and removes
it on deletion, on leaving Triggered, or on choosing Manual / API. A shared or
referenced list, OS Lite removal-only save, manifest lock, or queued service
change can leave the old name bound. In that case, choosing Manual / API does
not stop the relay from firing the old name. Recheck both the effective stream
mode and relay `PLC_TAGS` after the save, including queued changes. Do not call a binding
active while production approval, a maintenance-window update, or a relay
version update is pending. A stream save can change its mode and Workflow
settings, add a relay or tag, move another binding, change the relay's service
version, and add a local inference API key reference when required. It can
affect other streams or relays sharing tags; identify those effects and get
the user's authorization before a change.

For troubleshooting, read `devices_get_events(device_id, entity_type="container",
entity_id="plc-relay-snapshot", event="plc_snapshot", dedupe=False)` for raw
per-minute snapshots. The entity ID uses the relay's configured event base plus
`-snapshot` when overridden; read `DEVICE_EVENT_ENTITY_ID` on the relay if set.
`metadata.triggers` counts `fired`, `failed`, and
`timed_out` per tag since the prior snapshot; a successful trigger has no
separate event. Read `devices_get_events(device_id, entity_type="container",
entity_id="plc-relay-trigger", dedupe=False)` for the trigger entity (or
`<base>-trigger` when overridden) to distinguish `plc_trigger_failed` (first
failure in a run of failures, or each timeout),
`plc_trigger_recovered` (first success after failures), and
`plc_trigger_clear_failed` (failed write back to false). These trigger events
do not occupy a relay service-status slot. A falling edge means
all bound runs answered, not that they succeeded. On timeout, lost connection
after dispatch, or failed reset, the bit can remain true; the relay will not
fire it again until the PLC clears it. The default deduped event feed can hide
minute snapshots, and PLC runs do not upload an inference frame to the stream
preview. Neither a deduped feed nor an empty preview proves zero fires. If raw
events are empty or unavailable, report the observation window and that the
outcome remains unverified. If several relays share an event entity ID, inspect
their event metadata and config before attributing a count to one relay.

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

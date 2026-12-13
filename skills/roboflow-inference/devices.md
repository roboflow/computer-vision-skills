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

### Deleting a saved manifest

Manifest deletion has no MCP tool. For a signed-in user with access to Device
Manifests, open `/{ws}/deployment-manager/deployments`, select the saved
manifest, then use `/{ws}/deployment-manager/manifests/{manifestId}`. Use the
workspace's app URL slug and the selected manifest's ID, not its display name,
version, or the internal `workspace_id` in a device config. If the target is
unclear or absent from the board, identify the exact manifest before suggesting
Delete; an empty device list alone does not prove that a saved manifest is gone.
This app flow covers edge, AI1 and Secure Gateway manifests.
If Device Manifests is unavailable for the workspace, the route may show
Devices instead; report that the delete flow is unavailable.
For a known device, `devices_get_config(device_id)` shows its active `manifest`
and any queued manifest in `pendingUpdates`, but cannot list or delete saved
manifests. The browser route requires a signed-in session, `manage_devices`,
and write access to the folders of the devices the manifest was saved from and
every affected device. Ask an authorized workspace member to resolve a denied
or inaccessible folder; an inaccessible manifest can appear missing.

Before asking for confirmation, identify the exact manifest and all its saved
versions, the devices that run or have queued that manifest, and their current
configs. The manifest page's device count reflects the devices loaded and
visible to that user; check active and queued references before presenting it
as the full affected fleet. If you cannot establish the full scope, say so
and have an authorized member inspect the fleet before seeking consent.

Deletion removes the manifest and its versions and releases its Workflow
version retention pins. On completion it also attempts to remove this
manifest's conditions from workspace alerts; alert cleanup can fail without
changing `success:true`, so check relevant alerts afterward. **Detach and
Delete** changes every affected device's active or queued configuration to
remove the manifest and its pins, with config audit and manifest activity
events. Inspect those configs afterward before describing their effective
settings. Ask for explicit authorization to detach *every* affected device,
including ones outside the currently displayed folder, before recommending
**Detach and Delete**. Deleting a manifest with no assigned devices still needs
authorization because it removes the saved versions and alert conditions.

The delete request defaults to `detachAll=false`. Assigned devices then cause
409: detach them through an authorized app flow first, or obtain the explicit
all-device authorization for **Detach and Delete** (`detachAll=true`). A device
switching between manifests or held by unapproved production updates also
causes 409, even with `detachAll=true`. Resolve the stated switch or have an
eligible person approve or reject the pending change, then inspect the configs
again. Missing `manage_devices` or source/target folder write access is an
access refusal, not progress. Do not blindly retry a 409 or use
`devices_update_config`, `force_apply`, or a different manifest deletion to get
around these checks.

Deletion detaches devices and deletes versions in bounded batches. A response
of `success:false` with `remainingDevices` and `remainingVersions` means work
remains; a deletion marker blocks new assignments to that manifest. The browser
repeats the **same manifest's** DELETE with the same detach choice while the
sum of those counts decreases, stops if it makes no progress, and reports
completion only after `success:true`. If a request times out or fails, inspect
the manifest page and known affected `devices_get_config(device_id)` results
before continuing. An untouched marker may be cleared after a failed first
batch; partial deletion persists and can be resumed by retrying that same
manifest deletion. A failed request or 409 is not proof of completion. If
progress stalls, report the remaining state and blocker for an authorized
person to resolve. After
`success:true`, inspect affected device configs before proposing further edits;
do not repeat the completed destructive action or treat a later missing
manifest as permission to delete a different one. If the app's final result is
unavailable, report completion as unverified.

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

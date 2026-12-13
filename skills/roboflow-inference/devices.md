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

### Save a version from staging

Use the signed-in Deployment Board at
`https://app.roboflow.com/{ws}/deployment-manager/deployments` and the manifest
detail at `https://app.roboflow.com/{ws}/deployment-manager/manifests/{manifestId}`.
Use the actual workspace and manifest ID; preserve the app origin outside
production. These routes require the Device Manifests feature and an app
session for preview, save, deploy and detach; there is no MCP manifest save or
deploy tool. A source device stays editable until it is deployed itself, while
a deployed production device is locked as described above.
If a manifest detail is missing, verify the ID and folder visibility: the app
may hide a manifest saved from source devices in folders the user cannot see.

The signed-in user needs `view_device_monitoring` to preview a source or read
manifest status, and `manage_devices` to publish, deploy or detach. Publishing
needs write access to the staging device's folder and the source folders of an
existing manifest; deployment needs write access to each target device's
folder. Deploying saved cameras or replacing streams also needs access to the
saved version's source device folder. A version that introduces scripts or
enables Vision Events backup can require the corresponding script or Vision
Events ingest permission when deployed. If access or the feature is missing,
ask an authorized user to use the app; do not describe the operation as
completed.

To save a new version, choose a writable, compatible **staging device** that
runs the desired changes and is not running a manifest. The manifest page can
offer its previous source device if it is still eligible. If there is no
eligible staging device, ask an authorized user to detach a production device
or add another compatible device of the manifest's type. Before proposing a
production detach, explain that it keeps the device's current saved
configuration and the Workflow versions its streams run, but removes the
manifest lock, lets device managers edit it, resumes automatic device-agent
updates, and discards unsaved edits. Pending unapproved changes can refuse the
detach. Ask for authorization with these effects understood, then verify the
detach response and refreshed config no longer show an active or queued
manifest before treating the device as staging. If it is refused, resolve the
approval blocker or add a compatible staging device. Do not try to save from a
locked production device.

Before asking to save, inspect the staging device's saved configuration and
the app's manifest preview: its included settings, Workflows, models, service
images and software, the changes from the latest version, and every omitted
Workflow with its reason. Unsaved local device edits are absent; save them
first if they should be included. An unpinned Workflow can be omitted when
it has no published version or conflicting stream pins; an unchanged version
cannot be saved. If the preview omits a required Workflow or other intended
content, fix its pin or publish state and refresh the preview before saving.
Check **Save To** before confirmation: the app may select an existing
same-name manifest automatically. Confirm whether to create a new workspace
manifest or add a version to the selected manifest, and show its name, actual
ID when existing, previewed version and contents. Saving does not deploy that
version. If names or destinations are ambiguous, ask which manifest to use.
The displayed version bump is a suggestion: swapping a pinned model while
changing an existing Workflow suggests minor; removing a model when the only
Workflow change is an addition suggests major.
Removing a Workflow or service also suggests major. After saving, use the
manifest ID and version returned by publish, not the previewed number, before
offering deploy. If either identifier is unusable, reload the manifest in the
app and resolve its saved version before proceeding. If preview is unavailable,
no save is ready to confirm. If saving is refused or the result is unclear,
reload the device and manifest versions and preview before attempting another
save.

### Deploy or roll back a saved version

On the Deployment Board or manifest detail, select the **actual saved version**
(an older version is a rollback), then inspect the modal's eligible devices.
With no explicit device selection, it preselects only visible devices already
running a *different version of the same manifest* in the current folder view,
then removes disabled choices. A selection after saving or comparing may have
a different starting set. The preselection is not the full eligible set: a
compatible new device can be chosen, and folders expand only to fitting
devices. Confirm the exact version and expanded target device IDs and names,
not just a folder label, before deploying. The modal reads effective device
config, which can include queued changes; a version shown there is not proof
that installation finished.

A target needs Deployment Manager v2 support, the same manifest device type
(edge, AI1 or Secure Gateway), compatible architecture, JetPack and accelerator
where specified, and write access to its folder. A Secure Gateway must also
have the manifest's storage volumes and size. The modal excludes a device
already on that version when its status is **not `drifted`**, streams are not
being replaced, and the saved version has no cameras. An in-sync device meets
that condition, but `updating`, `offline`, `unverified` or missing status may
also be excluded; exclusion does not prove sync. A drifted device, requested
stream replacement or saved cameras can still need redeployment. Explain the
specific exclusion or refusal, including read-only folders, mismatched hardware
or type, and existing version. If no eligible target remains, Deploy is disabled:
ask the user to choose or prepare an eligible device, and report no deployment.

Before confirmation, show which devices will change and explain the effects
of this version's settings, Workflow and model pins, services and software.
Deployment can discard unsaved device changes; it can replace streams when
**Deploy Streams** is chosen (off by default, and unavailable when the version
has no saved streams), or remove streams whose Workflows are absent from the
target version even when that option is off. It adds saved cameras and
overwrites same-name cameras. Included scripts may start on a target and
Vision Events backup settings may need separate permission. Offline devices
install after reconnecting; maintenance windows can defer installation, while
existing unapproved device changes can block deployment. Show stream removals,
camera overwrites, offline targets and any switch from a different manifest
before asking the user to confirm.

The device page's **Make This a Production Device** and **Change Version**
actions use a single-device modal instead of the board's bulk picker. It may
suggest another version of the current manifest, or the current version when
drifted. Check the displayed manifest and version, even when the action was
opened for a known device. Its accepted response contains `config` and
`deferred`; treat either result as pending until status confirms the version.

Read each device's `deployed` entry and `deferred` flag and every `failed`
entry from the board's bulk result. "Deploying" means writes were accepted;
it does not establish that the requested version is running. Report queued or
deferred devices as pending until a fresh Deployment Board or manifest detail
status shows the device in sync on that version. An offline, updating, drifted
or unverified status is not confirmation of installation. For a failed device,
report its error and address its access, config or compatibility reason before
another attempt. If the result is empty, unusable or ambiguous, do not blindly
repeat the deployment: inspect the per-device result,
`devices_get_config(device_id)` for active `manifest` and `pendingUpdates`, and
the app's per-device deployment status. A config that names the requested
version can still be pending installation. If status cannot be verified, tell
the user that installation remains unverified.

### Diagnose device issues after deployment

`devices_get_events(device_id, entity_type="stream", entity_id=..., dedupe=false)`
can read raw events for a known stream; the issue cards and alerts use a
different error predicate. A stream `INFERENCE_ERROR` whose description starts
with `HTTPCallErrorError(description='5xx Server Error: ... for url: https://`
and a hosted subdomain of `roboflow.com`, `roboflow.one` or `roboflow.eu` is
excluded from latest issue, issue count, fleet trend, activity and device-error
alert queries. A localhost or wrapped upstream 5xx, another host, or another
error shape remains eligible. An excluded hosted call alone does not prove a
device deployment fault, and its absence from issue views does not prove the
device healthy or its manifest installed. Inspect raw events and device state
when diagnosing; check the manifest status separately for deployment success.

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

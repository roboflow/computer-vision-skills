---
name: roboflow-cloud-storage
description: Use when connecting cloud storage (AWS S3 / S3-compatible or Google Cloud Storage) to Roboflow to mirror images and videos into a workspace — creating storage credentials, defining datasources (bucket-mirror configs), selecting objects with glob rules, validating access, and running/scheduling mirror jobs.
---

> **For agents:** This skill is authored in [`roboflow/computer-vision-skills`](https://github.com/roboflow/computer-vision-skills). If your client already has it loaded as a skill (for example from a Roboflow plugin), use that copy. The `skill://roboflow/<name>/SKILL.md` MCP resources serve the same skills for clients that don't have them loaded.

# Cloud Storage (Datasources & Credentials)

Mirror a cloud bucket's images and videos into a Roboflow workspace so new objects flow
in automatically. Two pieces work together:

- **Credential** — the secret Roboflow uses to reach the bucket (stored,
  masked server-side, reusable across datasources).
- **Datasource** — a *bucket-mirror configuration*: which bucket (via a
  credential), which objects (glob rules), and how they sync. "Datasource" is
  the user-facing name; the platform stores it as a bucket-mirror config.

> A datasource can import to the workspace root, a project dataset (`datasetId`),
> a root folder (`folderId`), or a compatible pair. The platform API supports these
> targets. Check the connected MCP tool schema before supplying `dataset_id` or
> `folder_id`; some MCP versions do not expose target arguments on
> `datasource_create`, `datasource_update`, or `connect_cloud_storage`. Use the
> signed-in `/{workspace}/settings/datasources` page when target selection is
> needed and the connected tools lack it. The app picker offers workspace,
> project, or root folder; the API also permits a compatible dataset/folder pair.
> Do not claim an MCP root import reached a specific project or folder.

> Only want to run a model/Workflow over the files and collect the outputs,
> without importing anything into Roboflow? That is batch processing — see the
> `roboflow-batch-processing` skill. Mirroring composes with it too: imported
> files become Asset Library images, and bulk predictions over them run as
> Asset Library batch processing jobs (same skill).

## Fast path — one call

`connect_cloud_storage` does the whole flow in one shot: (optionally) create a
credential, create the datasource, validate access, and start the first mirror
run. Prefer it for new setups.

- Reuse a credential: pass `credential_id` (from `credentials_list`).
- Create a new credential: pass `credential_name` + `credential_type` (the
  secret is collected securely out-of-band — see Security).
- Describe the datasource so it can be created first: `bucket_type` (`s3`/`gcs`),
  `bucket_name`, `region`, plus optional `mirror_configs` glob rules (see
  Datasources). The datasource must exist before anything can be validated or
  triggered — there is nothing to mirror without it.
- `trigger` (default true) starts a mirror run **only if validation passes**;
  triggering consumes credits. Before calling, identify the credential and
  datasource that will be created or reused, target workspace/project/folder,
  selected objects, overwrite and orphan-removal rules, any recurring schedule,
  and possible downstream screening or Workflow automation. Get approval for
  those shared changes and the paid run; pass `trigger=false` if a run was not
  authorized.
- Returns `{credentialId, credentialCreated, datasourceId, validation,
  triggered, batchIds?}`. If a new credential was created but a later step
  failed, you get `status: "partial"` with the ids. Inspect what was created;
  ask before any cleanup with `credentials_delete` / `datasource_delete`.

## Credentials

### Security — secrets never enter the chat
The secret (keys, service-account JSON, password) is collected **out-of-band**
via MCP elicitation, never as a tool argument and never in the transcript or
model context. `credentials_list` returns only masked, non-secret fields.
If your client can't elicit securely, the tool returns
`manual_entry_required` with a URL to create the credential in the app
(`app.roboflow.com/<workspace>/settings/datasources`), then call
`credentials_list` to get its id.

### Credential types

| `credential_type` | Provider | Secret fields collected |
|---|---|---|
| `IAM` | AWS S3 | `accessKeyId`, `secretAccessKey`, `sessionToken?` |
| `AssumeRole` | AWS S3 | `roleArn`, `externalId`, `sessionName?` |
| `AssumeRoleWithWebIdentity` | AWS S3 | `roleArn`, `webIdentityAudience`, `webIdentityRoleArn`, `externalId`, `sessionName?` |
| `gcs` | Google Cloud Storage | `projectId`, `credentialFile` (full service-account JSON) |
| `usernamePassword` | S3-compatible | `username`, `password` |
| `apiKey` | S3-compatible | `apiKey` |

> **AWS PrivateLink (`require_vpce`)** requires an
> `AssumeRoleWithWebIdentity` credential; the server rejects the datasource
> otherwise.

## Datasources

Choose the import target before creating or changing a datasource. Where the
connected tool offers `dataset_id` and `folder_id`, these map to the API's
top-level `datasetId` and `folderId`. Omission on create means a workspace-root
target; omission on update preserves that field. On update, an explicit empty
string clears the corresponding target. Read the saved datasource afterward to
verify its effective target, especially when changing just one field. A
`datasetId` must belong to this workspace; a `folderId` must be a root folder in
this workspace. If both are given, the dataset must be in that root folder's
hierarchy; a workspace-root dataset cannot be paired with a folder. The actual
destination is the dataset's own folder when a dataset is specified, otherwise
the supplied root folder. With FolderPermissions enabled, create or target update
requires write access to that destination folder unless the actor has effective
all-folder access. A workspace-root destination has no folder write check.

An admin flag or bare owner role is not an all-folder bypass. Broad access
requires an explicit user grant or an effective role in
`rolesWithAllFolderAccess`; a personal custom role can override a base role,
and an auth-group-only custom role does not grant a workspace-wide folder list.
Otherwise an unrestricted open folder chain or the applicable explicit or
inherited ACL must allow the action. Disabled FolderPermissions bypasses that
folder ACL. Use `folders_list` when selecting a folder target, but its returned
`id` proves list visibility, not read or write permission. An empty or omitted
folder, 403, or access-shaped 404 can reflect an ACL or key scope. Report the
specific access limit and ask an authorized member for the needed destination
write grant or credential-scope review; do not switch credentials, silently
change target, or retry unchanged. A member grant cannot expand a scoped key.

### Bucket
- `bucket_type`: `s3` or `gcs`
- `bucket_name` (no scheme/path), `region` (e.g. `us-east-1`)
- `endpoint`: custom URL for S3-compatible providers (S3 only)

### Mirror rules (`mirror_configs`)
Optional list; omit to mirror the **whole bucket** with default settings. Each
rule selects a subset and controls sync behavior:

- **`glob_patterns`** (list) — the key field. Selects objects, e.g.
  `["images/**/*.jpg", "batch-*/**"]`. Set it to avoid importing unwanted files
  or to split a bucket into multiple rules. Omit only when you truly want
  everything.
- `glob_file_path` — alternative: path to a manifest file in the bucket whose
  lines list object paths to import.
- `id` — rule id (auto-generated; pass an existing id on update to edit in place).
- `settings` (omitted keys use server defaults):
  - `removeOrphanedSourcesWhenDisappeared` (default true) — delete mirrored
    images when the source object is removed.
  - `namingStrategy` (`fullPath`|`fileName`|`eTag`|`metadata`, default
    `fullPath`); `namingStrategyMetadataKey` required when `metadata`.
  - `updateImageWhenNewer` (true) / `updateImageStrategy` (`overwrite`).
  - `updateMetadataWhenNewer` (true) / `updateMetadataStrategy`
    (`mergeBucketWins` default; also `overwrite`|`merge`|`mergeUserWins`|
    `untilFirstChange`|`append`).
  - `runScheduledEvery` (hours, default 0 = off) — >0 enables a recurring mirror
    (fixed 24h cadence today; only on/off is honored).

## Lifecycle & validation

1. **Create** (`datasource_create`, or `connect_cloud_storage`). Nothing is
   mirrored yet.
2. **Validate** (`datasource_validate`) — checks `listFiles`, `headFile`,
   `getFile`, and per-rule `headGlobFile`; returns `{checks, errors}`. Run it to
   self-diagnose a bad credential/bucket **before** triggering.
3. **Trigger** (`datasource_trigger`) — starts the mirror job at its persisted
   target; it does not take a new destination or repeat the create/update folder
   write check. Read the saved target and mirror rules before approval.
   **Consumes compute/storage credits.** Returns `{batchIds}`. If
   the trigger response is lost, inspect saved config and jobs before another
   trigger; do not start a duplicate run blindly.
4. **Poll** (`datasource_job_get(config_id, job_id)` with a `batchId` as `job_id`) — `status`
   (running/completed/failed), per-stage `counters`, `errors`, timestamps.

### Images held for screening

For a datasource covered by an On Upload screening automation, new images and
overwrites with changed pixels are held until its Workflow allows or redacts
them. A changed-pixel overwrite detaches the prior Source from the bucket path;
if screening rejects the replacement, that path can have no Source. An
overwrite with unchanged pixels can update the existing Source in place.

A completed mirror run can precede screening verdicts. Call
`datasource_job_get(config_id, job_id)` with the datasource id and a `batchId`
from `datasource_trigger`. In `counters.INGEST_FILE.meta`,
`imageHeldForScreening` counts images held in this run, including changed-pixel
overwrites; `imageScreeningSkipped` counts object versions an earlier sync
already held that remain pending or were rejected. Neither counter is a count
of available Sources. Check screening verdicts before treating held images as
available.

An On Sync automation may run a batch Workflow after the mirror. Its job waits
for eligible new-image verdicts and search indexing, and can fail if no
eligible images are admitted. It does not wait for held overwrites. Check the
batch job separately from the mirror run before reporting its outcome.

### Videos held for screening

On a datasource with upload screening, a completed mirror run can precede the
verdict and Source publication for a mirrored video. A held video remains
pending and unavailable as a Source. Read
`counters.INGEST_FILE.meta.videoScreeningSkipped` for unchanged video bytes
that an earlier run held and that remain pending, were rejected, or failed
permanently. This is a skip count, not a count of published Sources or new
screening verdicts. When the upload ID is known, call
`video_upload_status(video_id)` to check that video's status; wait for `uploaded`
and use its final `videoId` before treating it as an available Source. A failed
status does not publish a Source.

If the footage at a bucket path changes, the mirror creates a new upload record
for the new bytes. Existing Source links and annotations still refer to the
original footage. A changed video held before its verdict is discarded for a
later sync to ingest the new bytes. Do not treat an unchanged held or permanently
failed version as a new upload merely because another mirror run completed.

**Update** (`datasource_update`): only fields you pass change; to change the
bucket pass `bucket_type` + `bucket_name` + `region` together. A target change
revalidates the effective dataset and folder combination and destination write
access. Check the returned config before triggering; if a write is refused or
its outcome is uncertain, read the saved config before any retry.
**Delete** (`datasource_delete`): removes the config, **not** already-mirrored
images. Deleting a credential still referenced by a datasource makes its runs
fail.

## MCP Tools Available

| Tool | Purpose |
|------|---------|
| `connect_cloud_storage` | End-to-end: credential + datasource + validate + first run |
| `credentials_list` | List masked cloud-storage credentials |
| `get_aws_storage_credential_setup_link` | Get a Roboflow app link for AWS storage credential setup; enter secrets in the app |
| `credentials_delete` | Delete a credential |
| `datasources_list` / `datasource_get` | List / inspect datasource configs |
| `datasource_create` / `datasource_update` / `datasource_delete` | Manage a datasource |
| `datasource_validate` | Check bucket access before a run |
| `datasource_trigger` | Start a mirror run (consumes credits) |
| `datasource_job_get` | Poll a mirror run's status and counters, including skipped screened videos |
| `video_upload_status` | Check a known mirrored video upload ID for its final status and video ID |

## Related Pages

- `skill://roboflow/roboflow-data-management/SKILL.md` — video availability and what to do with mirrored images (tags, splits, versions, search)
- `skill://roboflow/roboflow-product-navigation/SKILL.md` — the app's `settings/datasources` page

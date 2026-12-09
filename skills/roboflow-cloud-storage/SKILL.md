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

> Imports land at the **workspace** level. The datasource API cannot target a
> specific project/dataset today.

> Only want to run a model/Workflow over the files and collect the outputs,
> without importing anything into Roboflow? That is batch processing — see the
> `roboflow-batch-processing` skill. Mirroring composes with it too: imported
> files become Asset Library images, and bulk predictions over them run as
> Asset Library batch processing jobs (same skill).

## Fast path — one call

`connect_cloud_storage` does the whole flow in one shot: (optionally) create a
credential, create the datasource, validate access, and start the first mirror
run. Prefer it for new setups.

Before confirmation, identify the credential to reuse or create, bucket and
glob scope, datasource and shared mirror settings to create, and whether the
default `trigger=true` will start a paid run that can add, detach or remove
workspace Sources. Obtain approval for that concrete setup and run.

- Reuse a credential: pass `credential_id` (from `credentials_list`).
- Create a new credential: pass `credential_name` + `credential_type` (the
  secret is collected securely out-of-band — see Security).
- Describe the datasource so it can be created first: `bucket_type` (`s3`/`gcs`),
  `bucket_name`, `region`, plus optional `mirror_configs` glob rules (see
  Datasources). The datasource must exist before anything can be validated or
  triggered — there is nothing to mirror without it.
- `trigger` (default true) starts a mirror run **only if validation passes**;
  triggering consumes credits.
- Returns `{credentialId, credentialCreated, datasourceId, validation,
  triggered, batchIds?}`. If a new credential was created but a later step
  failed, you get `status: "partial"` with the ids so you can clean up with
  `credentials_delete` / `datasource_delete`.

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
  - `removeOrphanedSourcesWhenDisappeared` (default false) — remove an orphaned
    mirrored Source after its bucket path is removed or detached when enabled.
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
3. **Trigger** (`datasource_trigger`) — starts the mirror job; **consumes
   compute/storage credits**. Returns `{batchIds}`.
4. **Poll** (`datasource_job_get(config_id, job_id)` with a `batchId` as `job_id`) — `status`
   (running/completed/failed), per-stage `counters`, `errors`, timestamps.

### Images held for screening

With an active On Upload screening gate, a new image without an eligible
same-scope reusable Source is held until its Workflow allows or redacts it;
rejected images never become Sources. Reuse checks workspace, visibility,
folder and restrictions, not just matching pixels. When
`updateImageWhenNewer` ingests changed bytes and the pixels change, an
overwrite detaches the prior Source from the bucket path. The datasource's
`removeOrphanedSourcesWhenDisappeared` policy (default false) determines
whether a detached Source is cleaned up; inspect the saved rule with
`datasource_get` before predicting deletion. Even when enabled, cleanup deletes
only a mirror-created Source without another bucket, Project or Dataset link;
an adopted upload is untracked from this bucket, not deleted. Existing links
and annotations are not evidence that the new path was accepted. Rejection can leave the path with no Source. Unchanged pixels can
update the Source in place.

A completed mirror run can precede screening verdicts. Call
`datasource_job_get(config_id, job_id)` with the datasource id and a `batchId`
from `datasource_trigger`. In `counters.INGEST_FILE.meta`,
`imageHeldForScreening` counts images held in this run, including changed-pixel
overwrites; `imageScreeningSkipped` counts object versions an earlier sync
already held that remain pending or were rejected. Neither counter is a count
of available Sources or a live verdict count. Check individual verdicts with
`images_screening_status(image_id)` only when an authoritative held ID is
available. If IDs are absent, report per-image outcomes as unverified rather
than inferring rejection from the counters or repeating the mirror run.
For Sources tagged as new for this run, compute the tag as `bucket-sync-new-`
plus the first 16 hex characters of SHA-1 of the returned `batchId`, then page
`images_workspace_search(query='tag:"<tag>"')` and retain the returned Source
IDs. This tag is for On Sync new-image selection, not changed-pixel overwrites; an
empty search can also mean indexing is pending. Verify an identified Source's
visibility and intended Project or Dataset membership separately before using
it. If no authoritative Source ID is available, report current availability
as unverified instead of guessing from a filename or mirror count.

An On Sync automation may run a batch Workflow after the mirror. A held
changed-pixel overwrite is not selected by that run; a later changed path
with no Source is treated as a new-image hold and its On Sync task may await
the verdict. If no tagged new Source or promotable hold remains, no job is
launched. If a task was launched and all its awaited holds are rejected, its
`waitForScreening` step fails before a durable batch job is registered. Check
the pipeline task with `batch_processing_asset_library_task_get(task_id)` or
`async_tasks_get(task_id)` when its ID is available; after registration, use
`batch_processing_job_get(job_id)` for the durable job. A missing job alone
does not identify the cause: entitlement, automation or key availability may
also prevent launch. If no task or job can be correlated, say the On Sync
outcome is unverified. Mirror completion alone does not prove batch success.
Do not rerun a completed mirror just because screening is pending.

If a late verdict for an older held version attaches it to a path whose bucket
object has since changed, read `datasource_get(config_id)` and check the matching
rule's `updateImageWhenNewer` before proposing a new
sync. Only when it permits ingesting the newer bytes can that sync reconcile
the path; with updates disabled, another sync keeps the older Source and cannot
fix the mismatch. Check the prior run, task, current path and available per-item
verdicts first. Before recommending or triggering a manual resync, explain
that it can consume credits and add, detach or remove mirrored Sources, and
obtain the user's approval. Do not repeat a completed run merely because a
verdict is pending.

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
bucket pass `bucket_type` + `bucket_name` + `region` together.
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
| `images_screening_status` | Check a known held image ID's verdict; an absent ID leaves the individual outcome unverified |
| `batch_processing_asset_library_task_get` / `async_tasks_get` | Inspect a known On Sync pipeline task before a durable batch job exists |
| `batch_processing_job_get` | Inspect a registered On Sync batch job by its returned job ID |
| `video_upload_status` | Check a known mirrored video upload ID for its final status and video ID |

## Related Pages

- `skill://roboflow/roboflow-data-management/SKILL.md` — video availability and what to do with mirrored images (tags, splits, versions, search)
- `skill://roboflow/roboflow-product-navigation/SKILL.md` — the app's `settings/datasources` page

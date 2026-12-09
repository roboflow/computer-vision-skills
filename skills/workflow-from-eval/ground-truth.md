# The test suite and the answer key

The user reviews; you label. Their job is to correct and confirm, not to fill in a form. Grow
the suite by adding examples and correct labels in place with `workflow_evals_cases_replace`.
When the user explicitly replaces an image, create its replacement Case first, then remove the
old Case as described below.

## Reuse before create

The suite belongs to the job, not to the session. Before creating anything, look for
`<slug>-eval` with `workflow_evals_list` and read it with `workflow_evals_get`. If it exists,
reuse its Spec and Dataset, add this session's examples to it, and register it in
`created.json` as `pre-existing: true` so cleanup never touches it. Only create a new suite
for a new job.

## Getting examples

Target 30 to 60 examples that cover every answer value and the hard transitions. Fewer than
20 makes the search noisy; say so.

| Source | How |
| --- | --- |
| Video file | `ffprobe` for duration and fps. Extract with `ffmpeg -vf fps=<r>,scale=960:-1` into `frames/`. Pick `r` so you land between 30 and 60 frames; for a 26 s clip that is 2 fps, for a 131 s clip 0.4 fps. Name frames with a zero-padded index so ordering is stable, and keep `frames/index.json` (name to seconds). |
| Folder of images | Use them as-is. Downscale anything above 1920 px on the long side before upload. |
| Roboflow project | `workflow_evals_cases_import` with a dataset source (`project:read`, `image:read`). Imported Cases start incomplete. |
| Workspace images or Universe | `images_workspace_search` / `universe_dataset_images_search`, then `cases_import` with a source, or download and upload. |
| URLs | Download into `frames/` first. Case inputs must be uploaded artifacts, never URLs. |

### Search an existing suite

Use `workflow_evals_datasets_search(eval_dataset_id, query=...)` to find Cases by
saved ground truth, completeness or slices, or by semantic text and Source
metadata. Source and semantic filters only match Source-backed Cases and also
need `image:read`; ground-truth filters include artifact-only Cases. Keep query
and limit fixed while following `nextCursor`, even after an empty page. Restart
without a cursor on 409. `total: null` means unknown. This read does not execute
Workflows or generate embeddings.

### The contract comes first

Write the Dataset's `ground_truth_contract` (and which fields are `optional`) before the
first `cases_create`. `workflow_evals_datasets_update_contract` validates every existing Case
as if it were complete, so a Dataset holding a single draft Case refuses any migration
("groundTruth.x is required by the Dataset contract"). If you must migrate anyway: complete
every Case (placeholders on the fields that will become optional), migrate, then replace
those Cases without the placeholders.

### Uploading local files into the suite

Before a bulk upload, tell the user how many images will be uploaded and that this will add
stored artifacts and draft Cases to the Eval Dataset (existing or new). Workspace screening
may refuse an image or save a redacted version. Obtain approval for that bulk upload before
starting it; approval of the Goal Card alone does not approve the upload. Screening reads the
workspace gate but this flow does not change its settings.

For each approved image:

1. Call `workflow_evals_case_assets_upload(eval_dataset_id, asset_name, content_type,
   expected_size, idempotency_key)` with a new UUIDv4 key for this upload intent. Save the
   returned `uploadId` and key. Supported `content_type` values are `image/jpeg`, `image/png`,
   `image/webp`, and `image/gif`; the declared type and exact byte size must match the file.
   The optional `role` can be omitted. Its `artifactId` is still pending and is **not** Case
   evidence. Omitting the key generates a fresh one, so supply and keep one for recovery.
2. HTTP `PUT` the bytes to the returned short-lived `uploadUrl` with exactly the returned
   `requiredHeaders` (including `x-goog-if-generation-match: 0` and `Content-Type`). Do not
   repeat a PUT blindly after a lost response: the generation-match header may refuse it.
3. Call `workflow_evals_case_assets_upload_complete(eval_dataset_id, upload_id=<uploadId>)`.
   Only a successful completion with a ready `artifactId` makes the stored image eligible
   for a Case. Screening may have saved redacted pixels in place of the original. A successful
   PUT or the pending artifact ID from upload preparation is insufficient. Without an active
   workspace screening gate, completion still validates the image and stores the original.
4. Create a draft with `workflow_evals_cases_create(eval_dataset_id, name,
   inputs={<declared image input>: {"artifactId": <completion artifactId>}},
   ground_truth=<draft answers or {}>, ground_truth_state="incomplete", slices=...,
   idempotency_key=<new Case-create UUIDv4 key>)`. Use the Dataset's declared input name,
   not a hard-coded `image`; `name`, `inputs`, and `ground_truth` are required. Preserve the
   exact request and its key for a same-request replay. `ground_truth_state` defaults to
   `complete` when omitted, so set it explicitly for drafts; `slices` is optional. A new
   Case creation is a separate operation from retrying upload completion.
5. Read the created Case with `workflow_evals_cases_get(eval_dataset_id, case_id=<returned id>)`.
   Match `inputs[<declared image input>].artifactId` to the completed artifact ID and use
   the matching `readCapabilities` entry's short-lived `url` to inspect the **stored** pixels.
   Refresh the Case read when the URL expires. Base ground-truth review, contact sheets and
   conclusions on those stored pixels. If screening changed pixels that matter to the answer,
   tell the user and review the answer against the saved version. If it cannot be inspected,
   explicitly tell the user that the saved input was not verified and do not claim the local
   original is what the Eval will score. Keep an inaccessible or unusable stored image
   incomplete until it can be reviewed or explicitly replaced. If redaction makes the saved
   pixels unsuitable, ask for a suitable replacement image. After approval, complete its new
   upload, read the current Case and use `workflow_evals_cases_replace` with its `revision` to
   replace that Case's input artifact while preserving the other fields and leaving ground truth
   incomplete. Re-read and review the replacement's stored pixels, then get the user's answer-key
   confirmation before marking the Case complete. If no replacement is available, disclose the
   unresolved Case and ask the user whether to remove it from the live Dataset before a whole-suite
   Run; do not score its old or redacted pixels as an approved example. A narrower Run using only
   existing ready Cases needs the user's approval and must be reported as narrower.

Check `details.reason` on a failed completion:

| Status and reason | Recovery |
| --- | --- |
| 503 `screening_failed`; 409 `completion_in_progress` | Retry **completion** with the same `upload_id` after the transient failure. Screening failure stores nothing. |
| 422 `screening_rejected` | Nothing was stored. Correct or replace the refused image and start a new upload with a new Idempotency-Key. Retrying the rejected upload or key cannot bypass the refusal. |
| 422 `screening_unsupported_media` | Replace an animated GIF or PNG with a single-frame image; start a new upload and key. |
| 413 `screening_image_too_large` | Reduce the image to fit screening; start a new upload and key. |
| 409 `stored_before_screening` | The earlier unscreened store cannot be accepted as screened Case evidence; start a fresh upload and key under the current gate. |

For a lost PUT or completion response, call completion again with the **same** `upload_id`.
The API reconciles an already accepted store and returns its stable `artifactId` without
screening or publishing the image again. If staging is unavailable and no accepted artifact
can be reconciled, check the cause and start a fresh upload with a new key; do not retry that
completion indefinitely. For a 400 size, content-type, or decoded-image mismatch, correct
the bytes or declared metadata through a new upload intent and key. Do not retry unchanged
completion. There is no public Case-asset listing endpoint to resolve an uncertain upload.
These completion and screening outcomes follow the API's
`workflowEvalsArtifactService.ts` and the MCP
`workflow_evals_case_assets_upload_complete` contract.

If Case creation has an uncertain response, keep its original key and exact request. Page
`workflow_evals_cases_list` with fixed filters and each `nextCursor` for a possible Case;
on a 400 with `details.restart: true`, restart with the same filters and no cursor. Then use
`workflow_evals_cases_get` on a candidate ID to verify its input `artifactId`; list
summaries alone do not include inputs.
A missing list entry or a direct Case 404 can mean inaccessible media, not absence. Replay
the exact `workflow_evals_cases_create` request with the original key if needed, then read
the returned Case ID. Never issue a new Case-create key merely because a response was lost:
that can duplicate the example.

Do this with a helper and subagents, not by hand:

1. Write `put.sh` in the working folder: a `curl -X PUT` of a file to a URL with exactly the
   returned headers, printing the HTTP status.
2. Delegate batches of about 10 images to subagents, each working one image start-to-finish
   (signed URLs expire in 15 minutes) and writing `cases/batch-N.json` (file name, uploadId,
   upload and Case-create keys, completion artifactId, Case id, name, stored-image review
   status). Never record a refused or unresolved upload as a Case. Five parallel batches did
   52 frames in 6 minutes with no failures in one run; do not assume that rate or outcome.
3. Merge accepted Cases into `cases/all.json`. Page `workflow_evals_cases_list` and reconcile
   Case IDs with the registry; inspect Cases with `cases_get` where identity or stored image
   must be checked. List summaries do not contain input artifact IDs. Exclude refused or
   unresolved uploads from the suite count, answer key and later comparisons. Tell the user
   how many requested examples remain unavailable and whether the target coverage was met.
   If all proposed uploads are refused, create no Cases from them and request corrected or
   replacement images. Existing ready Cases from other sources may still be usable. Check
   `workflow_evals_datasets_get(eval_dataset_id).groundTruthCompleteness.completeCaseCount`
   and, when access or identity matters, page `workflow_evals_cases_list` with
   `ground_truth_completeness="complete"` and inspect relevant Cases. Count existing Cases
   separately from refused new uploads; the unfiltered Case count includes incomplete drafts.
   Before promising a Run, check the saved Spec's checks and the actual Case selection.
   `workflow_evals_runs_start` omits `case_selection` to select all Cases; an explicit selection
   needs at least one `caseId`. If the selection resolves to zero Cases, the API returns
   `EVAL_NOT_READY`. For a Spec with ground-truth checks, the default Run behavior skips
   incomplete selected Cases and reports `skippedCaseCount`; if none selected are complete,
   it returns `EVAL_NOT_READY`. Inspect that count in the Run result rather than treating
   every selected Case as scored. An internal run started with
   `incompleteCases="reject"` gets `EVAL_NOT_READY` if **any** selected Case is incomplete;
   this is not a public MCP Run argument. A Spec without ground-truth checks can run incomplete
   selected Cases, although these are not approved answer-key examples. For that Spec, an
   omitted selection includes unusable or unverified incomplete Cases too; select only
   reviewed, usable Cases or correct the Dataset before starting a Run. If no reviewed,
   usable Cases remain for this guide's ground-truth suite, ask for corrected images instead
   of claiming the suite meets its target. If access prevents verification, report the
   eligible count as unverified rather than promise that a Run can start.

Case order in the UI is creation order, so parallel batches interleave frames; upload
sequentially when the order matters to the user, or say the UI order is not the video order.
Signed URLs and `requiredHeaders` may pass through the helper's arguments. They never go into
a file you keep, into the report, or into a message to the user.

### Previewing before the suite exists (Phase 2)

`workflow_specs_run` needs a public URL or base64. For a local frame use `media_upload`, the
PUT it describes (`x-goog-content-length-range`), and `media_upload_finalize`; the returned
`url` goes to `workflow_specs_run`. The upload contracts differ from Case uploads, so do not
reuse one helper for both.

## Drafting the answer key

Do not ask the user to label from zero. Draft, then let them correct.

1. Get a candidate answer per example from the first Workflow. Once the Cases exist (as
   drafts) and the Eval is created, `workflow_evals_case_preparations_start` runs the Eval's
   subject on every Case (52 frames in 44 s); `workflow_evals_case_preparations_cases`
   returns one signed `readUrl` per Case and no values, and its listing exceeds the tool
   result limit above ~40 Cases. Read it from the saved file with a script that downloads
   each artifact (the record is the Workflow's output list) and writes
   `c02-draft-outputs.json`; never paste the listing anywhere.
2. **Look at every stored Case image yourself**, using the `workflow_evals_cases_get` read
   capability above (a 12-tile sheet reads fine), and correct the draft where the Workflow is
   wrong. Local frames are only preparation material; screening may have redacted the saved
   input. If a stored image is inaccessible or unusable, disclose that limit and keep its
   review open. Your corrected draft is what the user reviews. The first Workflow's errors
   are exactly what the search must learn to fix; if they leak into the answer key the search
   optimizes toward them.
3. If the first Workflow cannot run (a provider is down, a model will not load), draft from
   your own visual review and say so in the review message and the report.
4. Mark uncertain examples: transition frames in a video, occluded objects, ambiguous counts,
   possession on wide shots. These are where the user's judgment matters most.
5. Save the draft as `answer-key-draft.json` (name, time, each answer, note, review status)
   before asking. Distinguish agent-drafted, uncertain, and user-confirmed answers; record
   which answers and rules the user confirmed rather than claiming every tile was reviewed.

## The review: uncertain examples first, full suite available

Show a small selection of uncertain examples first and ask a concrete rule question with a
recommendation: "Does re-seating an already connected bar count as connecting or placing?"
Keep the full suite available as readable contact sheets or a navigable grid.
For an app link to a saved Case, prefer an app URL returned by the API. Otherwise, with the
actual workspace slug, Eval `url` slug and Case `id`, use the current Dataset route
`https://app.roboflow.com/<workspace>/workflows/evals/<evalUrl>/dataset?case=<caseId>`
(URL-encode the identifiers). The Case's short-lived artifact read URL is for inspecting
pixels, not an app navigation link.

Use `draw-vision` as routed in `SKILL.md` for media annotations. Make Case ids, video
timestamps, proposed answers, and review status readable. Scalar/classification answers need
captions, not invented boxes or masks; use geometry only when present in the ground truth.
Inspect the rendered output for legibility. Display it in the conversation when supported;
otherwise attach or open the saved artifact. If the skill is unavailable, use simple media
with adjacent text captions. Keep artifacts under `review/` for the report.

In the message, for video, group contiguous frames with the same answers into **ranges**:
`f_000 to f_017: phase=empty, done=false`, with the `?` frames listed separately. For a
folder of unrelated images, one row per example. Keep it under 60 rows; paginate otherwise.

Ask the user to flag corrections and explicitly confirm the proposed answers and rules
before marking Cases complete. Silence or an unmentioned tile is not approval. A confirmation
of the full draft is sufficient; do not require a separate response for every tile.

Apply corrections with `workflow_evals_cases_replace` (full replacement: send name, inputs,
ground truth, slices, ground-truth state, and the current `revision`; delegate
batches of 15 to subagents from a `cases/replace-*.json` file). When the user's corrections
imply a different rule ("possession on close-ups too"), update the Goal Card wording, relabel
every example the rule touches, and show the affected answers for confirmation. Keep
unconfirmed proposals `incomplete`; set `ground_truth_state: "complete"` after confirmation.

When the user explicitly asks to replace an example with a different image, upload and
complete the new image under the rules above, then create its replacement as an `incomplete`
Case. Verify its stored pixels and get its current Case detail. Only after the replacement
exists, delete the old Case with `workflow_evals_cases_delete(eval_dataset_id, old_case_id,
revision=<current old Case revision>)`. Re-read and resolve a stale revision (412) before
retrying. A deletion changes the live Dataset; Runs that already froze the old Case remain
readable. If deletion cannot be completed, report that both Cases remain and do not score
them as one replacement. Keep both Cases only if the user asked to add another example.
Correct mislabeled Cases in place with `cases_replace` instead of deleting them.

## Slices

Add a slice per answer value (for labels and booleans), one for "not applicable" examples
(`no-scoreboard`), a `transition` slice for frames within one step of a label change, and a
slice per source (`video-1`, `video-1-dense`, `shift-b`) so later additions can be reported
separately. `workflow_evals_results_overview` and `workflow_evals_results_compare` accept
slice filters.

## Shared failures are answer-key suspects

After round 1, list the examples that every gate-passing candidate gets wrong. Send them as a
sheet using `draw-vision`, with the key's answer and actual candidates' answers on each tile.
Shared misses warrant review, not an automatic key change. Confirm any correction with the
user and apply it with `cases_replace`; the next Run
scores everyone on the corrected suite (and re-executes everyone, since the snapshot changed).

## Growing the suite

The suite grows in four moments, all with the same draft-review-confirm-complete flow:

- **Coverage.** An answer value with fewer than 5 examples: first sample the same source more
  densely around those moments (1 fps in the windows that contain them added 25 frames and
  took celebration from 3 to 8), then ask for media that contains it.
- **Validation (Phase 5).** Examples from a source the search never saw, tagged with their own
  slice. The champion must win on the whole grown suite.
- **Corrections.** Shared failures and the user's later observations, in place.
- **After the session.** A production miss becomes a new example. Tell the user this at the
  end: the suite is the regression test for every future version of the Workflow.

Never split the suite into search and holdout halves. Validation is new examples, or an
honest statement that there were none.

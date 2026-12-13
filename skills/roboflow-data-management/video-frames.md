# Video frames in the signed-in Agent

Open the signed-in Roboflow Agent at `https://app.roboflow.com/{workspace}/agent`
with the user's actual workspace URL. Its `videos.sampleFrames` and
`videos.extractFrames` actions are available in Agent mode when the workspace
feature and permissions allow them. They are **not MCP tools**: MCP
`media_analyze(url, media_type="video")` analyzes a short video,
`media_trim(video_asset_id, start_seconds, duration_seconds)` makes an analyzable
clip, and `annotation_editor_open` opens **images** for labeling. None accepts
`videos.sampleFrames` or `videos.extractFrames` inputs. MCP `agent_chat` uses the
API Agent tool set, not this signed-in `videos` module. MCP
`autolabel_preview` also takes an image, never a video.

Use the visible, uploaded canonical video ID from the signed-in Agent's
`images.search({mediaTypes:['video']})` result or a completed upload's final
`videoId`/`videoAssetId`. A staged, screened, missing or inaccessible video is
not ready. If several videos or destination Projects match the user's request,
ask which one they mean before using an ID. For an Action Recognition Project or
a request about actions over time, keep the original video and use video segment
operations; frame extraction does not preserve temporal labels.

## Look at frames, or save a small sample

`viewMedia({videoAssetId})` shows sampled frames to the Agent without saving
them as reusable images. Pass exactly one of `url`, `imageId`, or `videoAssetId`;
for an Asset Library video use `videoAssetId`. Optional `startSeconds` and
`endSeconds` narrow the preview. A whole video shows at most 24 spaced frames;
a bounded window gets its own sample. The result can have `status:"success"`
**and** `partial:true`: after a timeout or abort with at least four frames, it
also reports `plannedFrameCount` and `coveredUntilSeconds`. Those frames cover
only through that offset. For a bounded window, if more viewing is needed, call
`viewMedia` again with `startSeconds` equal to `coveredUntilSeconds` and the same
`endSeconds`. Do not describe the unseen remainder or mistake `status:"success"`
for complete coverage when `partial` is true. A failed or unavailable preview
contains no reliable frame evidence; correct the source or choose a smaller
window before claiming to have seen it.

For reusable stills to test a Workflow image input in the signed-in Agent, call
`videos.sampleFrames` with the canonical `videoId`. Omit `frameCount` for three
evenly spaced stills, or set an integer from 1 to 8. Alternatively pass
`timestampsSeconds` with one to eight finite, nonnegative offsets **instead of**
`frameCount`. Duplicate offsets are removed and processed in ascending order;
`requestedFrameCount` reflects the distinct offsets. Every chosen offset must
be before the probed duration, or no sampling runs. The returned
`requestedTimestampSeconds` is the requested source offset; the decoded frame
may be adjacent. If the source has fewer native frames than the requested count,
the result can contain fewer stills even with `status:"success"`; report the
actual number rather than saying all requested moments were saved.

A `success` result's `frames[].imageUrl` values are saved conversation-media
images, not Project images or inference results. Use those URLs as image inputs
to a separately authorized Workflow test, and inspect the Workflow results.
For `partial`, only the listed URLs were saved and remain usable; explain the
requested versus saved count and the missed coverage. A timeout or `error` with
no URLs gives no reusable stills. `not_found` needs a visible uploaded video;
`usage_blocked` needs the workspace usage issue resolved. Sampling needs access
to the conversation and video, `manage_workflows` permission, the feature, and
available Agent usage. Neither a complete nor a partial still sample proves temporal
behavior or full-video analysis. Check existing conversation media before
requesting the same sample again.

## Extract images into the Asset Library or an image Project

Use `videos.extractFrames` only when the user wants frames saved for an Eval,
labeling or training. Choose **exactly one** destination: `destination:"workspace"`
for Eval images in the workspace Asset Library, or `projectId` for an existing,
writable image Project for labeling or training. Resolve the Project with
`projects.list`; do not create one solely for an Eval. The source video stays
in the Asset Library. Extraction can create Asset Library Images carrying the
source video's media access tags and, for a Project destination, a batch and
Project membership. It can reuse existing Images, hold new ones for screening,
and consume image-mutation billing. It does not change the original video or
project settings. Before starting, identify the video, destination, time range,
estimated frame volume and any subsequent labeling or inference the user
actually requested. Honor a specified sampling choice; otherwise choose a
count from clip duration, motion, visual variety and labeling goal rather than
using a fixed default. Explain the chosen count or rate and obtain the user's
extraction intent; confirm bulk or paid work before dispatch.
Access requires `dataset.upload`, video visibility, destination folder write
access for a Project, the frame-extraction feature, and available billing.

Pass exactly one sampling mode with `videoId`: `frameCount` is an integer 1–1000
and samples evenly from available native frames in the requested interval (so
fewer source frames can yield fewer images); `framesPerSecond` is greater than 0
and at most 60, with its effective rate capped by the video's native frame rate.
At the native rate, a bounded range selects every source frame in it.
There is no default extraction mode or count. Optional nonnegative
`startSeconds` and positive `endSeconds` apply to **either** mode;
an omitted start begins at zero, while `endSeconds` is exclusive, must exceed
the start, and omission means the video's end. One range may produce at most
1,000 frames. An interval with no native frames can queue and then fail with
`empty_range`; narrowing or shifting the range needs the user's direction.
Avoid promising the dispatch estimate as an
actual count: the worker probes the real timeline and can adjust it or fail.

A `queued` response contains `taskId`, canonical `videoId`,
`expectedFrameCount`, and, for a Project, its `projectId` and possibly
`projectUrl`. It means only that an Activity Center task was created. Wait for
the outcome of that `taskId` before claiming frames were saved. On completion,
read the event's actual `framesExtracted` and `extractedImageIds` when available, then
inspect the destination batch or Asset Library Images. The returned IDs are
the Images available at completion, including reused Images; `framesExtracted`
also counts frames held for screening. If `extractedImageIds` is present but
empty, **no extracted Images are currently usable**, even when `framesExtracted` is
positive. If the card reports that all counted frames await screening, tell the
user that none is available yet. Verify a later screening verdict and Image
availability; do not open an editor, run a Workflow on those frames, or extract
them again automatically. A rejected held frame never becomes an Image. If an
older completed event omits `extractedImageIds`, availability is **unknown**,
not zero: resolve visible
Images and later screening verdicts at the destination before using any ID.
If it omits `framesExtracted`, verify the actual count there rather than
substituting the dispatch estimate. Use only verified, currently available
image IDs, rather than the queued estimate or video ID, for an editor or
Workflow.

For a Project, the Activity Center card points to its verified
`/{workspace}/{project}/annotate` page; if the card has no URL, resolve the
current Project slug before constructing a link. For workspace output, use the
Asset Library at `/{workspace}/asset-library`. Never turn a bare `projectUrl`
slug into an unverified link. Before offering to open a Project batch for
labeling, check that its image Project type is supported by the signed-in
`annotation-editor.open`, that the user has editor write permission
(`update_label` for classification, `dataset.annotate` for other supported
types) and write access to its folder. Extraction's `dataset.upload` permission
does not grant editor access. Resolve the canonical `projectId`, then call
`annotation-editor.list-batches({projectId})` for a current `batchId` or
`jobId`. An unassigned batch also requires `view_all_jobs`; users without it
see only their assigned jobs. The list excludes empty batches and can be
truncated. If it returns no eligible batch, explain the access or eligibility
limit; offer an authorized assigned job only if one is listed. Do not invent a
batch ID or open an ineligible target. Open only when the user wants to inspect
or label the verified images, with exactly one of the listed `batchId` or
`jobId`. An `error` result did not open the editor. For classification, an
`opened` result also needs `classificationSupported:true`; without it, tell
the user to reload the page before claiming the editor is usable.

`not_found` means refresh the video and Project IDs and their access, rather
than retrying the same IDs. `invalid_video` needs a readable video or a new
upload. `invalid_sampling` needs the user to choose a corrected count, rate or
range. `usage_blocked` needs the usage issue resolved. A permission or feature
refusal needs access or feature availability; do not work around it with an
unrelated URL or destination. These outcomes did not queue a task.

For a failed Activity Center task, tell the user its `failurePhase` (`planning`
or `batch`), `failureReason` and error text when provided. Report `framesSaved`
of `framesPlanned` **only when those fields are present**; older tasks may lack
progress or failure metadata, so an absent count is unknown, not zero. Frames
saved before failure remain at the destination. `invalid_media` needs a
different or repaired video; `source_unavailable` needs a current visible
source or destination. `timed_out` may allow fewer frames or a smaller range;
`frame_limit` needs a lower rate or count; `empty_range` needs a range with
frames. `incomplete_decode` means the decoder returned fewer distinct frames:
report the known saved count and inspect those images before offering a bounded
retry, which may recover skipped frames. Inspect existing images and the batch
before any repeat. Do not automatically rerun a failed task, or repeat a
completed extraction: it can add images, reuse existing ones, affect screening
and incur billing. Ask for an explicit new request before any retry.

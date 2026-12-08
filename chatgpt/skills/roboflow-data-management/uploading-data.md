# Uploading Data

### Methods

| Method | Best For | Formats |
|--------|----------|---------|
| Web UI drag-and-drop | < 1,000 images | JPG, PNG, WEBP, AVIF, BMP, MOV, MP4, PDF + 40+ annotation formats |
| CLI (`roboflow import`) | > 1,000 images (images only) | Same image formats, no video |
| MCP host-assisted upload (`image_upload_files`) | Preferred when the host supplies the selected files in the tool's `files` input (ChatGPT attachments, Codex local paths), up to 100 files / 1 GB per call | Images plus annotations, MP4/MOV for video-only projects, or one dataset ZIP |
| MCP signed-URL upload (`image_upload`) | Fallback when you would have to invent `download_url` or `file_id`, or the upload exceeds 1 GB, and the client can ZIP and PUT files, up to 2 GB / 10,000 files per ZIP | Images plus annotations, or MP4/MOV for video-only projects |
| MCP raw-video upload (`video_upload`) | One MP4/MOV original up to 50 GiB when the client can make a signed PUT; the server may publish multiple Videos | MP4, MOV |
| Cloud storage bucket mirror | Extensive or continuously-growing data already in S3 / GCS | See `skill://roboflow/roboflow-cloud-storage/SKILL.md` |
| Dataset Upload Workflow Block | Collecting from production Workflows | Programmatic |
| Universe fork | Starting from a public dataset | Any Universe dataset |

**Project image import limits:** Up to 30 MiB per image, at most 16,384 pixels on either side, and at most 178,956,970 decoded pixels. Batch-processing staging has a separate 20 MiB image limit; follow the limits returned for the chosen upload method. Duplicate images are skipped automatically.

For a public Universe dataset, `projects_fork` accepts either its `url` or its
`source_project` slug and returns a `taskId`, not a finished dataset. Poll
`async_tasks_get(task_id=taskId)` until `status` is `completed` or `failed`.
Upload screening in the destination can keep the task pending while images are
reviewed. Rejected or failed images, including those still without a verdict
after a day, are excluded from the copy. A `completed` task can have fewer
images than the source; a `failed` task may also have copied some images.
Inspect the task result and use `projects_get` to compare the destination image
count with the expected source count before calling the fork a full copy. If
the counts cannot be verified, say so.

### Video Upload

For native MP4/MOV uploads into a video-only project such as Action Recognition, prefer `image_upload_files` when the host supplies the videos in its `files` input. It packages the selected videos into a ZIP server-side; the platform stages each one as a native video. It does not extract frames. Image projects skip zipped videos, and video-only projects skip images; inspect the upload warnings.

When host transfer cannot handle the selected video, or using it would require inventing `download_url` or `file_id`, and the client can PUT to storage, use `video_upload(filename, project_id?, content_type?, split?, batch_name?, tag_names?, metadata?)` for one raw MP4/MOV original up to **50 GiB**. `content_type` can be omitted for `.mp4` or `.mov`; the client infers it. `image_upload` is a separate ZIP import with its own limit. A project upload's `split` assigns the train/valid/test Dataset split (default `train`); it does not control video partitioning. Omit `project_id`, `split`, and `batch_name` for a workspace Asset Library video; a folder-scoped credential cannot make a projectless upload and needs an accessible project. A project upload requires `dataset.upload` and access to that project folder. The server attempts automatic partitioning above 2 GiB or 30 minutes; the client cannot force or refuse it. An unsafe cut or a plan requiring over 250 parts can fail the original before any usable part exists.

The raw-video upload returns a signed URL, `requiredHeaders`, and an original `videoId`. Send one non-resumable PUT with every required header and the video's Content-Type before the one-hour URL expires. Poll `video_upload_status(video_id=<original upload ID>)` after the PUT and after any uncertain or expired transfer, before preparing or uploading again. A completed PUT is not a published Video. If status has no `parts`, wait while `pending`; on `uploaded`, use its final `videoId` (which may differ after deduplication); on `failed`, report its top-level `message`. If status has `parts`, the original ID never becomes a Source or playable Video: inspect **every ordered** `{index, status, videoId}`. Use only `videoId` values from parts marked `uploaded`, individually, for preview, download, annotation, or devices. A pending or failed part's `videoId` is an upload-record ID, not an eligible Video. Report uploaded, pending, and failed parts separately; identify the first failed part using the top-level `message`, since public parts have no failure message field. An overall `failed` status can still have usable uploaded parts and unresolved pending parts; continue polling the original for pending parts or state that they remain unresolved. A deleted part appears failed. A hidden uploaded part can make the whole status request unavailable; report that access or status is unverified, not that every part failed. If there is no eligible uploaded part, report the incomplete upload. With pending parts, say the eligible set is provisional and recheck original status before choosing recovery; once none remain pending, offer the web uploader or a shorter clip as appropriate. Never recommend the original or an excluded part ID.

`parts[].index` is zero-based; the top-level failure `message` names a part starting at 1. Keep those labels aligned when reporting a failed part. If a PUT response is lost or its URL expires while status remains `pending`, that status alone cannot prove whether bytes arrived or screening has started. Keep the original ID, report the uncertainty, and establish the transfer outcome before deciding whether a new prepare/upload is needed.

Screening can leave a whole video or each part `pending` after PUT while frames are checked and no Source exists. Approval can publish a redacted Video; rejection or screening failure produces `failed`. `images_screening_status(image_id=...)` may show a known held item's verdict, but use `video_upload_status` for the final Video IDs. A project upload can create Sources and a Batch; with no `batch_name`, new split parts share a Batch named for the original, while a named Batch can be reused. A successful repeat upload can deduplicate onto existing Sources, change their metadata, add tags, and update a project Dataset split. Tell the user the intended project, Batch, split, tags, and metadata before a bulk upload. Before deliberately repeating a successful or partly successful upload, tell the user about deduplication's effects and identify the affected existing Videos; check status and possible side effects before retrying an ambiguous or failed transfer. A status refusal or not-found response may hide an uploaded part; resolve access or visibility and do not infer that the PUT failed or retry it automatically.

For a requested interval, verify each uploaded part's playback duration and use `videoPart.startSeconds` only when its `originalId` matches this original upload ID; otherwise use confirmed durations and order of all preceding parts to establish coverage. The status `parts` list alone does not expose offsets or durations, and MCP image searches do not expose `videoPart`; use other confirmed Source or original-file evidence. A deduplicated part can resolve to an existing Source without this upload's `videoPart`; a failed or missing earlier part can leave later boundaries unknown. Disclose unverified coverage and defer interval-specific preview, annotation, playback, or other consequential action when neither offset nor preceding durations establish the requested interval. One part does not cover the whole original. For `video_segments_annotate(project_id=..., video_id=<uploaded part Video ID>, document=<part-local COCO>)`, require an uploaded part in the requested Action Recognition project, `dataset.annotate` permission, and write access to its project folder. Build a document for **that part** with its own dimensions, duration, bounded segments, frame indices, PTS, and rational time base; do not submit the original video's document unchanged or add `startSeconds` to part-local timestamps. The API defaults `add_to_dataset` to true; without a `job_name`, adding a Source outside a job moves it from its Batch to "Annotated via API". `job_name` creates or uses a job and moves the Source into it even with `add_to_dataset=false`; unknown classes can be created unless locked. The default `overwrite=false` preserves conflicting prior segments with a 409; `overwrite=true` can replace them. Disclose placement, class, and overwrite effects before writing. If no part qualifies, report no eligible annotation target.

Before any Batch action, verify the current Batch membership of each uploaded part with `annotation_batches_get(project_id=..., batch_id=...)` and `images_search(project_id=..., batch_id=..., media_types=["video"])`; the overall `resolvedBatch` alone does not prove every part joined it. New project parts normally join the original Batch; a deduplicated part may resolve to an existing Video outside it. `autolabel_start(project_id=..., batch_id=..., model="video-segment", model_type="foundational")` acts on a project Batch, not the split original ID. Check that it is an Action Recognition video Batch, all selected members are visible, it has 1–50 videos, each duration is readable and at most 30 minutes, and provider/plan access allows the job. More than 50 published parts can make the whole Batch ineligible. Before starting, disclose the selected Batch, videos, estimated cost, new annotation job, and potential replacement of existing segments; obtain authorization for the paid job. If no Batch qualifies, report that outcome or arrange a user-authorized eligible subset before starting; do not treat one part as the whole upload.

For a partial split, reconcile **all intended original-video parts** against current uploaded and Batch-eligible members before a consequential Batch action. A failed overall status with pending parts is a snapshot: recheck the original status before declaring the final set or choosing recovery. Show the user which intervals are uploaded, failed, pending, absent from the Batch, or cannot be mapped, and get explicit authorization to act on a partial set. A Batch can include other videos: page through `images_search` with `media_types=["video"]`, compare its `total` and results with the Batch count and intended IDs, and do not assume an empty, refused, or truncated list is a complete roster. If creating a smaller Batch, `annotation_batches_create(project_id, source_batch_id, image_ids, name?)` moves nonempty same-media Source IDs that are actually in that source Batch; it refuses zero members or mixed media. `annotation_batches_move_images(project_id, image_ids? or tag?, batch_id? or batch_name?)` can select across Batches, but skips Sources already in a job, the Dataset, or the target Batch and refuses zero movable Sources. Both change Batch membership: show the exact members and scope before moving, reconcile returned moved/skipped counts, and recheck the new Batch and its eligibility before `autolabel_start`. If no eligible Batch or subset remains, report that outcome.

For frames in an image project, use the web uploader's frame extraction or extract frames locally and upload the images. For Asset Library storage or media analysis without a project, `media_upload` remains a separate signed PUT + `media_upload_finalize` flow; it does not accept `fileParams`.

### Recording a cloud camera

For footage from the workspace's own Cloud Stream camera, follow [managed Cloud Streams](../roboflow-inference/workflows.md#managed-cloud-streams) when its recording tools are available. `cloud_stream_recording_start` saves the raw stream to the Asset Library, without a Workflow or project association. After `cloud_stream_recording_get` says `completed`, wait for video ingestion: `result.videoAssetId` alone does not prove the video is usable. Find the ingested video with `images_workspace_search(media_types=["video"])` before using its final ID. Add it to a project only if requested.

### Bucket video screening

For videos mirrored from a cloud bucket, poll the mirror run with
`datasource_job_get(config_id, job_id)` using the returned `batchId` as `job_id`.
Run completion can precede upload screening: a held video is pending and has no
available Source. `counters.INGEST_FILE.meta.videoScreeningSkipped` counts
unchanged bytes already held by an earlier run that are still pending, rejected,
or permanently failed; it does not count available videos. If the upload ID is
known, check `video_upload_status(video_id)` and use the final `videoId` only
after `uploaded`. Changed footage gets a new upload record while links and
annotations to the original Source remain with the original footage. See the
`skill://roboflow/roboflow-cloud-storage/SKILL.md` mirror guidance.

### CLI Upload

```bash
pip install roboflow
roboflow import -w <workspace> -p <project-id> /path/to/dataset
```

Replace the placeholders only with the user's chosen workspace, project,
and dataset path. Do not run the example unchanged or scan for other local
files to upload.

### MCP Image and Video Upload

Use `image_upload_files` when the host supplies selected files in `files`: ChatGPT attachment references or Codex absolute paths transferred by the host. Never invent `download_url`/`file_id` or pass bytes through the model; use the signed-URL fallback when no transfer bridge exists.

The server downloads, ZIPs and uploads the files; the client need not ZIP or PUT to GCS. Accepts images with annotations, MP4/MOV for video-only projects, or one dataset ZIP, up to 100 files / 1 GB per call. For more files, use one ZIP within host/tool limits. This imports project media, not general documents.

Use `image_upload` when host transfer is unavailable or cannot handle the files and the client can ZIP and HTTP PUT to its signed URL. Auth, validation or server errors alone do not prove the bridge unavailable. If storage is unreachable, use host transfer or the project's web uploader instead of repeating PUTs.

After either flow returns `taskId` (and the fallback's client PUT), poll `image_upload_status` to `completed` or `failed`. Inspect `result.uploadErrors`, `annotationErrors` and `warnings` even on completion. Poll every `result.videoIds` entry with `video_upload_status(video_id=...)` to `uploaded` or `failed`, even if another ZIP chunk failed. ZIP completion/`videosStaged` prove staging only: a screened video can remain `pending` without a Source after staging, and a rejected or failed video ends as `failed`. Use final `videoId` values from `uploaded` responses because deduplication can change them. `videoIds` stops at 100; `videosStaged` counts only successful chunks. If staged videos exceed returned IDs or `result.failedChunks` > 0, poll known IDs and report the rest unverified, with counts. `images_search(project_id, media_types=["video"])` searches the whole project: it may return older videos and miss pending/failed ones. A filename match is supporting evidence, never proof of complete import.

Both flows use the same image and annotation import behavior:

- **Annotations are imported.** The zip can hold annotation files next to the images. They are parsed like in the web uploader: COCO JSON (`_annotations.coco.json`), YOLO TXT (with `data.yaml` or `classes.txt`), Pascal VOC XML, CreateML JSON, CSV, and more. Annotations are matched to images by file name. In classification projects, an image's parent folder name is its class.
- **Oriented imports need native COCO OBB JSON.** Ordinary COCO boxes and five-column YOLO TXT lose orientation. Check the category heading policy; see [labeling.md](./labeling.md#oriented-boxes).
- **Folders set splits.** A `train/`, `valid/` or `test/` folder (also `training/`, `validation/`, `val/`, `testing/`) anywhere in an image or video's path sets its split. Other files use the `split` argument.
- **Without upload screening, annotated images go straight into the Dataset.** There is no annotation job to accept, unless the workspace has annotation review turned on (then they wait in a review job). Images without annotations land in a batch (`batch_name`, default "Uploaded via API"). For manual labeling, resolve the imported image IDs and open `annotation_editor_open`; use the task's supported annotation save tool for programmatic labels. Do not add images to the Dataset merely to open or save in the editor.
- **Duplicates still get their annotations.** An image already in the project is not stored again, but its annotation from the zip is saved. If it already has an annotation, that one is kept and the image is listed in `annotationErrors` as "Image was already annotated"; pass `annotation_overwrite=true` to replace it. Classification labels are always replaced.
- **A failed chunk is safe to retry.** The zip is processed in chunks. If the status is `failed` with an `uploadErrors` entry like `chunk-0`, that chunk's images may be stored without their annotations. Upload the same zip again: stored images come back as duplicates and their missing annotations are saved. "Image was already annotated" for images that made it the first time is expected.

### Hugging Face Parquet in a dataset ZIP

Use `image_upload_files(project_id, files)` for a host-supplied dataset ZIP, or `image_upload(project_id, ...)` followed by a signed PUT. Poll `image_upload_status(task_id)` and inspect warnings even on completion. Read `skill://roboflow/roboflow-data-management/parquet-uploads.md` for supported schemas, splits, skipped rows and refused files.

### Images held for upload screening

A completed ZIP import can include `result.screening`, a subset of `result.uploaded`;
do not add the two counts. Held images are not yet project or Dataset-ready, even
when they carry annotations. ZIP completion gives no per-image screening verdict.
When an image ID is available, use `images_screening_status`: pending images remain
held, passed or redacted images proceed through normal ingestion, and rejected or
failed images do not enter the project. A duplicate may include a visible
`resolvedId`. Screening status alone does not prove Dataset membership; a 404 can
also mean the image was never held or is inaccessible. Report unverified images
as such rather than retrying the upload to bypass screening.

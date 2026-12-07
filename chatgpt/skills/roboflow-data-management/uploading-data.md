# Uploading Data

### Methods

| Method | Best For | Formats |
|--------|----------|---------|
| Web UI drag-and-drop | < 1,000 images | JPG, PNG, WEBP, AVIF, BMP, MOV, MP4, PDF + 40+ annotation formats |
| CLI (`roboflow import`) | > 1,000 images (images only) | Same image formats, no video |
| MCP host-assisted upload (`image_upload_files`) | Preferred when the host supplies the selected files in the tool's `files` input (ChatGPT attachments, Codex local paths), up to 100 files / 1 GB per call | Images plus annotations, MP4/MOV for video-only projects, or one dataset ZIP |
| MCP signed-URL upload (`image_upload`) | Fallback when you would have to invent `download_url` or `file_id`, or the upload exceeds 1 GB, and the client can ZIP and PUT files, up to 2 GB / 10,000 files per ZIP | Images plus annotations, or MP4/MOV for video-only projects |
| MCP signed raw-video upload (`video_upload`) | One MP4/MOV up to 50 GiB when the client can PUT bytes; the server may split it into part Videos | Project video or workspace Asset Library video |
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

When you would have to invent `download_url` or `file_id`, or host transfer cannot handle the selected video, and the client can PUT to storage, use `video_upload(filename, project_id?, content_type?, split?, batch_name?, tag_names?, metadata?)` for one raw MP4/MOV up to **50 GiB**. The filename's `.mp4`/`.mov` extension normally supplies `content_type`; pass it only for a name without an extension. Omit `project_id` for a workspace Asset Library video; `batch_name` and `split` require a project. Here `split` means the **Dataset** train/valid/test split (project uploads default to train), not video partitioning. Without `batch_name`, a newly published project Video gets its own Batch, shared by its new parts; a named Batch may already contain other Videos. A deduplicated part may join no new Batch. Omitted tags and metadata add none. The server attempts to partition an upload above **2 GiB or 30 minutes**; the client has no switch for that. Unsafe cuts or a need for more than 250 parts can fail the original before any usable part Videos exist. The separate `image_upload` route accepts a video ZIP up to 2 GB; `image_upload_files` has its own 1 GB host-transfer limit. Neither ZIP limit is the raw-video limit.

`video_upload` prepares a signed URL; it does not send the file. PUT the raw bytes with every returned `requiredHeaders` entry and the video's Content-Type, then call `video_upload_status(video_id=<original upload videoId>)` every few seconds. Keep polling while the original is `pending`. An ordinary `uploaded` response supplies its final `videoId` (which can differ after deduplication). A split response keeps the original ID at the top level and lists **ordered** `parts` with zero-based `index`, `status`, and `videoId`. Inspect every part: only a part with `status="uploaded"` has a usable Video at **that part's** `videoId`; pending and failed part IDs are upload records, not targets for preview, playback, download, annotation, or devices. Never use the original split ID as a Video.

If prepare refuses the format, destination, or access, correct that input before transferring. A folder-scoped key cannot prepare a projectless Asset Library upload; use an accessible project or authorized workspace credentials. An oversized PUT is refused by storage's signed size limit. Report the refusal and choose a supported file or destination; a refused transfer supplies no usable Video ID.

Report the part index, failures, the top-level `message`, and any incomplete coverage. The overall status is `uploaded` only when all parts upload; it is `failed` if any part fails, even when other parts are already uploaded or still pending. If failed and pending coexist, the uploaded list is a snapshot: recheck the original status before declaring the final eligible set or choosing recovery. If no part is currently eligible while another is pending, report **no eligible part yet** and keep checking; do not treat this as a final empty result. Once status confirms no pending part can publish, report the incomplete upload and offer the web uploader or a suitable smaller source. Never recommend an excluded ID. A missing/deleted part appears as `failed` with a top-level message, not a `deleted` status. A 404 on the original can mean an uploaded part is hidden from the acting user; it does not prove that no part succeeded. Report that the inventory cannot be verified and use an authorized view.

Screening can leave an ordinary upload or each split part `pending` after the PUT, without a Source, while frames are checked. Approval may publish redacted media; rejection or screening failure ends that part as `failed`. `images_screening_status(image_id=...)` can show a known held video's screening item, but the original `video_upload_status` determines the usable IDs. Per-part deduplication can return an existing Source ID; its project Batch membership and original-timeline offset cannot be inferred from order or ID alone.

For a requested interval or the whole original, verify which uploaded parts cover it before acting. Status supplies part IDs and states, **not** duration or offset. Newly published part Sources carry `videoPart.startSeconds` and their own duration; a deduplicated part may reuse a Source without this upload's `videoPart` link. Trust a Source's `videoPart.startSeconds` only when `videoPart.originalId` matches this original upload; otherwise establish the start from **confirmed** earlier part durations. Do not infer it from part index alone. If that evidence is unavailable, or a failed, pending, missing, or deduplicated part leaves a boundary unknown, disclose the uncertainty and defer interval-specific or consequential partial actions. A selected part's frames, PTS, and rational time base are local to that part: build a separate `video_segments_annotate` document in its native coordinates. Use `startSeconds` only to translate to the original timeline; never submit an unchanged whole-original annotation document to one part. Before annotation, verify that part belongs to the requested Action Recognition project and that the actor has `dataset.annotate` and write access to its folder. The tool's omitted `add_to_dataset` defaults to true and `overwrite` to false; an existing different annotation returns 409 until the user approves replacement. `split` controls Dataset placement, and `job_name` can move the Source to a job. The import may create unknown classes unless locked. Review these project, Dataset, class, and placement effects with the user before writing. If no part qualifies, report no eligible annotation target.

Before retrying an uncertain PUT or status response, check the **original** upload ID and existing part results. Checking status is read-only; uploading identical bytes again can deduplicate onto an existing Video and change its supplied metadata, add supplied tags, and update a project Video's Dataset split. Even an omitted `split` defaults to train for a project upload and can reset a reused Video's prior split. Disclose those effects and inspect the current Source before a repeat upload. Do not repeat a successful transfer merely to recover its ID. For a partial split Batch action, compare the intended original parts with the Batch's actual eligible members; pending, failed, or deduplicated parts may be absent. Disclose omitted coverage and obtain authorization for a partial action before starting a paid job or moving Sources. See [video Auto Label](labeling.md#video-auto-label) for Batch gates.

For frames in an image project, use the web uploader's frame extraction or extract frames locally and upload the images. For an Asset Library **image** or other media-analysis file, `media_upload` remains a separate signed PUT + `media_upload_finalize` flow; it does not accept `fileParams`. For a raw Asset Library video, use `video_upload` without `project_id` and inspect its status parts.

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

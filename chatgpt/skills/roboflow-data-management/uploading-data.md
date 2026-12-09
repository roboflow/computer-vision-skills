# Uploading Data

### Methods

| Method | Best For | Formats |
|--------|----------|---------|
| Web UI drag-and-drop | < 1,000 images | JPG, PNG, WEBP, AVIF, BMP, MOV, MP4, PDF + 40+ annotation formats |
| CLI (`roboflow import`) | > 1,000 images (images only) | Same image formats, no video |
| MCP host-assisted upload (`image_upload_files`) | Preferred when the host supplies the selected files in the tool's `files` input (ChatGPT attachments, Codex local paths), up to 100 files / 1 GB per call | Images plus annotations, MP4/MOV for video-only projects, or one dataset ZIP |
| MCP signed-URL upload (`image_upload`) | Fallback when you would have to invent `download_url` or `file_id`, or the upload exceeds 1 GB, and the client can ZIP and PUT files, up to 2 GB / 10,000 files per ZIP | Images plus annotations, or MP4/MOV for video-only projects |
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

When you would have to invent `download_url` or `file_id`, or host transfer cannot handle the selected video, and the client can PUT to storage, use `video_upload` for one raw MP4/MOV up to 3 GB, or `image_upload` for a video ZIP up to 2 GB. With `video_upload`, send every `requiredHeaders` entry and the video's Content-Type, then poll `video_upload_status` until `uploaded` or `failed`. Use the final `videoId` from the uploaded response; deduplication can change it.

With upload screening, a finished PUT can leave `video_upload_status(video_id=...)` at `pending`: the video has no Source while its frames are checked. Approval publishes the original or a redacted video as `uploaded`; rejection or screening failure returns `failed` with a message. A pending video is unavailable even if listed in a batch. Poll until terminal, then use the final `videoId` from `uploaded` for `video_segments_annotate(video_id=...)` or a device video reference. `images_screening_status(image_id=...)` can show a held video's screening item when its ID is known; use `video_upload_status` for the final ID.

For frames in an image project, use the website's **Extract Frames** action on a downloadable stored Video, or extract frames locally and upload the images. Website extraction requires an image-capable, non-trashed project, `dataset.upload` permission and write access to its folder. It samples in the browser, then takes the frames to `https://app.roboflow.com/<workspace>/<project>/upload` for review and upload; extraction alone creates no project Images. Use the actual workspace and project URL slugs. An empty or cancelled extraction hands no frames to upload; fix an unreadable Video or sampling choice before trying again. Before a bulk frame upload, identify the source Video, destination Project, approximate frame count, and possible screening holds or redactions, then obtain approval. Inspect that upload's outcome and screening status before claiming the frames are available. For Asset Library storage or media analysis without a project, `media_upload` remains a separate signed PUT + `media_upload_finalize` flow; it does not accept `fileParams`.

The separate server `videos.extractFrames` operation has **no public MCP frame-extraction tool**. If a product surface starts it, its source must be an uploaded, visible Video; the caller needs `dataset.upload`, access to the chosen workspace Asset Library or visible Project and write access to the Project folder. Supply exactly one of `frameCount` (1–1,000) or `framesPerSecond` (greater than 0, at most 60), within the 1,000-frame cap, and have image-mutation billing available. Before starting it, identify the Video, destination, sampling and likely Image and Project membership changes, explain possible billing and screening Workflow runs, and obtain approval for a bulk extraction. It creates an AsyncTask; use its task ID in `async_tasks_get(task_id)` and inspect the terminal result and Activity Center. These task counters and the passed-video exemption below do **not** describe the browser Extract Frames and upload path.

For a successful server task, `framesExtracted` includes all sampled frames. A failed task may have saved some frames before failing; inspect authoritative IDs and progress, report the rest unverified, and do not blindly rerun it. `imagesCreated` and `imagesAlreadyPresent` count usable Images separately from `imagesHeldForScreening`. A new frame is held only when an active On Upload screening gate applies, its Video has not passed screening, and no eligible same-scope Source already has those pixels. Reuse requires the same source Video and matching visibility and access restrictions; identical pixels elsewhere in the workspace do not suffice. A passed Video or eligible reusable Source bypasses the hold. A held frame has no Image until an allow or redaction verdict promotes it; rejection leaves none. Exclude rejected and unresolved frames from labeling and Dataset decisions until an authoritative published Image ID is available. `imageIds` excludes held IDs and may be omitted entirely for older task results. Activity Center calls held frames “awaiting screening,” but `imagesHeldForScreening` records holds **during extraction**, not the number still pending when you read it: a verdict may already have arrived. Only use an authoritative held ID with `images_screening_status(image_id)` to check its current verdict; distinguish rejected from pending, allowed, redacted and failed. When IDs are missing, report individual frame identities, availability and rejection counts as unverified; use aggregate counts cautiously. Never treat task completion or `framesExtracted` as proof every Image is available, and do not repeat a successful extraction just to obtain IDs or force a verdict. Repeating it can duplicate work and incur screening Workflow runs. (Source: `videoFrameExtractionService.ts`, `asyncTaskMappings.ts`, and `docs/api/overview.md`.)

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

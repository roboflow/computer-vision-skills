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

The server stores a video longer than 30 minutes or larger than 2 GiB as contiguous parts, each a video of its own in the same batch. `video_upload_status` then lists `parts` with each part's `videoId` and status; the upload is `uploaded` once every part is, and `failed` as soon as one fails. Use the part IDs: the upload's own ID never becomes a video.

With upload screening, a finished PUT can leave `video_upload_status(video_id=...)` at `pending`: the video has no Source while its frames are checked. Approval publishes the original or a redacted video as `uploaded`; rejection or screening failure returns `failed` with a message. A pending video is unavailable even if listed in a batch. Poll until terminal, then use the final `videoId` from `uploaded` for `video_segments_annotate(video_id=...)` or a device video reference. `images_screening_status(image_id=...)` can show a held video's screening item when its ID is known; use `video_upload_status` for the final ID.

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

After either flow returns `taskId` (and the fallback's client PUT), poll `image_upload_status(task_id=taskId)` to `completed` or `failed`. On either terminal status, report `result.uploaded`, `duplicates`, `annotated`, `screening` (when present), `videosStaged`, `failedChunks`, `uploadErrors`, `annotationErrors` and `warnings`; check `truncated` and `refusedMedia` when present. These are confirmed counts from completed chunks, not an item-by-item inventory: a failed chunk can have stored images without contributing to the counts. A failed task does not mean zero media imported, and a completed task can still have refused files or annotation errors. `screening` is included in `uploaded`, not an additional count.

If the upload call is refused, lacks a usable `taskId`, or the status cannot be read, do not claim an import result or invent an ID. Check the transfer outcome and access, then report what remains unverified; an unreadable or still-running task is not evidence that repeating the upload is safe.

Poll every `result.videoIds` entry with `video_upload_status(video_id=...)` to `uploaded` or `failed`, even if another ZIP chunk failed. ZIP completion/`videosStaged` prove staging only: a screened video can remain `pending` without a Source after staging, and a rejected or failed video ends as `failed`. Use final `videoId` values from `uploaded` responses because deduplication can change them. `videoIds` stops at 100; `videosStaged` counts only successful chunks. If staged videos exceed returned IDs or `result.failedChunks` > 0, poll known IDs and report the rest unverified, with counts. `images_search(project_id, media_types=["video"])` searches the whole project: it may return older videos and miss pending/failed ones. A filename match is supporting evidence, never proof of complete import.

Both flows use the same image and annotation import behavior:

- **Annotations are imported.** The zip can hold annotation files next to the images. They are parsed like in the web uploader: COCO JSON (`_annotations.coco.json`), YOLO TXT (with `data.yaml` or `classes.txt`), Pascal VOC XML, CreateML JSON, CSV, and more. Annotations are matched to images by file name. In classification projects, an image's parent folder name is its class.
- **Oriented imports need native COCO OBB JSON.** Ordinary COCO boxes and five-column YOLO TXT lose orientation. Check the category heading policy; see [labeling.md](./labeling.md#oriented-boxes).
- **Folders set splits.** A `train/`, `valid/` or `test/` folder (also `training/`, `validation/`, `val/`, `testing/`) anywhere in an image or video's path sets its split. Other files use the `split` argument.
- **Without upload screening, annotated images go straight into the Dataset.** There is no annotation job to accept, unless the workspace has annotation review turned on (then they wait in a review job). Images without annotations land in a batch (`batch_name`, default "Uploaded via API"). For manual labeling, resolve the imported image IDs and open `annotation_editor_open`; use the task's supported annotation save tool for programmatic labels. Do not add images to the Dataset merely to open or save in the editor.
- **Duplicates still get their annotations.** An image already in the project is not stored again, but its annotation from the zip is processed. If it already has an annotation, that one is kept and the image is listed in `annotationErrors` as "Image was already annotated". For supported image types, `annotation_overwrite=true` replaces it; native oriented ZIP imports refuse that setting and require a separate annotation edit. Classification labels are always replaced.
- **Classify the failure before any retry.** Inspect every `result.uploadErrors[].error`, even when its `path` is `chunk-0` and `failedChunks` is positive. An error beginning `Invalid ZIP archive` is a permanent input failure. When it names an absolute entry (including a drive-rooted path) or a `..` parent-path segment, correct those entry names, rebuild the archive, and start a new upload; the identical ZIP will fail again. Repair other invalid archive errors according to their message. If no decisive error is visible because the list is empty, truncated or unclear, report the uncertainty and investigate the input rather than assuming a same-ZIP retry will help.
- **Retry only a transient failed chunk when needed.** A chunk that fails during processing may have stored images without their annotations, and its counts may be missing from the totals. Re-uploading the same selected files can repair missing annotations: already stored images return as duplicates and their annotations can be saved. `annotationErrors` saying "Image was already annotated" can be expected for images annotated on the first attempt. A successfully completed upload is different: repeating it imports no new copies of existing images but can still process its annotations and videos, so do not repeat it merely because the task ended.
- **Check and disclose effects before another bulk ZIP upload.** Use the counts, per-file errors and warnings, screening verdicts for known image IDs, and every staged video's separate status to decide what remains; report anything that cannot be identified from the status. Confirm the selected source files or repaired archive and the destination workspace/project against the user's authorization. Explain that another upload starts a new task, can create or reuse an image batch, create a new annotation job, save missing annotations or change existing ones (`annotation_overwrite=true`; classification labels are always replaced), and stage videos again, possibly under a video batch with a deduplicated final ID. New or reattached image Sources can receive tags and splits; an image already in the project keeps its Source but can still get annotations. A duplicate video can update the existing video's metadata, tags and project split. Path folders override the fallback `split` (default `train`). Omitted `batch_name` means "Uploaded via API", omitted `tag_names` means no new user tags, and omitted `annotation_overwrite` is false except for classification. Annotations can also add project classes, keypoint skeletons or oriented class heading settings, which may affect shared annotation groups. Disclose the relevant effects and confirm any changed settings or retry not already authorized before acting. For a browser fallback, use the resolved `/{workspace}/{project}/upload` page, not the signed storage URL.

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

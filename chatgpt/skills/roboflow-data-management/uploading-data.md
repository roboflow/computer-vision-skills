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
| Universe fork | Starting from a supported public image dataset | Whole-project copy; the browser's full-fork option depends on the user's plan source limit |
| Universe selected-image clone | Adding chosen public-source images to an existing project | Browser **Clone Images > Clone Selected**; see `skill://roboflow/roboflow-universe/SKILL.md` |

**Project image import limits:** Up to 30 MiB per image, at most 16,384 pixels on either side, and at most 178,956,970 decoded pixels. Batch-processing staging has a separate 20 MiB image limit; follow the limits returned for the chosen upload method. Upload deduplication differs from Universe browser cloning: a workspace duplicate may be added to the selected destination project without making a new image record.

For a subset of a public Universe project, open its signed-in `https://universe.roboflow.com/{owner}/{project}/browse?clone=true` page, select images, then **Clone Images > Clone Selected**. The browser requires an existing destination with upload access. **Import images and annotations** requires matching task type and classification single/multi-label kind; **Import raw images only** may cross types but does not transfer source labels. Oriented-object-detection destinations reject both. A screened destination workspace refuses a cross-workspace direct clone; use an eligible destination or a separately approved signed-in product Agent clone or whole fork. Confirm source, selection and destination before importing. Inspect `success`, `duplicatesInWorkspace` (added to the project), `duplicatesInProject` (skipped) and `failed`; HTTP 200 can be partial. `success` includes workspace duplicates. Even with annotation preservation, a duplicate can keep destination-group labels or a source without type-specific labels can arrive raw. Verify membership and annotations at the destination `/{workspace-url-slug}/{project-url-slug}/browse` before claiming a labeled copy or retrying an uncertain outcome. See `skill://roboflow/roboflow-universe/SKILL.md` for eligibility, quota and agent-clone recovery.

For a **whole** public Universe dataset, MCP `projects_fork` accepts either its `url` or its
`source_project` slug and returns a `taskId` and async-task polling `url`, not a finished dataset or a destination page. Poll
`async_tasks_get(task_id=taskId)` until `status` is `completed` or `failed`.
Upload screening in the destination can keep the task pending while images are
reviewed. Rejected or failed images, including those still without a verdict
after a day, are excluded from the copy. A `completed` task can have fewer
images than the source; a `failed` task may also have copied some images.
Inspect the terminal task result for the destination project `id` or project `url`. Pass the `id` (or workspace/project slugs from the project URL) to `projects_get` to compare its image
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

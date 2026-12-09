# Dataset Search (RoboQL)

Search images via the Images page search bar, or with the MCP `images_workspace_search` tool (add `project:<slug>` to stay inside one project). Combine filters with boolean logic.

The MCP `images_search` tool does not parse RoboQL. Its query is semantic text that ranks results without filtering them, so `split:valid` there changes nothing. It filters only through its own parameters (tag, class, Dataset, batch, annotation job). Use `images_workspace_search` for splits and other RoboQL filters.

For videos, pass `media_types=["video"]` to either search tool (both default to images only). `images_search(project_id, class_name="running", media_types=["video"])` can find videos with a segment labeled `running`. With `images_workspace_search`, use `project:<slug> class:running` or `project:<slug> min-annotations:2` and the same `media_types` argument. Class and annotation-count filters count labeled video segments, one annotation per segment; per-frame boxes are not indexed for search. A video without labeled segments does not match `class:null` or these annotation-count filters.

### Restricted media in search and exports

Media can be restricted to workspace auth groups. A member of **any** listed group can see it; a workspace administrator or holder of **Manage Data Sensitivity** can see all groups. Unrestricted media passes the auth-group check, but project, folder, credential, and other permissions still apply. A signed-in person or OAuth token uses that person's groups; a public or cross-workspace reader sees only unrestricted media. A raw workspace API key is not filtered by auth group, but still obeys its folder grant and other credential checks. Receiving a new key secret has a separate sensitivity permission gate; do not switch credentials to evade restrictions.

`images_search` and `images_workspace_search` omit hidden media from **results and counts**. Project `images_search(project_id, query="", limit=50, offset=0)` pages by offset and returns a caller-visible `total`; an empty semantic query lists by its other filters. Workspace search defaults to `query=""`, `page_size=50`, and images only; pass `media_types=["video"]` for videos and follow each `continuationToken` with `continuation_token` for visible pages. Both tools default to images; request `media_types=["image","video"]` when both types matter. A page, exhausted cursor, empty result, or lower `total` is only the caller-visible inventory, never proof of a complete workspace or project. Use only accessible, eligible IDs for recommendations, exports, and bulk actions. If none remain, report the evidence or selection limit and ask for an authorized visible selection or a workspace administrator's access review. Do not infer that omitted media is absent.

A direct Source read can return 404 for restricted media, indistinguishable from a missing ID; correct the ID or ask for access review before retrying. `versions_export(project_id, version_number, export_format)` and other whole-project or version exports can return 403 when hidden media would be included. Split rebalance, version generation, project deletion, and project merge can also refuse the **whole** operation with 403; a visible subset is not the requested whole project. A previously issued export link or key can become unusable after restrictions change. Report the refusal and seek authorized review rather than treating 403 as missing data or silently substituting a partial export.

An uploaded image or video still held by screening may not yet have an available Source. Check its upload or screening status before treating a search omission as restriction or genuine absence; a failed or rejected screening verdict is a different outcome.

For `images_add_to_project`, pass either 1–500 explicit `image_ids` or a structured `query`, not both. A query defaults to images for ordinary projects and videos for video-only projects; set `media_types` explicitly when the selection needs another supported type. Images and videos cannot be added together in one task. Before approval, explain that the operation adds membership in the destination project, can create a new annotation batch, and can copy annotations into the target if `copy_annotations_from_project_id` is supplied. An inaccessible explicit ID returns an ambiguous 404 **before** any task is queued; do not poll or repeat that unchanged request. Check a newly uploaded video's ingestion status as well as its ID and access before retrying. Query matches are filtered to visible sources. An accepted response returns `taskId`, a task-poll `url`, and usually `projectUrl`; use `async_tasks_get(task_id=taskId)` until completed or failed. A worker can drop an ID whose access changed after acceptance. Inspect the completed result's `imagesLinked`, `imagesSkipped`, `batchId`, and `projectUrl`: `imagesSkipped` counts resolved, processed sources that were not linked; hidden matches and sources narrowed out by media type are excluded. `batchId=null` means no new batch. For a non-null batch, use the response or task result's `projectUrl` (or the resolved target slug) and `batchId` to open `/{workspace}/{projectUrl}/explore/batch/{batchId}`; the returned `url` is for task polling, not the batch page. Neither zero links nor skips prove absent sources or measure hidden media. Ask a workspace administrator to review access when the complete selection matters.

If an add-to-project response is lost after submission, do not assume the task failed or submit a second copy. Poll the captured `taskId` if available; otherwise inspect the signed-in Activity Center and the target project's visible membership and batches, and report any unresolved outcome. A filtered search alone cannot prove that no task was queued. Get an authorized review before a new attempt when the first action cannot be reconciled.

`annotation_batches_get(project_id, batch_id)` returns stored batch metadata, including its stored count; a batch lookup 404 means the batch could not be found, not that hidden members were detected. With administration access, `annotation_batches_admin_images_list(project_id, batch_id, limit=50, after=...)` pages only caller-visible IDs using `nextPageToken` and has no roster total. Do not subtract visible IDs from metadata to assert a hidden count. Verify an exact editor or Auto Label selection from accessible IDs, or request administrator review for a complete roster.

For the signed-in Asset Library create-project-from-images action, confirm the new project's name, type, annotation group, source selection, and any requested annotation-copy source before launch. It creates the project at the workspace root, subject to root-placement permission, and may copy annotations or join a shared annotation group. Hidden explicit IDs are filtered **before** the asynchronous task is queued. The task can still create a project with `imagesLinked=0` and `batchId=null`; inspect both fields before claiming an import. Use the task result's `projectUrl` to open the created project, even when no batch was made, and do not treat excluded media as absent.

Before proposing a project merge, arrange an authorized visibility check of **every** selected source project; filtered search cannot prove any source is fully visible. A merge creates a new project in the first source's folder (or workspace root if that folder was removed), and annotation sharing depends on the chosen group. Review destination, compatibility, and annotation-group effects before confirmation. The API refuses the whole merge with 403 before enqueue when any selected source contains hidden media. Proceed only with a newly approved compatible set of at least two fully visible projects. If none remains, report no merge and seek workspace administrator access review. A queued task does not prove completion.

Changing restrictions is a signed-in app action at `/{workspace}/asset-library`: the page requires `search_workspace_images`; **Restrict** also requires enabled Data Sensitivity, Manage Data Sensitivity, and at least one auth group. Select media or a structured filtered query, choose groups, then confirm the visibility change. Semantic search cannot select restriction targets. The app reports an asynchronous change. There is no MCP restriction mutation.

### Filters

| Filter | Example | Description |
|--------|---------|-------------|
| _(free text)_ | `person on sidewalk` | Semantic search (CLIP-based) |
| `like-image:<ID>` | `like-image:abc123` | Find visually similar images |
| `filename:` | `filename:*factory*` | Filename match (`*` for partial) |
| `tag:` | `tag:factory` | Filter by tag |
| `split:` | `split:train` | Filter by split |
| `job:` | `job:<JOB_ID>` | Filter by annotation job |
| `class:` | `class:helmet` | Has annotation with class |
| `metadata:` | `metadata:key=value`, `metadata:score>-1` | Filter by user metadata; use `<`, `>`, `<=`, or `>=` with numeric values, including unquoted negative numbers |
| `project:` | `project:my-project` | Filter by project (workspace search) |
| `dataset:` | `dataset:my-project` | Images in the project's Dataset; `project:my-project NOT dataset:my-project` finds the ones not in it yet |
| `sort:` | `sort:updated` | Sort results |
| `min-width:` / `max-width:` | `min-width:1000` | Image dimension filters |
| `min-height:` / `max-height:` | `max-height:800` | Image dimension filters |
| `min-annotations:` / `max-annotations:` | `max-annotations:1` | Annotation count filters |

### Boolean Logic

- `AND`, `OR`, `NOT`, parentheses: `class:helmet AND NOT (tag:v1 OR tag:v2)`
- Inverted filter with `-`: `-class:vest`
- Comparison operators on numeric filters: `>`, `<`, `>=`, `<=`, `=` (e.g., `class:helmet>=3`)

For numeric metadata, write comparisons such as `metadata:score<0`, `metadata:score> -1`, `metadata:score<=0.5`, and `metadata:score>=-1`. Keep negative operands unquoted: `images_workspace_search(query='metadata:score>-1')` searches the workspace for scores above negative one. If a RoboQL query returns 400, inspect the reason in the response and correct the rejected query before retrying.

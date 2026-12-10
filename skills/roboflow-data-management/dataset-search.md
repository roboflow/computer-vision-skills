# Dataset Search (RoboQL)

Search images via the Images page search bar, or with the MCP `images_workspace_search` tool (add `project:<slug>` to stay inside one project). Combine filters with boolean logic.

The MCP `images_search` tool does not parse RoboQL. Its query is semantic text that ranks results without filtering them, so `split:valid` there changes nothing. It filters only through its own parameters (tag, class, Dataset, batch, annotation job). Use `images_workspace_search` for splits and other RoboQL filters.

For videos, pass `media_types=["video"]` to either search tool (both default to images only). `images_search(project_id, class_name="running", media_types=["video"])` can find videos with a segment labeled `running`. With `images_workspace_search`, use `project:<slug> class:running` or `project:<slug> min-annotations:2` and the same `media_types` argument. Class and annotation-count filters count labeled video segments, one annotation per segment; per-frame boxes are not indexed for search. A video without labeled segments does not match `class:null` or these annotation-count filters.

On video job and batch cards, `VideoCardCorner.tsx` shows duration separately from class badges. `ImageList/ImageItem.jsx` and `BatchImageList.jsx` pass `storedSegmentClassNames` from `cardAnnotationLayer.ts`, which sorts and deduplicates saved labels in the selected annotation group: two `running` segments make **one** `running` badge. Search class and annotation-count filters use stored segment labels (`search.js`); Dataset class and annotation counts also count labeled segments (`classCounts.ts`). Each labeled segment contributes one count, not each frame box. `videoSegments.ts` reads a nonempty stored label even when its frame range is corrupt. A badge or class match therefore establishes only a stored segment label in the searched group; it does not prove usable timing, completed labeling, review approval, or Dataset membership. For a decision about a job video, get aggregates with `annotation_jobs_get(project_id, job_id)` and caller-visible video Source IDs with `annotation_jobs_images_list(project_id, job_id, limit=50, after=None)`, then inspect the Source's current status and job membership in an authorized status-bearing view or the [native job review view](labeling.md#review-mode). Neither MCP read supplies per-video status. Check the video timeline for usable segments before reporting annotation progress.

### Restricted media in search and exports

Media can be restricted to workspace auth groups. `images_search` and `images_workspace_search` return only media visible to the caller; an omitted result or a lower count does not prove that an image is absent from the project. A direct image read may return 404 for restricted media, just as it does for a missing image. A project-wide or version export, including `versions_export`, may return 403 if the project contains media the caller cannot see. Report the access limit and ask a workspace administrator to review the caller's group access when a complete result is needed. Do not try another API key to bypass the restriction. Changing media restrictions is an app-session action, not an MCP tool.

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

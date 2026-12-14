# Dataset Search (RoboQL)

Search images via the Images page search bar, or with the MCP `images_workspace_search` tool (add `project:<slug>` to stay inside one project). Combine filters with boolean logic.

The MCP `images_search` tool does not parse RoboQL. Its query is semantic text that ranks results without filtering them, so `split:valid` there changes nothing. It filters only through its own parameters (tag, class, Dataset, batch, annotation job). Use `images_workspace_search` for splits and other RoboQL filters.

For videos, pass `media_types=["video"]` to either search tool (both default to images only). `images_search(project_id, class_name="running", media_types=["video"])` can find videos with a segment labeled `running`. With `images_workspace_search`, use `project:<slug> class:running` or `project:<slug> min-annotations:2` and the same `media_types` argument. Class and annotation-count filters count labeled video segments, one annotation per segment; per-frame boxes are not indexed for search. A video without labeled segments does not match `class:null` or these annotation-count filters.

### Vector collections

Where available, a collection indexes a project, batch or annotation job for repeated similarity searches. Confirm the exact source and potential embedding costs before creating or syncing one. A completed sync updates membership. Loading the index is a separate step, even with automatic loading enabled. Check `hotState` for `hot` before searching. If it is cold or a load failed, inspect the task and confirm before reloading.

Verify each hit against current source membership and the caller's media access before showing it. If none qualify, report that result for this search. Offer a fresh sync or a separate project search when appropriate.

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

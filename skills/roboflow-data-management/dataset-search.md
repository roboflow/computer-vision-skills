# Dataset Search (RoboQL)

Search images via the Images page search bar, or with the MCP `images_workspace_search` tool (add `project:<slug>` to stay inside one project). Combine filters with boolean logic.

The MCP `images_search` tool does not parse RoboQL. Its query is semantic text that ranks results without filtering them, so `split:valid` there changes nothing. It filters only through its own parameters (tag, class, Dataset, batch, annotation job). Use `images_workspace_search` for splits and other RoboQL filters.

For videos, pass `media_types=["video"]` to either search tool (both default to images only). `images_search(project_id, class_name="running", media_types=["video"])` can find videos with a segment labeled `running`. With `images_workspace_search`, use `project:<slug> class:running` or `project:<slug> min-annotations:2` and the same `media_types` argument. Class and annotation-count filters count labeled video segments, one annotation per segment; per-frame boxes are not indexed for search. A video without labeled segments does not match `class:null` or these annotation-count filters.

Workspace RoboQL search also filters project associations to folders accessible to this caller. A hidden project or lower result count does not prove the data is absent, even for a Roboflow admin: enabled FolderPermissions still requires an effective all-folder grant or applicable folder access. Do not recommend or act on an inaccessible project or Source ID. For a folder-scoped source selection, use `folders_list` to discover visible folders, then verify read access to the actual project; an empty folder list is not proof of absence. On a folder ACL or key-scope refusal, report the limit and ask an authorized member for the appropriate grant or scope review instead of switching credentials. Do not require `folders_list` before an unrelated search.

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

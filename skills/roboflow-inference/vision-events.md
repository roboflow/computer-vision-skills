# Vision Events

Events are production inference records grouped into use cases. Discover a use
case with `vision_events_use_cases_list`, then query with `vision_events_query`.
These tools read and manage existing events; devices and Workflows produce them.

## Use case folders and access

Use `vision_events_use_cases_list` to find a use case and its `folderIds` before
changing its placement. An empty list means the workspace root. A folder-scoped
API key sees use cases only in its permitted folders, not the root. A member with
limited folder access sees root use cases and use cases in folders they can open.
The list omits use cases outside the caller's access; a direct request for one
returns 404. Do not treat that 404 as proof that the use case does not exist.

Create a use case with `vision_events_use_case_create(name, folder_ids)` when its
folders are known. To change an existing use case, call
`vision_events_use_case_folders_set(use_case_id, folder_ids)` with the **complete**
desired folder list: omitted existing IDs are removed, and `[]` moves it to the
workspace root. Check the current list and confirm the intended placement before
replacing it. Folder changes require write access to every folder added or
removed; a folder-scoped key cannot change folders. A 403 may mean insufficient
folder access, and a 409 can mean another folder change won the race. Refresh
the use case before retrying a conflict.

Event frames follow their use case into its folders, including after a folder
change. Vision Events checks a frame's exact folders. The Asset Library checks
the frame's root folder, so someone who can open that root may find the frame
there even without access to the use case's subfolder. Older frames outside the
event lookback window may remain at their previous placement after a move.
Videos have no folder placement: a use case with video-bearing events cannot be
moved into folders, and an event in a foldered use case cannot attach a video.

## Retrieve event images

`vision_events_query` returns image IDs in `events[].images[]`. Use `sourceId`
for the saved event image or `inputSourceId` for its input image when present.
Read `workspaceId` from the matching use case in `vision_events_use_cases_list`.

For workspaces using the standard Roboflow source host, fetch the image directly
from `https://source.roboflow.com/<workspaceId>/<sourceId>/original.jpg`. Use the
actual workspace ID in the first segment and the selected image ID in the second.
Try one image before fetching a batch and reuse results for repeated IDs.

If a direct URL fails or the workspace uses a different source host or owner,
use `images_workspace_search` for the relevant dates. Request `id` and `url`,
paginate as needed, and match the results to the image IDs in memory. Use the
Vision Events gallery for images still unavailable through those paths.

## Event IDs and grouped filters

- Pass `use_case_id` for every query. `event_id` is an exact match inside that use
  case. For exclusions or several IDs, use `additional_filters.eventId` with
  `operator` (`eq`, `neq`, `in`, `not_in`) and `value` (one ID or up to 50 IDs).
- Use `additional_filters.filterGroup` for nested `and`/`or` groups. Groups are
  ANDed with flat filters; they do not broaden the use case or time range. Limits
  are depth 5, 20 groups and 50 predicates across tree and flat filters. Read the
  tool schema for each metadata, text, existence or detection filter's shape.
- A saved filter is the whole search: pass `saved_filter_id` with only pagination,
  not additional filters. When updating a saved filter, leaving `group`
  out preserves it; `group=null` removes it explicitly.

## Deleting events and optional media

Ask the user to confirm the use case, event IDs and whether media should also be
removed before `vision_events_delete`. Event deletion is soft; media stays by
default. `delete_media=true` permanently removes only media with no other live
event, project, Dataset, Eval Dataset or bucket-mirror references. It additionally
needs `project:update` with `vision-events:manage`; folder-scoped API keys cannot
request media deletion. Read `deleted`, `notFound` and `media.deleted/kept/failed`:
kept media was not removed, and cleanup failure can follow successful event
deletion. Report those outcomes separately.

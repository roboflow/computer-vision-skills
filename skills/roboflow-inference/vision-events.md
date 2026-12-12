# Vision Events

Events are production inference records grouped into use cases. Discover a use
case with `vision_events_use_cases_list`, then query with `vision_events_query`.
These tools read and manage existing events; devices and Workflows produce them.

## Use case folders and access

Use `vision_events_use_cases_list` to find a use case and read its `folderIds`
before changing its placement. The list defaults to active use cases; request
`status="inactive"` to find archived ones. An empty `folderIds` list means the
workspace root. A folder-scoped API key sees use cases only in its permitted
folders, never the root. A member with limited folder access sees root use cases
and those in folders they can open. The list omits other use cases, and a direct
request for one returns 404; that response does not prove it does not exist.

Check the connected MCP server's tool catalog before managing folders. When
`vision_events_use_case_create` accepts `folder_ids`, use
`vision_events_use_case_create(name, folder_ids)` to create in those folders.
When `vision_events_use_case_folders_set` is available, call it with
`use_case_id` and the **complete** desired `folder_ids` list. Omitted existing
IDs are removed, and `[]` moves the use case to the workspace root. Read the
current list and confirm the intended placement with the user before replacing
it. If the argument or setter is unavailable, use the Vision Events app to
place the use case. Folder-scoped API keys cannot manage use cases. Folder
changes require write access to every live folder added or removed; a deleted
folder can be removed. A 403 may mean insufficient access. A concurrent folder
change can return 409: reload and reconcile before retrying.

Event frames that belong to no project follow their use case into its folders;
images in a project keep the project's placement. After a folder change, frame
placement runs in a queued sync and may lag the use case response. Vision Events
checks a placed frame's exact folders. The Asset Library checks its root folder,
so someone who can open that root may find the frame without access to the use
case's subfolder. Older frames outside the event lookback window may remain at
their previous placement after a move. Videos have no folder placement: a use
case with video-bearing events cannot move into folders, and an event in a
foldered use case cannot attach a video.

## View leaderboards in the web app

Open `https://app.roboflow.com/<workspace>/vision-events` to compare use cases
and, when configured, sites and stations. Workspace admins set the site and
station custom metadata keys in the admin portal; events are grouped by those
values. With neither key set, the page shows the use case table without site or
station boards. The boards show event volume, passing events, and pass rate when
pass/fail results exist. Open a site or station row to inspect its use cases and
matching events. Events without a site value are not ranked in the site board.

Counts use the workspace's Vision Events lookback window and exclude operator
feedback records. The UI splits that window into equal earlier and recent
halves: trends compare the recent half with the earlier half, and **Quiet** means
no events in the recent half. A row's total covers both halves, so Quiet does
not mean the row has no events in the whole window.

The leaderboard and admin settings routes require a Firebase web session cookie.
For MCP event searches, use `vision_events_query` with a use case ID instead of
calling those web routes with an MCP API key.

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

## Saved filter date windows

For a fixed `startDate` or `endDate` chip that should represent the same instant
in MCP queries and the Search tab, use an ISO datetime with `Z` or an explicit
offset, chosen for the user's intended timezone (for example,
`2026-06-15T09:00:00-07:00`). Ask which timezone and clock time the user means
if a calendar date alone does not identify the intended instant. Use a supported
relative token such as `now-7d` when the window should roll as time passes;
the units are minutes (`m`), hours (`h`), days (`d`) and weeks (`w`).
Date chips belong in the flat `filters` list, even when a saved filter also has
a `group`; give each chip a `label` that accurately describes its value.

A date-only ISO value such as `2026-06-15` is API-valid. When the Search tab
opens that chip, it displays the date as local midnight; editing and resaving
it can shift the instant in a non-UTC browser. Prefer an explicit-offset
datetime for fixed instants that people will open or edit in Search.

Before asking the user to confirm a create or update, identify the use case,
filter name and complete search definition, including its other chips, any
group, date window and timezone: the filter is shared with everyone in the
workspace. Read an existing filter with `vision_events_saved_filter_get` and
show what will change before replacing its `filters` list. Use the returned
`savedFilter.id` with that use
case's `vision_events_query(saved_filter_id=...)`, or open the Search tab at
`https://app.roboflow.com/<workspace>/vision-events?useCase=<use-case-id>&tab=search&savedFilter=<saved-filter-id>`
with URL-encoded IDs. Report validation, permission or duplicate-name refusals
and resolve their cause before another save. If a save response is lost or lacks
a usable `savedFilter.id`, list or get the filter before retrying. If a stored
filter is unreadable, do not claim its query or link works; ask an authorized
user to repair it in Search. An empty event page is not proof that saving
failed, and the workspace lookback window can limit the query.

## Newly ingested events

In US staging and production, bulk events accepted through `/vision-events`,
`/vision-events/batch`, or `/vision-events/bundle` can take a few seconds to appear in queries after a 201
response. If a known new event is missing, briefly retry
`vision_events_query(use_case_id=..., event_id=...)` before concluding it was not
ingested. For a broader repeat search, keep the same `start_time`, `end_time`,
and `cursor` so the search stays within the intended window and page. Operator
feedback and delete tombstones are written directly before the response; this
bulk-ingest delay does not apply to them.

## Event comments

Comments are notes on an event, separate from operator feedback. They do not
mark an event correct or incorrect, change its feedback status, or establish
that a review is correct. Find the event and its `timestamp` with
`vision_events_query` before commenting. When several events share an
`eventId`, pass the selected event's exact timestamp to
`vision_events_comments_list(use_case_id, event_id, timestamp)` and
`vision_events_comment_create(use_case_id, event_id, body, timestamp)`;
omitting it selects the most recent event with that ID. Use the timestamp as
returned, including its fractional seconds and offset.

List comments before editing or deleting to get `commentId`, `eventTimestamp`,
`canEdit` and `canDelete`. Use
`vision_events_comment_edit(use_case_id, event_id, comment_id, body)` only when
`canEdit` is true. Only the author can edit, and editing replaces the current
body while preserving earlier text in `revisions`. Use
`vision_events_comment_delete(use_case_id, event_id, comment_id)` only when
`canDelete` is true and the user has confirmed deletion. The author or a member
with Manage Vision Events permission can delete. A deleted comment remains in
the thread with an empty body and its earlier text in `revisions`; it cannot be
edited or restored. A raw API key comments as that key, so another key cannot
edit its comments.

If a create, edit or delete response is lost or a server error leaves its
outcome uncertain, list the comments before trying again. For an edit or
deletion, pass the comment's `eventTimestamp` to the list call and inspect its
current body, deletion state and revisions. A second create could duplicate a
comment, and a second edit could overwrite newer text. If the first create is absent, confirm it failed
before posting again; it may still be saving.

## Deleting events and optional media

Ask the user to confirm the use case, event IDs and whether media should also be
removed before `vision_events_delete`. Event deletion is soft; media stays by
default. `delete_media=true` permanently removes only media with no other live
event, project, Dataset, Eval Dataset or bucket-mirror references. It additionally
needs `project:update` with `vision-events:manage`; folder-scoped API keys cannot
request media deletion. Read `deleted`, `notFound` and `media.deleted/kept/failed`:
kept media was not removed, and cleanup failure can follow successful event
deletion. Report those outcomes separately.

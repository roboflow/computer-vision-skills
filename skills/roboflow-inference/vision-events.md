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
and, when configured, sites and stations. Opening the board requires a Firebase
web session and View Vision Events access to the workspace. Workspace admins
set the site and station custom metadata keys in the admin portal; events are
grouped by those values. With neither key set, the page shows only the use case
table. For MCP event searches, use `vision_events_query` with a use case ID;
an MCP API key does not open the web leaderboard or admin settings routes.

The board counts events in the workspace's Vision Events lookback window for
use cases the viewer can open. It excludes deleted events and operator feedback
records. Groups without a site value are counted separately, never ranked as
sites. A ranked site, station, or use case is an observation in that window,
not proof of a current deployment or an eligible action. The UI splits the
window into equal earlier and recent halves: trends compare the recent half
with the earlier half, and **Quiet** means no events in the recent half. A row's
total covers both halves, so Quiet does not mean no events in the whole window.

The boards rank by estimated passing volume by default; the user can choose
event volume or pass rate. Pass rate uses only events with a pass or fail check,
and estimated passing volume is pass rate multiplied by all events in the row.
Neither metric is available without checks. Unchecked rows sort after checked
rows for those metrics, and ranking falls back to event volume when no checks
exist. Equal pass rates use check count before event volume; there is no minimum
check count, so compare the sample size before trusting a high rate. Missing
metrics are unknown, not zero passing events. The use case table also falls
back to event volume when no checks exist. If the board reports partial results
because its grouped rows were capped, do not use its ranks or counts to pick a
winner; the use case ranks and Proven list are withheld.

In a split site/station board, select a site to see its stations. If that site
has no named stations, use the **Open** button or use case menu in the empty
station panel. If the saved site selection is absent or invalid, the page
chooses the highest-ranked site
with a named station, or the top-ranked site if none has one. Identify the
active site before calling it the user's chosen destination. On a board that
opens use cases, a row with one use case opens it; a row with several requires
choosing a use case from its menu. Rows labeled **Not Set** have no value and do
not open. When a board row
represents only part of a use case's traffic, opening it applies the available
site and station metadata filters and the lookback start date. If that row
covers all of the use case's traffic and results are complete, it opens the use
case without filters. Check the resulting Search filters before drawing a
site-specific conclusion.

**Proven at Other Sites** appears only on a split board with an active site,
complete results, an available agent feature, and Manage Workflows permission.
It excludes use cases already observed at the active site and use cases with
no other named site. It sorts the rest by number of other sites, then their
event volume, and shows at most three. No eligible use case or partial results
means no recommendation or **Bring Here** action. A Proven row opens its use
case **without filters**: apply the source site and lookback filters yourself
before using its outcomes as evidence for that site.

**Bring Here** starts an agent-assisted deployment request. The agent asks for
the destination site and camera or area and may reuse an existing Workflow.
Opening the request or recommending a use case does not put anything live.
Before recommending deployment, check when the source events occurred, the
pass/fail evidence and number checked, and whether the Workflow and destination
camera suit the task. Confirm current operation separately; observations in a
lookback window do not establish it. If the board or action is unavailable,
explain the access or data limit, use `vision_events_query` for permitted
use-case searches, and ask an authorized teammate to review deployment needs.
Do not infer a winning use case from missing or partial evidence.

If the board says **Could not load the leaderboard**, withhold ranks and
recommendations, report the failure, and use its **Try Again** button before
drawing conclusions. The load does not retry automatically.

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

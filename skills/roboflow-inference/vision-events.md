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

## Use case checklists

At `https://app.roboflow.com/<workspace>/vision-events`, select a use case and
open its **Checklists** tab to view checklist windows. To edit definitions in
the web app, use **Edit Checklists** in that use case row's action menu (requires
Manage Vision Events); the tab itself displays results. The same menu has
**Automations** for separately managing stored automations. Use the current
workspace's web URL segment; the MCP responses do not supply a checklist editor
URL or a use-case deep link.

For MCP, `vision_events_use_cases_list()` requires `vision-events:read`. It
returns `{useCases, lookbackDays}`; match the selected use case by its returned
`id` and read its complete `checklists` array. The default list shows active
use cases; use `status="inactive"` for an archived one. An empty list of use
cases does not identify a use case to change, while `checklists: []` on a
matched use case means it has no definitions. If this read is denied or the
use case is inaccessible, stop before writing: obtain an authorized read or
use the web editor. If the response lacks a matching `id` or a usable
`checklists` array, treat it as an unsuccessful read. Do not invent existing
definitions from a name or a `use_case_id` supplied without a current read.

`vision_events_use_case_checklists_replace(use_case_id, checklists)` requires
`vision-events:manage` and sends the **complete desired array** for that use
case. Omitted existing checklists are removed; `[]` clears every definition.
Each checklist needs a stable, unique `id`, a name, and 1–50 items with unique
`id` and label. There may be at most 20 checklists. `ordered` defaults to
`false` if omitted, so explicitly retain `ordered: true` on an existing
ordered checklist. Keep existing definitions and IDs unless removal or a new
identity is intended. Before asking for confirmation, show the selected use
case and complete proposed array, including additions, omissions and order
changes, and explain the effect on shared historical display. Removing items,
changing checklist or item IDs, reordering items, or changing **Require Order**
can recompute or hide past windows. Renaming labels with the same IDs keeps event
matches but changes displayed names. Shorten text with IDs preserved where
possible. Confirm the user's intent before this shared-settings replacement.
Clearing all definitions makes the Checklists tab show no checklists; stored
events remain in history. Reread just before submitting the confirmed array
and reconcile any intervening change, since the write has no checklist
revision guard.

The use case document also stores automations. In
`app/functions/services/visionEvents/visionEventsSolutionService.js`,
`updateSolution` applies `rejectOversizedChecklistBytes` first: proposed
checklists over **700,000 bytes** of UTF-8 JSON get HTTP 400
`Checklists configuration is too large`. It then applies
`rejectOversizedAutomationsAndChecklists`: proposed checklists plus **stored
automations** over **1,024,000 bytes** of UTF-8 JSON get HTTP 400 saying either
`Checklists are too large to fit alongside this use case's automations. Shorten the checklists or remove automations.`
or
`Automations are too large to fit alongside these checklists. Remove automations or shorten the checklists.`
That message names the larger component; a tie names checklists.
If present, `automationsCount` in the list response is a count, not the stored
automations' byte size. Neither checklist tool removes automations.

Other validation failures, such as more than 20 checklists or more than 50
items in one checklist, are separate from these byte-limit messages. Correct
the proposed array rather than treating them as a saved replacement. If the
write is denied for lack of `vision-events:manage`, report that no replacement
was confirmed and use an authorized editor.

Either size refusal happens before save: report that the checklist replacement
did **not** happen and the current definitions remain. Do not resend the same
refused array. Propose a smaller **complete** checklist array, retaining
previous definitions unless the user intended their removal. If the combined
message names automations, explain that shortening checklists can also reduce
the total; changing stored automations is a separate action in the web app and
requires the user's explicit intent. Do not silently remove automations or
checklists to fit the budget. Before submitting any revised array after a
confirmed refusal, call `vision_events_use_cases_list` again and reconcile
intervening checklist changes with the user-approved result.

On success, check the returned `id` and `checklists` against the selected use
case and proposed array. If the response is missing, unusable, or the PUT's
outcome is uncertain, read the current use case and reconcile its complete
array before retrying. The MCP adapter sends a complete PUT with no checklist
revision condition; a blind repeat can overwrite another editor's change.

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

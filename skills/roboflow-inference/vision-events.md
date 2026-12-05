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

Open `https://app.roboflow.com/<workspace>/vision-events` with a Firebase web
session and View Vision Events access. Workspace admins configure site and
station custom metadata keys in the admin portal. With neither key, the page
shows a use case table. A site key alone gives a site board; a station key alone
gives a station board. With both keys, multiple named sites give split site and
station boards, one named site gives its station board, and no named site gives
no eligible site ranking. MCP
`vision_events_query(use_case_id=...)` searches events within one use case. It is
not the leaderboard endpoint, and an MCP API key cannot open this session-bound
web route. Find an accessible ID with `vision_events_use_cases_list` first.
With only `use_case_id`, the MCP query sends no optional filters and returns a
page of events, which can include operator feedback; inspect `hasMore` and page
through `nextCursor` before making even a use-case-scoped count claim. It does
not reproduce the board's active-case, event-type or grouped-row rules.
If the web route refuses access, report an access failure, not an empty board.
Ask for a Firebase session or View Vision Events permission as appropriate;
only offer the MCP search if its separate access permits the use case.

The leaderboard includes **active use cases the viewer can reach**. An archived
use case is absent even if it remains reachable and has events in the lookback.
It counts live events in the workspace's Vision Events lookback window, excluding
deleted and operator-feedback events. The response groups by use case and the
configured metadata keys, with at most 5,000 grouped rows; `truncated` means
there were more. The UI divides the window into earlier and recent halves for
trends. A row's total covers the whole window. **Quiet** means no recent-half
events, not zero events in the whole window. Check `lastEventAt` and the two
halves before describing a use case as currently operating. These rules follow
`app/functions/services/visionEvents/visionEventsLeaderboardService.ts` and
`visionEventsClickhouseQueries.js`.

With a site or station key, an absent or invalid `rank` selection defaults to
**estimated passing volume**; users may choose event volume or pass rate. With
neither key and no `rank` parameter, the use case table initially sorts by
**Last Event** while its ranking mode defaults to volume. An invalid `rank`
parameter in that layout also resolves to volume. Pass rate is
`passed / (passed + failed)` from events with a pass
or fail check, and is unknown when none were checked. Estimated passing volume
is that rate times **all** events in the row, not the raw passed count. Without
checks, the board and use case ranking fall back to event volume when no pass
rates are available; an unchecked row cannot support a pass-rate or passing-
volume comparison. Checked rows sort before unchecked ones for those metrics.
Equal pass rates use check count, then total volume; equal passing volumes use
volume. No minimum check count is required, so report the checked sample and
recency before comparing performance. A volume leader is not necessarily the
best performing or deployable use case. With no checks, compare eligible volume
only if volume answers the user's question; otherwise say performance cannot be
compared. See
`app/src/scripts/react/components/VisionEvents/Leaderboard/leaderboardModel.ts`.

With a site key, events missing its value contribute to a separate **unassigned
count note**, never a ranked site or a **Not Set** site row. Missing station
values appear as an unranked **Not Set** station row; that row cannot be opened.
Missing values cannot support a site or station winner. These presentations are
defined by `leaderboardModel.ts` and `VisionEventsLeaderboardView.tsx`.

On a split board, select a site to inspect its stations. If `selectedSite` is
absent or invalid, the page chooses the highest-ranked site with a named
station, or the top-ranked site if none has one. Name the resolved site before
attributing a result to the user's choice. A named site or station row with one
use case opens that use case; with several, choose one from its menu. If a row
represents only part of a use case's traffic, opening it applies available site
and station metadata filters and the lookback start date when available. If it
represents all traffic and results are complete, the use case opens without
filters. Inspect the Search filters before calling the opened events site-specific.

**Proven at Other Sites** appears only on a split board with an active site,
complete rows, at least one eligible use case, and an enabled agent action.
It excludes use cases already observed at the active site and those without
another named site. Candidates sort by other-site count, then event volume;
only the first three appear. A Proven row opens its use case **without filters**,
so apply source-site and lookback filters yourself before evaluating its events.
The label describes historical presence, not proven effectiveness or a current
deployment. Before recommending one, check the latest event, pass/fail evidence
and checked sample, and whether its Workflow and destination camera or area suit
the task. If evidence is missing or no case qualifies, report no recommendation.

**Bring Here** requires the agent feature and `manage_workflows` permission.
It opens an agent-assisted request that asks for the destination site and camera
or area and may reuse a Workflow. Opening or recommending it does not deploy
anything. Before asking for the user's confirmation, identify the destination
site and camera or area, the Workflow to reuse, create or edit, the live
deployment target, and any shared settings the proposed plan would change.
Get confirmation before any live deployment or shared setting change.
If the action is unavailable, explain the access or evidence limit, use permitted
`vision_events_query(use_case_id=...)` searches for event evidence, and ask a
teammate with the needed access to review deployment needs.

An empty result yields no ranking or Proven recommendation. A `truncated`
5,000-row result is partial: do not recommend a site, station, or use case,
offer Proven or Bring Here, or claim a drill-down covers all traffic from it.
If the leaderboard fails to load, report the failure and withhold rankings and
recommendations. The query does not retry automatically. Use **Try Again** only
when a site or station board displays it; with neither metadata key configured,
the table layout has neither that button nor a leaderboard failure alert, so do
not treat its lack of an alert as proof of a successful load; reload the page or
retry later when a failure is known. MCP event search remains a separate,
use-case-scoped way to investigate accessible events.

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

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
session and View Vision Events access. Admins configure the site and station
custom metadata keys in workspace settings. Neither key gives the use case
table; one key gives its site or station board; both keys give split boards when
multiple named sites have events. An MCP API key cannot open this web route.
For an accessible use case, `vision_events_query(use_case_id=...)` is an MCP
event search, **not** the leaderboard endpoint. Find its actual `id` with
`vision_events_use_cases_list` first. With optional query arguments omitted,
the search can include operator-feedback records, returns a page rather than a
complete aggregate, and has its own lookback and pagination (`hasMore` and
`nextCursor`). Do not use it as a substitute board ranking. A refused web
route means access failed, not that the board is empty; offer a permitted MCP
search or ask someone with the required web access.

The board counts live, non-operator-feedback events in the workspace lookback
for **active use cases the viewer can reach**. Archived use cases do not
contribute to leaderboard counts, ranks or Proven candidates even if they
appear separately in the use case list; absence from the board does not prove
no past events or deployment. Check
`vision_events_use_cases_list(status="inactive")` if archived cases matter and
access allows it. The service returns at most 5,000 grouped rows and sets
`truncated` when more exist. Counts span the whole lookback; trends compare its
earlier and recent halves. **Quiet** means no events in the recent half, not
none in the whole window. Use the latest event and both halves to assess
recency; observations do not prove current operation. These limits follow
`app/functions/services/visionEvents/visionEventsLeaderboardService.ts` and
`visionEventsClickhouseQueries.js`.

Configured boards default to estimated passing volume and let the user select
event volume or pass rate. Pass rate is `passed / (passed + failed)` **among
checked events**. Estimated passing volume is that rate times **all** events,
not the observed passed count. With no pass/fail checks, both metrics are
unknown, not zero. Checked rows precede unchecked ones for those metrics;
without checks, ranking falls back to event volume. Equal pass rates break on
checked sample size, then volume; equal estimated passing volumes break on
volume. No minimum sample size is required. Report the sample, metric and
recency before calling a row a leader. If pass/fail evidence is missing, use
volume only when volume answers the user's question; otherwise say no
performance winner is established. With **no metadata keys and no `rank` URL
parameter**, the use case table first sorts by **Last Event**, although its
ranking mode defaults to volume. Use its displayed rank or select **Events**
before comparing volume; the first displayed row is not necessarily the
volume leader. See
`app/src/scripts/react/components/VisionEvents/Leaderboard/leaderboardModel.ts`,
`VisionEventsLeaderboard.tsx`, and `SolutionSelector.tsx`.

With a site key, events lacking a site value contribute to a separate
unassigned count, not a ranked site row. Missing station values can appear as
an unranked **Not Set** station row that cannot be opened. With no comparable
named rows, report no site or station leader. In a split board, site rows select
the site; open a station row or its use case menu to reach Search. On a
single-board layout, named site or station rows can open use cases. An absent
or invalid `selectedSite` automatically
resolves to the highest-ranked site with a named station, or the top-ranked
site if none has one; identify that resolved site before attributing a
recommendation to it. An openable row with one use case opens that use case; a
row with several needs a choice from the use case menu. If the selected site has no
named stations, use the use case menu in its empty station panel. For a row
covering only part of a use case's traffic, `resolveOpenTarget` adds available
site and station metadata filters and the lookback start date. A complete row
covering all its traffic opens without filters. Inspect Search filters after
opening before claiming the results are site-specific.

**Proven at Other Sites** appears only on a split board with an active site,
complete results, an enabled agent action and Manage Workflows permission. It
excludes use cases already observed at that site and those without another
named site. Candidates sort by other-site count, then event volume; at most
three are shown. If none qualify, the board is partial, or the action is
unavailable, make no Proven or **Bring Here** recommendation. A Proven row
opens its use case **without source-site filters**; apply the named source site
and lookback in Search before evaluating that site's events. Its label is
historical presence, not proof of effectiveness or a current deployment.
Check recency, pass/fail sample and destination suitability before recommending
deployment.

**Bring Here** opens an agent prompt for an assisted deployment request. It
asks for a destination site and camera or area and may reuse a Workflow; neither
opening the prompt nor starting a conversation puts anything live. Before
asking the user to confirm a proposed deployment, identify the destination,
Workflow to reuse or change, camera or stream configuration, deployment target,
and any shared settings the plan would create or alter. If the conversation
launch fails or times out, say
that **no request was confirmed**. Keep the prompt editor open with its draft
and retry there using its preserved idempotency key before starting a new
request; check for an existing conversation after an ambiguous response. If
Bring Here is hidden, explain the access or evidence limit and ask an
authorized teammate to review the plan. Confirm actual operation separately.

An empty or truncated board cannot establish a winner or Proven candidate.
Even when partial rows display numbers, withhold site, station and use case
recommendations and all-traffic drill-down claims. If the leaderboard fails to
load, report the failure and withhold rankings; it does not retry
automatically. Use **Try Again** where a site or station board displays it.
The no-key table layout has no leaderboard failure alert or Try Again button;
reload or retry later if its load is known to have failed. Do not interpret a
missing alert as a successful load.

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
that a review is correct. In the web app they appear on a selected non-feedback
event in Search at
`/{workspace}/vision-events?useCase={useCaseId}&tab=search&eventId={eventId}`
and beside the selected frame's feedback in an eligible Operator Feedback
Review session. The Review tab is at
`/{workspace}/vision-events?useCase={useCaseId}&tab=review`; it requires the
Vision Events Review Queue feature and View Vision Events access. Composing
needs Create Vision Events permission. A comment is visible to everyone who
can see its event; tell the user that before posting and explain that deleting
it later retains earlier text in revisions while the event remains readable.

Review opens a project picker before a queue. Starting a session needs a
folder-visible compatible project, `dataset.upload` and `create_job` rights,
reviewable frames and an available lease. With predicted classes, suggested
projects must share a class; if all candidate frames lack predictions, every
visible compatible project may be offered. A frame needs a live event in the
lookback, operator feedback, and a usable input source ID (or its rendered
source ID as fallback). Carried Search filters can narrow the queue. Live
review decisions, missing Source records and frames already in the selected
project exclude it; a class gap alone does not exclude a remaining frame from
that project's queue. Frames sharing a source ID are deduplicated, so only one
ranked event may represent that source. A displayed zero marked as a lower bound is not proof
that no frames remain. If no eligible frame or project remains, report no
actionable Review work under the current project and access, not no comments
or feedback. Use the known non-feedback
event in Search or `vision_events_comments_list` for its exact thread; an
operator-feedback record itself has no comment thread. The web Search link
selects by `eventId`; if that ID occurs at several timestamps, verify which
event opened before interpreting its comments.

Find the event and its `timestamp` with `vision_events_query` before commenting.
When several events share an `eventId`, pass the selected event's exact
timestamp to `vision_events_comments_list(use_case_id, event_id, timestamp)`
and `vision_events_comment_create(use_case_id, event_id, body, timestamp)`;
omitting it selects the most recent event with that ID. Use the timestamp as
returned, including its fractional seconds and offset.

List comments before editing or deleting to get `commentId`, `eventTimestamp`,
`canEdit` and `canDelete` when the credential has read access. A write-only or
manager-only credential may be unable to read the thread; a read refusal does
not prove a comment is absent or a prior write failed. Use the web app or a
read-capable authorized credential to inspect it, or report uncertainty. Check
the connected MCP tool catalog before relying on manager-only moderation;
the API's manager permission does not establish that this MCP surface grants
the required scope. Use
`vision_events_comment_edit(use_case_id, event_id, comment_id, body)` only when
`canEdit` is true. Only the author can edit, and editing replaces the current
body while preserving earlier text in `revisions`. Use
`vision_events_comment_delete(use_case_id, event_id, comment_id)` only when
`canDelete` is true and the user has confirmed deletion. The author or a member
with Manage Vision Events permission can delete. A deleted comment remains in
the thread with an empty body and its earlier text in `revisions`; it cannot be
edited or restored. A raw API key comments as that key, so another key cannot
edit its comments. Deleting the parent event or use case instead removes access
to its comments and starts a physical purge; purge failure can be queued for
later replay, and queueing itself may fail. Do not claim purge completion from
an unreadable thread. Deleted or aged-out events have no readable thread.

If a create, edit or delete response is lost or a server error leaves its
outcome uncertain, list the comments before trying again. For an edit or
deletion, pass the comment's `eventTimestamp` to the list call and inspect its
current body, deletion state and revisions. A second create could duplicate a
comment, and a second edit could overwrite newer text. If the first create is absent, confirm it failed
before posting again; it may still be saving. A failed in-flight web post while
switching events restores the draft and error when that event is reopened; do
not report it posted until the thread confirms success. For uncertain deletion
of someone else's comment, use a read-capable credential to inspect `deletedAt`
in that exact event thread. Report observed deletion separately from audit
confirmation: storage can succeed before moderation audit logging fails. If
read access is unavailable, leave deletion uncertain. Never repeat deletion
solely to seek an audit entry.

## Deleting events and optional media

Ask the user to confirm the use case, event IDs and whether media should also be
removed before `vision_events_delete`. Disclose that deleting events makes their
comment threads and revisions unreadable regardless of `delete_media`. Event
deletion is soft; media stays by
default. `delete_media=true` permanently removes only media with no other live
event, project, Dataset, Eval Dataset or bucket-mirror references. It additionally
needs `project:update` with `vision-events:manage`; folder-scoped API keys cannot
request media deletion. Read `deleted`, `notFound` and `media.deleted/kept/failed`:
kept media was not removed, and cleanup failure can follow successful event
deletion. Report those outcomes separately.

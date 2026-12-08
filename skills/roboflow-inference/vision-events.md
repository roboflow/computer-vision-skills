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
mark an event correct, incorrect or inconclusive, change its feedback status,
or make a review decision. Search shows comments in the selected non-feedback
event's detail panel. Link a known event at
`/{workspace}/vision-events?useCase={useCaseId}&tab=search&eventId={eventId}`;
the broad use-case URL opens Overview. Search does not show a comment panel for
an `operator_feedback` record. An event ID link is only an anchor: if that ID
occurs at several timestamps, check the opened event's timestamp before
claiming its thread is the intended one.

The Operator Feedback Review queue shows comments beside the selected frame's
feedback and decision controls at
`/{workspace}/vision-events?useCase={useCaseId}&tab=review`. The tab appears
only with the VisionEventsReviewQueue feature and `view_vision_events`
permission; offer that link only after confirming both. Its composer also
requires `create_vision_events`; the route gives no additional API permission.
Review first opens a project picker rather than an arbitrary event. Starting a
session requires a folder-visible compatible
project, `dataset.upload` and `create_job`, reviewable frames and an available
lease. Starting claims the use case's review lease and remembers the selected
project for later sessions. Decisions write review records; saving added frames
can put images in the project and create jobs. Identify the use case, selected
project and those effects before asking the user to start.
Compatible project types are object detection, instance segmentation, keypoint
detection and classification; a project without a stored type defaults to
object detection. Suggested projects must share a prediction class when
candidate frames have predictions. When all candidate frames lack predictions,
compatible visible projects are offered without class overlap.

A queue frame needs a live non-feedback event within the lookback window,
operator feedback, and a usable `images[].inputSourceId`, falling back to
`images[].sourceId` for a rendered image. Search filters carried into the
session can narrow the queue. A live review decision, missing Source record,
or frame already in the chosen project excludes it. Frames with the same
source can be deduplicated.
A displayed zero marked as a lower bound may still hide reviewable frames.
An empty queue shows no eligible frame currently returned; an unavailable
queue reveals nothing about eligibility. Neither establishes that the event
has no feedback or comments. Inspect a known non-feedback event in Search or
list its comments at the exact timestamp. An `operator_feedback` record itself
has no Search comment thread.

With read access, find the event and its `timestamp` with
`vision_events_query(use_case_id=..., event_id=...)` before reading or posting;
page through results when needed to distinguish repeated IDs. Without read
access, get the exact timestamp through an authorized app or connection before
acting on a specific occurrence. When several events share an
`eventId`, pass the selected event's exact timestamp to
`vision_events_comments_list(use_case_id, event_id, timestamp)` and
`vision_events_comment_create(use_case_id, event_id, body, timestamp)`;
omitting it selects the most recent event with that ID. Keep the timestamp as
returned, including its fractional seconds and offset. Before posting, tell
the user that everyone who can see the event can see the comment, and that
later deletion leaves its earlier text in revisions while the event is
readable. An OAuth connection posts as its person; a raw API key posts as
itself, not as a workspace member. Neither identity changes the review verdict.

An authorized `vision_events_comments_list` response with `comments: []`
shows no comments on that resolved event at read time. A 403 can mean missing
scope or permission; a 404 can mean a hidden use case, missing API-key scope,
wrong ID, or an event outside retention. Neither refusal proves the thread is
empty. Check access, ID and retention before retrying. A 409 on editing a
deleted comment is final for that comment; ask whether to post new text instead.

With read access, list comments before editing or deleting to get `commentId`,
`eventTimestamp`, `createdBy`, `canEdit` and `canDelete`. The list returns
comments oldest first with their revisions. Author names are display names and
may be empty; do not invent a name or email. A write-only or manage-only
credential may be unable to read the thread. A 403 or 404 read refusal does
not prove a comment is absent or a previous write failed. Use a read-capable
authorized connection or the web app when the signed-in user can view the
event, or report the state as uncertain. Use
`vision_events_comment_edit(use_case_id, event_id, comment_id, body)` only when
`canEdit` is true. Only the author can edit, and editing replaces the current
body while preserving earlier text in `revisions`. Use
`vision_events_comment_delete(use_case_id, event_id, comment_id)` only when
`canDelete` is true and the user has confirmed deletion. The author or a member
with Manage Vision Events permission can delete. A deleted comment remains in
the thread with an empty body and its earlier text in `revisions`; it cannot be
edited or restored. A raw API key comments as that key, so another key cannot
edit its comments. The platform permits an author to delete their own comment
with write access, or a manager to moderate another author's with manage
access. An MCP catalog that declares only `vision-events:write` for deletion
rejects manager-only OAuth access before the platform checks permission. Check
the connected catalog before promising manager-only MCP moderation; use the
app if that gate remains.

The in-app Solutions agent uses the signed-in user's permissions for
`visionEvents.comments`, `visionEvents.addComment`,
`visionEvents.editComment` and `visionEvents.deleteComment`.
Pass `useCaseId` and `eventId`; carry the returned `eventTimestamp` into later
reads and posts when IDs repeat. Edit and delete take `commentId`, not a
timestamp. A `comments` page may omit older comments
(`omittedOlderComments`): pass `olderCursor` verbatim as `before`. For a
`bodyTruncated` comment, read it by `commentId` before replacing its whole
text. For history, read that single
comment with `includeHistory:true` to get revision IDs. Then use `commentId`
with `revisionsBefore` for omitted older revisions, or `commentId` with
`revisionId` for an omitted revision body. Do not describe a bounded page as
the full discussion. Interpret `created`, `edited`, `unchanged`, `deleted`,
`already_deleted`, `not_allowed`,
`conflict` and `not_found` as distinct outcomes; `unchanged` and
`already_deleted` do not mean this call changed anything.

If a create, edit or delete response is lost or a server error leaves its
outcome uncertain, do not blindly retry. With read access, list the exact
event's comments and inspect current text, `deletedAt` and revisions before
deciding what happened. A second create could duplicate a comment; a second
edit could overwrite newer text. A missing post may still be saving, so verify
before reposting. If a web post fails after moving to another Review frame,
reopening that event in the same page restores its unsent draft and error;
check the thread before posting the restored text. Report a post as saved only
after its write succeeds or its thread confirms it. For uncertain moderation
of another author's comment, a read-capable connection can establish observed deletion
from `deletedAt`, but a thread read cannot establish that the workspace audit
entry was written. Confirm the audit only with an authorized audit read or a
receipt; otherwise say its status is unverified. If the thread cannot be read,
keep deletion uncertain. A null `deletedAt` can race the first request and is
not proof it failed. Never repeat deletion solely to seek an audit entry.

Deleting the parent event or use case makes its comments and revisions
unreadable and starts physical purge, regardless of the media option. Purge
failure may queue a retry, and queueing itself can fail. A 404 on a deleted or
aged-out event proves neither physical purge nor that no discussion existed.

## Deleting events and optional media

Ask the user to confirm the use case, event IDs and whether media should also be
removed before `vision_events_delete`; a request accepts at most 1,000 event
IDs and deletes every live occurrence of each ID in that use case. Disclose
that all their comment threads and revisions will become unreadable. The
operation also attempts to remove deleted events from event lists and record
the deletion in the workspace audit log.
Event deletion is soft; media stays by
default. `delete_media=true` permanently removes only media with no other live
event, project, Dataset, Eval Dataset or bucket-mirror references. It additionally
needs `project:update` with `vision-events:manage`; folder-scoped API keys cannot
request media deletion. Read `deleted`, `notFound` and `media.deleted/kept/failed`:
kept media was not removed, and cleanup failure can follow successful event
deletion. Report those outcomes separately from unverified comment purge. If
the response is lost, inspect authorized event and exact-thread state before
considering another write; `notFound` on a retry may mean the first delete
succeeded and cannot redo media cleanup. If a read is inconclusive or refused,
report the deletion state as uncertain.

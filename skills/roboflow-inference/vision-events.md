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

## Operator Feedback Review

Open `/{workspace}/vision-events?useCase={useCaseId}&tab=review` for the
Operator Feedback Review queue. The Review tab appears only when the workspace
has the `VisionEventsReviewQueue` feature and the signed-in user has
`view_vision_events`. It opens a project picker, not an arbitrary event. A
session needs an eligible selected project, `dataset.upload` and `create_job`,
reviewable frames, and an available review lease. Suggested projects must be
folder-visible and of a compatible type: object detection, instance
segmentation, keypoint detection, or classification (a missing project type
defaults to object detection). When candidate frames have predictions, a
project must share a prediction class; when none has predictions, compatible
projects can be offered without class overlap.

A queue frame needs a live event in the lookback window with operator feedback
and a usable input source ID (falling back to its rendered source ID). Search
filters carried into the session can narrow the queue. Live review decisions,
missing Source records, and frames already in the selected project exclude
results. Frames sharing a source ID are deduplicated. A displayed zero marked
as a lower bound can still hide reviewable frames. No eligible project or
frame means no actionable result in this Review session; it does not establish
that an event has no feedback or comments. For a known event, use Search or
`vision_events_comments_list` instead.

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
mark an event correct, incorrect, or inconclusive, change its feedback status,
or make an Operator Feedback Review decision. They appear on the selected
non-feedback event's detail view in Search at
`/{workspace}/vision-events?useCase={useCaseId}&tab=search&eventId={eventId}`
and beside operator feedback for a selected, eligible Review queue frame.
The Review tab grants no extra comment permission: composing requires
`create_vision_events` and an active use case. Before posting, tell the user
that everyone who can see the event can see the comment and that deleting it
later leaves its earlier text in revisions while the event remains readable.
An inactive use case can retain a readable thread but refuses new comments and
edits; that write refusal does not prove the event or comments are absent.
For a refused write, check use-case status and the caller's scope and role
before seeking access or retrying.

The Search URL selects by `eventId` alone. If that ID occurs at several
timestamps, it cannot guarantee the intended occurrence. Find the event and
its `timestamp` with `vision_events_query` before commenting. When several
events share an `eventId`, pass the selected event's exact timestamp to
`vision_events_comments_list(use_case_id, event_id, timestamp)` and
`vision_events_comment_create(use_case_id, event_id, body, timestamp)`;
omitting it selects the most recent event with that ID. Use the timestamp as
returned, including its fractional seconds and offset. Use the timestamped
MCP list call to inspect the exact thread when a Search link is ambiguous.

With a read-capable credential, list comments before editing or deleting to
get `commentId`, `eventTimestamp`, author identity, `canEdit` and `canDelete`.
Use `vision_events_comment_edit(use_case_id, event_id, comment_id, body)` only
when `canEdit` is true. Only the author can edit, and editing replaces the
current body while preserving earlier text in `revisions`. Use
`vision_events_comment_delete(use_case_id, event_id, comment_id)` only when
`canDelete` is true and the user has confirmed the event, comment text, author
and deletion. The author or a member with Manage Vision Events permission can
delete; removing another author's words is moderation. The platform API
accepts `vision-events:manage` for moderation, but the connected MCP tool's
declared scope determines whether manager-only OAuth can invoke it. A deleted
comment remains in the thread with an empty body and its earlier text in
`revisions`; it cannot be edited or restored. An OAuth connection comments as
its user; a raw API key comments as that key, so another key cannot edit its
comments. A write-only or manager-only credential may not read the thread:
a read refusal does not prove a comment is absent or a write failed.
Use an authorized read-capable credential or report the state as uncertain.
An empty `comments` list from `vision_events_comments_list` for a confirmed
live, exact event means that resolved thread is empty; a 403 or 404 does not
establish that.

The in-app Solutions agent's `visionEvents.comments`, `addComment`,
`editComment` and `deleteComment` act as the signed-in user, subject to that
user's permissions. Its comment pages are bounded: if `omittedOlderComments`
is nonzero, pass `olderCursor` as `before` to read older comments. Before
editing `bodyTruncated` text, fetch that `commentId` in full. To inspect
history, call `visionEvents.comments` with `commentId` and
`includeHistory=true` to obtain revision IDs. Page older revisions with
`revisionsBefore`; fetch any `bodyOmitted` or `bodyTruncated` revision by
`revisionId` before asserting its contents. Omitted text or pages do not show
that no older discussion exists. Its comment read and add actions also select
the most recent event with an ID when
`eventTimestamp` is omitted, so pass the selected event's timestamp.
For in-app actions, use `created` or `edited` with the returned `comment` as
confirmation; `unchanged` and `already_deleted` do not mean this action made
a change. Treat `not_allowed`, `not_found` and `conflict` as refusals to
investigate rather than successful posts. Post only when the user asks; show
and confirm agent-written wording first. Before moderating someone else's
comment, identify its author and text and confirm that deletion with the user.

If a create, edit or delete response is lost or a server error leaves its
outcome uncertain, use a read-capable credential to list the exact timestamped
thread before considering another write. For an edit or deletion, pass the
comment's `eventTimestamp` to the list call and inspect its current body,
`deletedAt` and revisions. A second create could duplicate a comment, and a
second edit could overwrite newer text. An empty thread while the first post
may still be in flight does not prove failure; do not blindly repost. If read
access is refused, obtain authorized read access or report uncertainty.
The web app restores a failed in-flight post's draft and error when that event
is reopened after moving away. Report a post as saved only from a confirmed
create response with its `commentId` or from a read of the saved comment;
an unsent draft is not a post.

After an uncertain moderation delete, a read-capable credential may observe
`deletedAt` in that exact thread. Report observed deletion separately from
audit confirmation: deletion can persist before moderation audit writing
fails. Without a readable thread, leave deletion state uncertain. Do not
repeat deletion merely to seek an audit entry.

## Deleting events and optional media

Before `vision_events_delete`, explain that deleting the parent event makes
its comments and revisions unreadable and initiates physical purge regardless
of `delete_media`. Deleting a use case also makes its threads unreadable and
initiates purge. Purge or retry queueing can fail, so an unreadable thread does
not prove physical cleanup completed. Ask the user to confirm the use case,
event IDs, affected threads, list memberships and whether media should also be
removed. An ID-only delete can affect several timestamped occurrences with the
same ID. Event deletion is soft; media stays by default. `delete_media=true`
permanently removes only media with no other live
event, project, Dataset, Eval Dataset or bucket-mirror references. It additionally
needs `project:update` with `vision-events:manage`; folder-scoped API keys cannot
request media deletion. Read `deleted`, `notFound` and `media.deleted/kept/failed`:
kept media was not removed, and cleanup failure can follow successful event
deletion. Report those outcomes separately from unverified comment purge. A
deleted or aged-out event has no readable thread. After an uncertain event
delete, check current events and exact comments only when authorized; a 404
comment read establishes unreadability, not completed purge. Do not blindly
repeat the deletion.

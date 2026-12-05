# Live camera controls and recovery

Read `skill://roboflow-apps/stream-preview/SKILL.md` for the app-specific flow. This page covers Cloud Stream cards, not edge device streams.

## Open or reuse a camera

For a Cloud Stream, `streams_connect(source_id=...)` opens a new card on a **known** source; omitting arguments creates a new session each time. Pass `workspace_id` when the source's workspace is known; otherwise the tool resolves the connection's workspace. Reopen a known session with `streams_connect(stream_session_id=...)`, without `source_id`; include `workspace_id` if needed. Carry the returned `session.id` as `stream_session_id`, its `sessionRevision` as the current revision, and its `workspace` as `workspace_id` for follow-up calls. A source ID is not a session ID.

If creation is uncertain, inspect the existing card before trying again; a call with no `request_id` gets a fresh ID and can create another session. Retry creation only with the same explicit `request_id` and other arguments, including whether `source_id` and `workspace_id` were omitted. If no session ID can be recovered, report the uncertainty and ask whether to open a new card despite the possible duplicate session.

The app's main source picker offers **Computer webcam**, **Phone camera**, and **Add Video Source**. Its app manual still promises a general existing-workspace-stream chooser, but that chooser is absent. **Connect a Camera** under **Add Video Source** can open a camera listed under a selected Connector. Do not promise a general saved-camera list or create another source just to find a known one.

Under **Add Video Source**, **Camera URL** can save a source reachable from the internet when available; a private RTSP/RTSPS or USB camera needs a reachable Connector. Verkada, Cloudflare Stream, and RTMP/RTMPS setup options can appear when supported. These setup choices do not turn the main picker into a workspace-wide saved-camera list. For a temporary phone or webcam source, keep its capture page open; renew an expired pairing through the card instead of saving a new camera.

A direct Camera URL save returns `sourceId`; a Connector camera save returns `cameraId`, and its registered source later has a separate `sourceId`. Select by `sourceId` when available. The card tracks a Connector camera by both its connector and camera IDs while registration is pending; do not invent a source ID or save the camera again.

## Choose the control

Route “stop showing video” to **Stop preview** on the affected card. It releases that card's viewer lease and media, stops renewal of that viewer's bounded processing lease, and leaves the saved camera and other viewers alone. It does not confirm that Workflow processing has stopped. **Resume preview** obtains viewing again without starting a Workflow. **Close fullscreen** only changes the card's size. There is no model-facing tool for this card-local viewer action; if the client cannot operate the card, ask the person to use its control and do not claim that viewing stopped.

If “stop the stream” could mean hiding this viewer, stopping Workflow processing, or stopping an edge feed, clarify the intended action before calling a processing tool. If no source is selected or the session is idle, say what the card actually shows and offer its available source choices; do not report a camera or Workflow as running.

Route “stop detection” or “show the camera without overlays” to the card's separate **Stop processing**, or call `streams_preview_stop(stream_session_id=..., expected_session_revision=..., request_id=..., workspace_id=...)`. Read `streams_preview_status(stream_session_id=..., workspace_id=...)` for the latest `sessionRevision` before a model call. The workspace argument is optional when the connection resolves it. Do not call stop without a real session ID and revision. If status is already `stopping`, keep checking; if it is `stopped` or `idle`, report that no processing is active. A `stopping` result is pending: read status until processing is stopped, and report pending if it cannot be confirmed. After an uncertain stop response, read status first; if retry is still needed, repeat the **same** request ID, expected revision, session and workspace arguments. On a stale-revision refusal, read current status and decide the next action from that state. Do not repeat a successful `streams_preview` run to stop or resume viewing; it starts a credit-consuming Workflow run.

## Diagnose playback

For black, frozen, or flickering video, keep the same card and read `streams_preview_status(stream_session_id=..., workspace_id=...)` for server session state. Use the card's current `cameraStatus` and playback reports for source and viewer evidence; the tool's model-visible summary does not prove either. Connected source, running processing, signaling success, and a first frame do not establish continuing playback. Claim that viewing works only with advancing frames on the affected viewer; for HLS, the app can report steady playback after frames advance through a viewer lease renewal. If only a first frame is known, say so and ask whether playback stays steady. If the card shows **Retry Connection** after saving a camera, use it on that saved camera instead of saving it again; an offline existing camera needs its connection checked and refreshed. A media retry or **Resume preview** does not create a camera or start processing. If the source is unavailable, the session expired, or playback cannot be confirmed, report that state and offer the corresponding connection or playback recovery from the app manual without claiming a working viewer.

For a known B-frame camera, raw playback needs HLS. If the card or host cannot play its HLS stream, direct the user to that source's Cloud Streaming page for supported playback rather than claiming the viewer works or retrying WHEP. If a status call is refused, report that the server state could not be checked and ask the person to inspect the card or obtain access; do not infer a successful stop or working playback from the card's earlier state.

## Effects and navigation

Before asking the user to approve a new operation, identify its effects: opening with no session creates a preview session; adding a video source saves a workspace camera; `streams_preview` starts a credit-consuming Workflow execution; **Stop processing** affects that session's execution. Viewer controls and fullscreen do not change a shared camera or its settings. Keep camera credentials and media grants in the app. For a website fallback, use an authoritative source-page URL when returned; otherwise navigate from the workspace's Cloud Streaming tab (`/{workspaceUrl}/deployments?tab=cloud-streaming`), using its URL slug rather than the session ID.


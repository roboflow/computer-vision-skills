# Cloud Streaming integration code

For actions in the connected workspace, use the available [Cloud Stream tools](workflows.md#managed-cloud-streams). For application code, match the user's requested interface or existing stack. Check the installed SDK exports first. Use the [workspace HTTP API](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/quickstart.md#http-api) directly for HTTP requests, other languages or missing SDK features. Never fall back to hosted WebRTC inference.

Confirm the camera, destination, Workflow and permission for paid processing before starting. Previews consume credits and can trigger Workflow sinks. Keep `ROBOFLOW_API_KEY` on a trusted backend. Set `ROBOFLOW_WORKSPACE` to the workspace slug and `WORKFLOW_SLUG` to a saved Workflow. For EU workspaces set `ROBOFLOW_REGION=eu` before importing Python packages.

## Discover cameras and manage jobs

Use HTTP or the Roboflow Python SDK for workspace operations, including source registration, groups and ongoing deployments. Both Inference SDKs accept a connected source ID. Neither lists sources.

Previews stop after 1 hour at most. On a connected camera, a preview stops after 10 minutes if nobody watches the video. Reading predictions alone does not extend that timer. For continuous processing, start a [deployment](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/run-a-workflow.md) on a connected camera through HTTP or `workspace.cloud_streaming`.

The API key needs the `video-inference-job:create`, `video-inference-job:read`, `workflow:read` and `model:infer` scopes. The Roboflow Python SDK also needs `workspace:read` because `rf.workspace(...)` requests the workspace. A missing scope returns 404, or 403 when adding a camera by URL or publishing a webcam.

These examples use automatic GPU sizing (`autoSize: true`), which requires a workspace-wide API key even for connected cameras. With a folder-scoped key, use manual sizing on an authorized connected camera through HTTP or the Roboflow Python SDK. Omit `autoSize` and set `processorSize`. The saved Workflow must also be in the key's folders. Leave out `recoveryPolicy` or send `none`, since `always` is refused. A folder-scoped key cannot check the Workflow's inputs and outputs or request a watch grant, so read predictions with [Live Results](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/live-results.md).

- HTTP: send `GET /{workspace}/video-sources/v1` to `https://api.roboflow.com` (EU: `https://api.roboflow.eu`) with the workspace key as a Bearer header. Select the approved camera's `id` from `sources`. For job creation, read `response.job.id` from the parsed JSON. Reuse the same idempotency key and body only to retry the same request.
- Python: install `roboflow>=1.8.0` or `roboflow-slim>=1.8.0`. Listing sources does not start a job.

```python
import os
from roboflow import Roboflow

rf = Roboflow(api_key=os.environ["ROBOFLOW_API_KEY"])
streams = rf.workspace(os.environ["ROBOFLOW_WORKSPACE"]).cloud_streaming
sources = streams.list_cloud_video_sources()["sources"]
```

For an approved test, use `streams.create_cloud_video_job` with `purpose` set to `preview` and a fresh idempotency key. Read `["job"]["id"]`, poll with `streams.iter_live_results(job_id)` and call `streams.cancel_cloud_video_job(job_id)` in `finally`. Follow the [Python quickstart](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/quickstart.md#python) for the full request.

## Python live inference

Install with `pip install --upgrade "inference-sdk>=1.13.0"`. The key needs the scopes above except `workspace:read`. A Python Inference SDK session starts a preview and always sends `autoSize: true`, so it requires a workspace-wide key. A folder-scoped key gets HTTP 400. Previews stop after 1 hour at most. On a connected camera, a preview stops after 10 minutes if nobody watches the video. Reading predictions alone does not extend that timer. For continuous inference or a folder-scoped key, start the job as described above and read it with `cloud.iter_live_results(job_id)`. Set `SOURCE_ID` to the selected camera ID. This example stops after the first prediction.

```python
import os
from inference_sdk import CloudStreamingClient

cloud = CloudStreamingClient(
    workspace=os.environ["ROBOFLOW_WORKSPACE"],
    api_key=os.environ["ROBOFLOW_API_KEY"],
)
session = cloud.stream(os.environ["SOURCE_ID"], workflow=os.environ["WORKFLOW_SLUG"])

@session.on_data()
def receive(outputs, event):
    print(event["seq"])
    session.close()

session.run()
```

For asyncio, use `await session.run_async()`. Results use WebSocket by default. Pass `results_transport="polling"` to `cloud.stream()` for HTTP polling. Closing stops further callbacks even within a batch and cancels this preview. Standalone readers `cloud.iter_live_results(job_id)` and `cloud.iter_live_results_async(job_id)` leave the existing job running.

For a local webcam or processed video, run `pip install --upgrade "inference-sdk[webrtc]>=1.13.0"`. Import `WebcamSource` from `inference_sdk.webrtc` and use `WebcamSource()` in place of the ID to publish a temporary source. For playback set `video_output` to the visualization output and register `@session.on_frame`. Keep callbacks short.

## Browser JavaScript

Install `@roboflow/inference-sdk` 0.5.0 or later. Use HTTPS or localhost and an authenticated proxy. Both webcam and connected-camera previews require a workspace-wide key. The [sample app](https://github.com/roboflow/inferenceSampleApp) runs on loopback.

Pass the authorized Workflow slug, a muted autoplay video element and a Stop button to `start`. Configure `IMAGE_OUTPUT` on the server for playback.

```js
import { cloudStreaming, connectors } from "@roboflow/inference-sdk";

async function start(workflow, video, stopButton, sourceId) {
  const controller = new AbortController();
  stopButton.onclick = () => controller.abort();
  let webcam;
  try {
    if (sourceId === undefined) {
      webcam = await navigator.mediaDevices.getUserMedia({ video: true });
    }
    const session = await cloudStreaming.useStream({
      connector: connectors.withProxyUrl("/api/cloud-streaming"),
      source: sourceId ?? webcam,
      workflow,
      video: true,
      signal: controller.signal,
      onData(outputs, event) { console.log(event.seq); },
    });
    video.srcObject = session.remoteStream() ?? null;
    await session.done;
  } catch (error) {
    if (error.name !== "AbortError") throw error;
  } finally {
    webcam?.getTracks().forEach(track => track.stop());
    video.srcObject = null;
    stopButton.onclick = null;
  }
}
```

A webcam publishes directly over WHIP. For a connected camera, pass its ID as the fourth argument to `start`. This skips local capture. Results use WebSocket by default or `resultsTransport: "polling"`. For predictions only, omit `video: true` and the video element assignments. Playback uses WHEP. Abort during startup or call `await session.cleanup()` once connected.

### Node proxy

Use a dedicated random `SESSION_SECRET` (generate it with `openssl rand -hex 32`) separate from the workspace key. Share it across replicas. Keep both secrets on the server. The signed session token lets any replica handle the next request.

This Express example assumes JSON parsing, origin or CSRF checks and a `requireAuth` middleware that sets a stable, tenant-scoped `req.user.id`. It allows every signed-in user to run one saved Workflow on their webcam or the configured camera. Adapt `authorize` to check each owner's permissions and return `null` to deny access.

```js
import { CloudStreamingClient } from "@roboflow/inference-sdk";

const cloud = new CloudStreamingClient({
  workspace: process.env.ROBOFLOW_WORKSPACE,
  apiKey: process.env.ROBOFLOW_API_KEY,
});
const handlePreview = cloud.createPreviewHandler({
  sessionSecret: process.env.SESSION_SECRET,
  authorize({ workflow, sourceId }) {
    if (workflow !== process.env.WORKFLOW_SLUG) return null;
    if (sourceId !== undefined && sourceId !== process.env.SOURCE_ID) return null;
    return { workflow, sourceId, videoOutput: process.env.IMAGE_OUTPUT?.trim() || undefined };
  },
});

app.post("/api/cloud-streaming", requireAuth, async (req, res) => {
  const controller = new AbortController();
  res.once("close", () => {
    if (!res.writableFinished) controller.abort();
  });
  const { status, headers, body } = await handlePreview(req.body, {
    ownerId: req.user.id,
    signal: controller.signal,
  });
  if (!res.destroyed) res.set(headers).status(status).json(body);
});
```

For EU workspaces set `apiBaseUrl: "https://api.roboflow.eu"` on the server client. See [preview.js](https://github.com/roboflow/inferenceSampleApp/blob/master/preview.js) for the loopback adapter. Use `createPreview()` only for custom stateful proxies.

## Credentials and shutdown

Send only scoped grants to the browser or media processor. Never print, log or share grant URLs, tokens or subscription responses. See [live results](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/live-results.md) for replay and gaps. Verify cancellation of test jobs through the dashboard or job status, including any `successorJobId`. Leave unrelated deployments running.

For stored files use [Cloud Jobs](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-jobs.md). For explicit local or edge execution see [self-hosted video](workflows.md#self-hosted-video).

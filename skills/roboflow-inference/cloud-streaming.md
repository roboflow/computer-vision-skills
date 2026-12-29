# Cloud Streaming integration code

For actions in the current workspace, use the available [Cloud Stream tools](workflows.md#managed-cloud-streams). For application code, follow the user's requested interface or existing stack. Keep the [workspace HTTP API](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/quickstart.md) available for direct requests, other languages and older SDK versions. Check the installed package before generating SDK calls. Never substitute a hosted WebRTC inference session.

## Find a connected camera

Choose one interface. Listing sources does not start processing. Set `ROBOFLOW_WORKSPACE` to the workspace URL slug and keep `ROBOFLOW_API_KEY` on the server. For EU workspaces set `ROBOFLOW_REGION=eu` before importing Python packages or pass `apiBaseUrl: "https://api.roboflow.eu"` to the JavaScript client.

### Direct HTTP

Send `GET /{workspace}/video-sources/v1` to `https://api.roboflow.com` (EU: `https://api.roboflow.eu`). Set the Authorization header to Bearer followed by the workspace key from the environment. Read the `sources` array. Keep credentials out of URLs and logs.

### Python with inference-sdk

```python
import os
from inference_sdk import CloudStreamingClient

streams = CloudStreamingClient(
    workspace=os.environ["ROBOFLOW_WORKSPACE"],
    api_key=os.environ["ROBOFLOW_API_KEY"],
)
sources = streams.list_cloud_video_sources()["sources"]
```

For asyncio, await the `_async` methods and use `async for` with `streams.iter_live_results_async(job_id)`.

### Python with roboflow

```python
import os
from roboflow import Roboflow

rf = Roboflow(api_key=os.environ["ROBOFLOW_API_KEY"])
streams = rf.workspace(os.environ["ROBOFLOW_WORKSPACE"]).cloud_streaming
sources = streams.list_cloud_video_sources()["sources"]
```

### Node.js with @roboflow/inference-sdk

```js
import { CloudStreamingClient } from "@roboflow/inference-sdk";

const streams = new CloudStreamingClient({
  workspace: process.env.ROBOFLOW_WORKSPACE,
  apiKey: process.env.ROBOFLOW_API_KEY,
});
const { sources } = await streams.listCloudVideoSources();
```

## Run a Workflow and stop it

Confirm the camera, Workflow and approval for paid processing before starting. Follow the [quickstart](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/quickstart.md) for request bodies and [live results](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-streaming/live-results.md) for reconnects. For a temporary test, set `purpose` to `preview`. Reuse the same idempotency key and body when retrying an uncertain start.

- Both Python clients use `streams.create_cloud_video_job`, `streams.iter_live_results(job_id)` and `streams.cancel_cloud_video_job(job_id)`.
- In Node.js use `streams.createCloudVideoJob`, import `followCloudResults` from `@roboflow/inference-sdk` for WebSocket results, and call `streams.cancelCloudVideoJob({ jobId })` to stop processing.
- With HTTP, use a workspace Bearer credential for platform calls. Send only the scoped results grant to the processor.

Closing a reader leaves the job running. Cancel a test job in `finally` and check its state and any `successorJobId` until shutdown is confirmed. For recorded files use [Cloud Jobs](https://docs.roboflow.com/deployment/roboflow-cloud/cloud-jobs.md). For explicit local or edge execution see [self-hosted video](workflows.md#self-hosted-video).

# Roboflow Agent Plugin

Find a pretrained object detector, label images, train and evaluate computer vision models, or build a Workflow to analyze video. The plugin connects your assistant to Roboflow through MCP.

Install the official Roboflow plugin for your client to connect your Workspace and use Roboflow's computer vision skills.

## Try a computer vision task

| Ask your assistant | What to check |
|---|---|
| Find a pretrained model that detects both people and forklifts. | [Compare the classes, license and available versions](skills/roboflow-universe/SKILL.md#searching-universe) before testing one frame. |
| Preview labels on one conveyor image before I label the batch. | [Review the predictions](skills/roboflow-data-management/SKILL.md#auto-label-batches) for missed or duplicate boxes. Starting a batch requires separate approval. |
| Which defects does my detector miss most often? | [Inspect the evaluation](skills/roboflow-training-and-evaluation/model-diagnosis.md#defect-detection) for missed scratches and dents, then review examples before retraining. |
| Count trucks entering the yard in this clip. | [Test a line crossing](skills/roboflow-inference/video-measurement.md#count-vehicles-crossing-a-line) in the requested direction and compare it with a manual count. |
| How long is each sponsor logo visible in a baseball game? | [Check logo detections on a short clip](skills/roboflow-inference/video-measurement.md#measure-sponsor-logo-exposure) and combine overlapping intervals for each sponsor. |

## Install as a plugin

Choose your client below. Sign in to Roboflow, choose your Workspace, review the requested access, and select **Allow** when prompted. The official integrations use OAuth; you do not need an API key or a separate manual MCP connection.

### Claude

Open [Roboflow in the Claude directory](https://claude.ai/directory/roboflow) and add it to Claude. You can also find Roboflow under **Customize → Plugins**.

<a id="chatgpt"></a>
<a id="codex"></a>

### ChatGPT and Codex

Open the [official Roboflow plugin listing](https://chatgpt.com/plugins/plugin_asdk_app_6ac2713d52dc8191913b283379e39840) and select **Install plugin**. ChatGPT and Codex share this installation and its connected Roboflow account. You do not need to register this GitHub repository as a separate Codex marketplace.

### Cursor

Add Roboflow from the [Cursor marketplace](https://cursor.com/marketplace/roboflow), or run `/add-plugin roboflow` in Cursor. The plugin includes the MCP server and Roboflow skills.

<a id="microsoft-copilot-cowork"></a>

### Microsoft Copilot

Open [Copilot Plugins](https://copilot.cloud.microsoft/plugins), select **Cowork**, and search for **Roboflow MCP**. Open the published plugin and select **Connect**. Use an eligible Microsoft 365 work account with a Copilot license and access allowed by your organization.

### Claude Code

Install the official Roboflow plugin:

```bash
claude plugin marketplace add roboflow/computer-vision-skills
claude plugin install roboflow
```

Connect your Workspace and verify the connection:

```bash
claude mcp login plugin:roboflow:roboflow
claude mcp list
```

The Roboflow server should show **Connected**. Add `--no-browser` to the login command if you need to open the authorization link yourself.

[![Watch the Claude Code connection walkthrough](https://roboflow.com/connector-setup/2026-12-03/claude-code.webp)](https://roboflow.com/connector-setup/2026-12-03/claude-code.mp4)

### Other MCP clients

Ask your agent to fetch [Roboflow Agent Setup](https://docs.roboflow.com/agents/setup.md) and follow the instructions for its client. Use a manual MCP connection only when your client has no official Roboflow integration or you specifically need one. Keep a single Roboflow connection.

## Install standalone skills

If you want the skills without the MCP server bundle — for example, with an agent that doesn't speak the plugin manifest format — install them directly:

```bash
npx skills add roboflow/computer-vision-skills
```

Install a single skill:

```bash
npx skills add roboflow/computer-vision-skills --skill roboflow-inference
```

By default this installs into `./.claude/skills/` for the current project. Pass `-g` for `~/.claude/skills/` (global).

The `npx skills` CLI works with any agent that reads `SKILL.md` files from `.claude/skills/` — Claude Code, Cursor, OpenCode, and others. See [`vercel-labs/skills`](https://github.com/vercel-labs/skills) for the full CLI reference.

## Available skills

- **roboflow-api-reference**: REST API and inference API references
- **roboflow-batch-processing**: running a Workflow over many images or videos with batch processing, monitoring jobs, and downloading results
- **roboflow-cloud-storage**: connecting S3/GCS buckets to mirror images and videos into a workspace
- **roboflow-custom-apps**: finding, creating, editing, and previewing Custom Apps, with signed-in publication guidance
- **roboflow-custom-weights-upload**: uploading locally trained model weights (YOLO, RF-DETR, YOLO-NAS, PaliGemma, Florence-2) with the Python SDK
- **roboflow-data-management**: uploading images, labeling, dataset organization
- **roboflow-inference**: running inference, workflows, workflow templates
- **roboflow-model-journey**: choosing and trying a model and putting it on a project's live endpoint
- **workflow-from-eval**: build or improve a Workflow using eval-driven search; for open-ended business problems with images or video, or comparing alternatives
- **roboflow-plans-and-pricing**: Roboflow plans and credit usage
- **roboflow-product-navigation**: where features live in the Roboflow product
- **draw-vision**: drawing computer vision annotations, labels, and predictions over images and videos with JavaScript or Python
- **roboflow-training-and-evaluation**: training models, diagnosing why a model underperforms, and improving accuracy
- **roboflow-universe**: searching and using Roboflow Universe

## MCP and skills

The [Roboflow MCP server](https://mcp.roboflow.com/) exposes live tools for projects, images, annotations, versions, models, Workflows, Universe, and feedback. Skills own the expert guidance and workflow playbooks.

That separation keeps the install model simple:

- MCP server: live Roboflow tools and authenticated API access
- Plugin skills: durable product guidance and workflow playbooks
- This repo: canonical source for skill updates and plugin distribution

### API-key fallback

Use this only when your client cannot complete OAuth or you need a headless
API-key connection. Obtain a private key from
[Roboflow settings](https://app.roboflow.com/settings/api), then configure your
client to send it in the `x-api-key` header to `https://mcp.roboflow.com/mcp`.

For clients that support environment expansion in MCP JSON configuration:

```json
{
  "mcpServers": {
    "roboflow": {
      "type": "http",
      "url": "https://mcp.roboflow.com/mcp",
      "headers": {
        "x-api-key": "${ROBOFLOW_API_KEY}"
      }
    }
  }
}
```

Load `ROBOFLOW_API_KEY` into the environment of the process running the client,
using a secret manager or a gitignored `.env` that you explicitly load. A `.env`
file is not automatically loaded by this plugin. If your client uses a different
configuration format or does not expand environment variables, use its supported
secret-to-header configuration instead of this JSON example. Configure one
Roboflow connection, avoiding duplicate plugin and manual server entries.

When switching an existing OAuth connection to an API key, sign out of that
connection or clear its saved OAuth credentials so the client stops sending an
`Authorization: Bearer` header. The server prefers that header over `x-api-key`
when both are present, so adding the API-key header alone may still use the
OAuth workspace and permissions.

Never paste a private key into chat or commit it. To return to OAuth, remove the
API-key header configuration and reconnect.

## Contributing

Skills are markdown. Open a PR with edits or a new folder under [`skills/`](skills/). Each new skill must have a `SKILL.md` at its root with `name` and `description` frontmatter. Read [`AUTHORING.md`](AUTHORING.md) before editing: some files also have a ChatGPT version that may need the same change.

### Plugin development

The files in this repository are also used to build and release the published plugins. Package manifests, local plugin testing, and ZIP builds are maintainer workflows, separate from the installation steps above.

- [Skill authoring and the shared ChatGPT/Codex package](AUTHORING.md)
- [Local plugin manifests and release automation](release/README.md)
- [ChatGPT/Codex package releases](chatgpt/RELEASE.md)
- [Microsoft Copilot package development](cowork/README.md)

## License

Apache-2.0

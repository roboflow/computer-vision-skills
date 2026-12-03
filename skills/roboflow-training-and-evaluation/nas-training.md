# RF-DETR NAS (Neural Architecture Search)

NAS trains one RF-DETR parent and searches its architectures for a speed/accuracy frontier.

- **What:** Each frontier child has mAP and measured latency on target hardware (for example, Jetson or T4). Roboflow selects a winner per metric and hardware bucket, but `models_list` exposes only one flattened `recommended` flag per child. Read [NAS results](./nas-results.md) before choosing for a specific target.
- **Tasks:** Object Detection (`rfdetr-nas`) and Instance Segmentation (`rfdetr-nas-seg`).
- **When to use:** When you want the best speed/accuracy tradeoff for a specific deployment target and don't want to A/B-test sizes manually. Especially valuable for edge hardware where latency budgets are tight.
- **Phases:**
  1. **Parent training** — trains the one parent model the search draws from. This is the bulk of the wall-clock.
  2. **Mining** — searches architectures inside the trained parent and evaluates candidates to build the Pareto frontier (latency vs mAP). Candidates are derived from the parent rather than each being trained from scratch, so they appear in a burst near the end of the run. Each becomes a regular model you can deploy.
- **Model IDs:** `rfdetr-nas-parent` (Standard — use this by default), `rfdetr-nas-pecoret-parent` (Fast), `rfdetr-nas-base-parent` (Plus) for object detection; `rfdetr-nas-seg-parent` for instance segmentation.
- **Prerequisites — check both before offering NAS:**
  1. **≥15 validation images.** `versions_get` returns `splits.valid`; below 15 the train call fails with `insufficient_validation_images_for_nas`, and waiting will not help — the user must generate a version with a larger validation split.
  2. **Plan entitlement.** NAS is included on Core and Growth; other plans need a workspace grant. Basic/starter/sandbox/research/trial need an upgrade; enterprise/legacy should contact sales. MCP cannot check entitlement ahead of time. On `nas_not_available_for_plan` from `trainings_create`, use the error's `plan` to explain the limit; do not retry. Offer `rfdetr-medium` for detection or `rfdetr-seg-medium` for segmentation, but get approval for that model and its credits before starting it. Do **not** substitute a hyperparameter sweep.
- **Start a run:** `trainings_create(project_id, version_number, model_type="rfdetr-nas-parent")`. NAS launches through the normal training tool; there is no separate engine parameter. (The UI equivalent is the Train page with `?engine=nas`.) Results land at `/{workspace}/{project}/nas-runs/{versionId}`.
- **Nothing to hand-tune:** a NAS parent's whole hyperparameter surface is `epochs` (default 200, range 100–300). There are no learning-rate or loss-weight knobs, because the architecture search *is* the sweep.
- **Reading a run and selecting a hardware target:** Read [NAS results](./nas-results.md) before interpreting child metrics or choosing a model. It covers paging, latency formats, and the limits of recommendation flags.
- **Deploy:** Each NAS-produced model deploys like any other — pick one and use it as a normal Roboflow model. Call it the hardware-recommended child only when an authoritative `recommendedByHardware` entry actually says so; otherwise it is the child the user chose from the frontier. Inference type is `rfdetr-nas` / `rfdetr-nas-seg`, but it's served through the standard inference paths.
- **References:** [RF-DETR paper (arxiv)](https://arxiv.org/html/2511.09554v2), [ICLR 2026](https://openreview.net/forum?id=qHm5GePxTh), [What is NAS? (blog)](https://blog.roboflow.com/neural-architecture-search/).

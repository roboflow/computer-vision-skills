---
name: roboflow-training-and-evaluation
description: Use when training Roboflow models, diagnosing why a model underperforms, improving accuracy, or setting up a production feedback loop — covers architecture selection, model IDs, checkpoints, Model Evaluation (confusion matrix, per-class metrics, MCP eval tools), the diagnosis-first improvement playbook, and Active Learning through the Project Model Workflow block.
---

> **For agents:** This skill is authored in [`roboflow/computer-vision-skills`](https://github.com/roboflow/computer-vision-skills). If your client already has it loaded as a skill (for example from a Roboflow plugin), use that copy. The `skill://roboflow/<name>/SKILL.md` MCP resources serve the same skills for clients that don't have them loaded.

# Training & Evaluation on Roboflow

## Training Flow

```
Upload/Annotate Images
  → Reuse a ready version with matching data and splits, or generate a new version
    → Pick Model Architecture + Size
      → Pick Checkpoint (COCO, Universe model, or previous version)
        → Train
          → Evaluate (auto-runs for paid users)
```

**Version = frozen snapshot.** Check `versions_get`; reuse a ready version when its data and splits match. `versions_generate` applies baked transforms through the REST route. Use `trainings_describe_recipe` and `train_recipe` for online transforms. Read [version reuse and training recipes](./training-recipes.md) before starting runs.

Choose resize by project type. For oriented detection, `versions_generate(project_id, preprocessing)` accepts `Fit (black edges) in`; it rejects `Stretch to`, `Fit within`, and `Fit (reflect edges) in` for new versions. Older versions remain usable. Confirm preprocessing before generation; see `skill://roboflow/roboflow-data-management/SKILL.md` for the request shape.

For native oriented detection, read [oriented-detection.md](./oriented-detection.md).

## Available Model Architectures

### Object Detection

| Architecture | Sizes | Default Resolution | Notes |
|---|---|---|---|
| **RF-DETR** | Atto, Femto, Pico, Nano, Small, Base, Medium, Large, XL, 2XL | 380-880 (varies by size) | Best accuracy among named sizes; see RF-DETR NAS |
| Roboflow 3.0 | Fast, Accurate, Medium, Large, XL | 640x640 | YOLOv8-based. Medium+ require paid plan |
| YOLO26 | n/s/m/l/x | 640x640 | Also supports seg + pose |
| YOLOv12 | n/s/m/l/x | 640x640 | OD only |
| YOLOv11 | n/s/m/l/x | 640x640 | Also supports seg + pose |
| YOLOv8 | n/s/m/l/x | 640x640 | Also supports seg + pose |
| YOLO-NAS | Small, Medium | 640x640 | |
| YOLOLite CPU | n/s/m/l/x | 640x640 | Edge-optimized, beta |
| YOLOLite GPU | n/s/m/l/x | 640x640 | Edge-optimized, beta |
| **Roboflow Instant** | single | N/A (no resize) | Few-shot, free, OD only |

### Instance Segmentation

| Architecture | Sizes | Default Resolution |
|---|---|---|
| **RF-DETR Seg** | Nano, Small, Medium, Large, XL, 2XL | 312-768 (varies) | Pico and Base not available for seg |
| Roboflow 3.0 Seg | Fast, Accurate, Medium, Large, XL | 640x640 |
| YOLO-seg | v8/v11/v26 (n/s/m/l/x each) | 640x640 |
| SAM 3 (Segment Anything 3) | Large | 1008x1008 |

### Semantic Segmentation

| Architecture | Sizes | Default Resolution |
|---|---|---|
| DeepLabV3+ | Base | >=512x512 |

### Classification

| Architecture | Sizes | Default Resolution |
|---|---|---|
| ViT | Base | 224x224 |
| ResNet | 18/34/50/101 | 224x224 |
| ConvNeXt | Nano, Tiny, Small, Base, Large | 224x224 |
| DINOv3 | Base, Small | 224x224 |

### Keypoint / Pose

| Architecture | Sizes | Default Resolution |
|---|---|---|
| **RF-DETR Pose** (`rfdetr-keypoint-two-stage`) | Detector and keypoint head selected separately | See the project's training recipe |
| YOLO-pose | v8/v11/v26 (n/s/m/l/x each) | 640x640 |

Pretrained RF-DETR Pose covers the COCO human body skeleton. For custom skeletons, see [model IDs](./model-ids.md#keypoint--pose). Honor explicit choices.

### Multimodal / VLM

| Architecture | Sizes | Default Resolution |
|---|---|---|
| **Qwen3.5** | 0.8B, 2B | 448x448 |
| Qwen3 VL | 2B | 448x448 |
| SmolVLM | 256M, 2B | 384x384 |
| Florence 2 | Base, Large | 768x768 |
| PaliGemma 2 | 3B | 448x448 |
| Qwen2.5 VL | 7B | 448x448 |

## Model Selection Decision Tree

Follow this flowchart to pick the right model. Start at Step 1.

1. **Task type?** OD / Instance Seg / Keypoint → Step 2. Classification / Semantic Seg / VLM → use specialized block directly.
2. **Keypoints?** COCO human body → pretrained RF-DETR Pose. Custom skeleton → Step 9. Otherwise, COCO 80 classes? Yes → Step 3; no → Step 6.
3. **Real-time?** No (images/recorded video) → Step 4. Yes (live video) → Step 5.
4. **Non-real-time, COCO** — OD / Inst Seg → prefer **RF-DETR NAS**; if unavailable, RF-DETR (detection) or RF-DETR Seg (instance segmentation) at Medium, Small for constrained HW, XL for accuracy-first. **Done.**
5. **Real-time, COCO** — Same, and NAS is the strongest option here because it reports measured latency per target hardware. Without it, same families at Nano–Small. **Done.**
6. **Non-COCO, which sub-task?** OD → Step 7. Inst Seg → Step 8.
7. **OD, non-COCO** — Check Rapid exclusions (see below). If excluded → Step 13. Otherwise → recommend **Roboflow Rapid** (default) or SAM3 zero-shot as secondary option → Step 10.
8. **Inst Seg, non-COCO** — SAM3 zero-shot (`sam3/sam3_final`, set `class_names`). Rapid does not support segmentation → Step 10.
9. **Custom keypoint skeleton** — RF-DETR Pose training if unlocked; see [model IDs](./model-ids.md#keypoint--pose). **Done.**
10. **Real-time?** No → try model (Step 11). Yes → warn about latency, try model (Step 12).
11. **Non-real-time trial** — User confirms works → **Done.** Poor results → Step 13.
12. **Real-time trial** — User confirms works → **Done.** Poor results → Step 13.
13. **Universe Model Search** — search community models on Roboflow Universe. Good match → **Done.** No match → Step 14.
14. **Custom Training** — OD / Inst Seg → prefer **RF-DETR NAS**. If NAS is unavailable, fine-tune RF-DETR (detection) or RF-DETR Seg (instance segmentation), sized by HW constraints. **Done.**

## Model ID Reference

Read [`model-ids.md`](./model-ids.md) before calling a training tool. It contains the exact supported `model_id` values and the COCO class reference. Do not guess model IDs.

To customize training, call `trainings_describe_recipe(project_id, version_number, model_type)` first. Edit its `template`, then pass it to `trainings_create(..., model_type=..., train_recipe=...)`. See [`model-ids.md`](./model-ids.md) for tuning limits and resolution rules.

## Model Selection Quick Guide

**When you are training a model on the user's data for detection or instance segmentation, start
with NAS.** Neural Architecture Search searches the RF-DETR space against that data and reports a
speed/accuracy frontier, so it is the option most likely to land on the best model for it. Reach
for a single named architecture when NAS is unavailable (see prerequisites below), when the user
asks for a specific one, or when a quick throwaway baseline is all that's wanted.

This summarises the training branches of the decision tree above; it does not override it. The
tree may route a non-COCO request to Roboflow Rapid or SAM3 zero-shot first, neither of which
trains a model — NAS only applies once custom training is the chosen path.

| Goal | Recommended |
|---|---|
| **Object detection — no strong prior** | **RF-DETR NAS** (`rfdetr-nas-parent`) |
| **Instance segmentation — no strong prior** | **RF-DETR NAS Seg** (`rfdetr-nas-seg-parent`) |
| **Keypoint detection — no strong prior** | **RF-DETR Pose** (`rfdetr-keypoint-two-stage`) when available and unlocked |
| Best accuracy, object detection, NAS unavailable | RF-DETR (Large or XL) |
| Fast inference, object detection, NAS unavailable | RF-DETR Nano or YOLOv11n |
| Best accuracy, instance segmentation, NAS unavailable | RF-DETR Seg |
| Quick proof-of-concept (<1000 images) | Roboflow Instant |
| Classification | ViT or DINOv3 |
| Multimodal / text prompts | Qwen3.5 or SmolVLM |

NAS parents exist only for object detection and instance segmentation. Keypoint,
classification, semantic segmentation, and VLM tasks have no NAS option — use the named
models above.

### Comparing architectures (sweeps)

If you are comparing architectures rather than picking one, **include a NAS parent as one of the
candidates** whenever the prerequisites are met — e.g. `rfdetr-medium` vs `yolo26m` vs
`rfdetr-nas-parent`. Reuse the ready modern version, agree on parallel or sequential paid runs, launch one `trainings_create` per candidate, and keep each `trainingId`.

Before comparing results, read [NAS results](./nas-results.md). It explains why a `recommended` child is not necessarily the highest-accuracy child and how to choose a fair comparison.

The NAS arm also takes longer than a single fine-tune, so report the named-model arms as they
finish rather than blocking on NAS.

## RF-DETR NAS (Neural Architecture Search)

Read [RF-DETR NAS](nas-training.md) for architecture search, limits, metrics, and approved training calls.

## Roboflow Instant / Rapid

### Roboflow Instant
- **What:** Few-shot model, trains in minutes, free
- **Task:** Object Detection only
- **When to use:** PoC, <1000 images, quick iteration
- **Auto-trains** when you approve a batch and no Instant model exists yet
- **No preprocessing/augmentation** -- uses images as-is
- **Deploy:** Available in Workflows like any trained model
- Manual trigger: Project > Models > Train Model > Roboflow Instant Model

### Roboflow Rapid
- **What:** Interactive annotation-and-training workflow — SAM3 pre-annotates a small image set, user reviews/corrects, a fast custom OD model trains automatically. Model keeps improving as it captures more production data.
- **Task:** Object Detection only, non-COCO classes
- **When to use:** Default path for non-COCO object detection when exclusions don't apply

**Do NOT use Rapid when:**

| Exclusion | Why |
|---|---|
| OCR / text detection (characters, serial numbers, labels, receipts, license plates) | SAM3 cannot reliably segment individual characters |
| Blueprints, floor plans, schematics, technical drawings | Abstract symbols and line-based elements not handled by SAM3 text prompting |
| More than 5 target classes | SAM3 text prompting accuracy degrades significantly with many classes |
| Fine-grained visual distinctions (correct vs incorrect orientation, pass/fail, subtle defects) | SAM3 cannot differentiate nearly identical objects; fine-tuned model needed |
| High-precision measurement / metrology (distances, dimensions, tolerances) | SAM3 auto-labeling annotation precision insufficient for calibrated measurement |

When Rapid is excluded → resume the decision tree at Step 13: Universe model search first, then custom training, which starts with **RF-DETR NAS** and falls back to named RF-DETR when its prerequisites are not met.

## Checkpoint Training

`trainings_create(project_id, version_number, checkpoint=..., stages=...)`: Top-level and stage checkpoints must be public or in the credential's workspace. OAuth members need `train_model` to train and `get_weights` for private weights. HTTP 403 `checkpoint_access_denied` (`details.checkpoint`) means no training started. Do not retry unchanged or substitute weights; tell the user which checkpoint failed and let them choose the next step.

| Option | When to use |
|---|---|
| **Public Checkpoint** (COCO) | First model version, default recommended |
| **Universe Checkpoint** | Star a Universe project first, then it appears as checkpoint option. Good for domain-specific transfer learning |
| **Previous Version** | Already have a good model, want to improve with more data (all types except classification and SAM3) |
| **Random Initialization** | Advanced users only, usually worse results |

## Training Controls

- **Cancel Training:** Stops job, no weights saved. Refund if early in training.
- **Early Stopping:** Stops job, saves weights. Use when graphs show convergence with many epochs remaining. Charges for used credits.
- **NAS Training:** Shows paired charts (mining progress + Pareto curve, then per-model training curves). May auto-stop on convergence. See **RF-DETR NAS** section below.

## Post-Training Metrics

Metrics vary by project type:

| Project Type | Metrics Shown |
|---|---|
| Object Detection | mAP@50, Precision, Recall, F1 |
| Classification | Accuracy |
| Instance Segmentation / Keypoint | mAP@50, Precision, Recall |
| Semantic Segmentation | mIoU |
| Multimodal | Perplexity |

### Recorded training curves

For validation trends, use `trainings_get(..., include_epochs=true)` with the `trainingId` from `trainings_list`. Read [Training curves](./training-curves.md) for units, missing metrics, NAS, and multi-stage runs.

## Model Evaluation (Paid Plans)

Evaluation runs after training on paid plans; open results from Models.

Before paid `model_evals_create`, check compatibility with the target `version_number`; report blocks, leakage and `targetOnly`/`modelOnly` classes. Omission targets the training or upload version, or can create a hidden version for Instant or versionless weights. Disclose possible changes to default metrics, inference confidence, and project preprocessing, then obtain approval. The start needs `train_model` and target-folder write access, or API-key `training-job:create`. Reuse active or done Evals; after a lost response, inspect the bounded `model_evals_list` before any retry. A model/version match cannot prove reuse when overlap or IoU settings differ. See [model diagnosis](./model-diagnosis.md#comparing-candidates).

| Feature | What it shows |
|---|---|
| **Production Metrics Explorer** | Precision/Recall/F1 at all confidence thresholds; recommends optimal confidence |
| **Model Improvement Recommendations** | Findings on missed or confused classes, data coverage, and input resolution when measured latency supports it |
| **Performance by Class** | Correct predictions, misclassifications, false negatives, false positives per class; filterable |
| **Confusion Matrix** | Ground truth vs predictions grid; click cells to see specific images; adjustable confidence threshold |
| **Vector Explorer** | Interactive embedding clusters showing where model succeeds/fails |

Prefer a verified `model_evals_compare.app_url` with `app_url_kind=models_page`; otherwise use `https://app.roboflow.com/{workspace}/{project}/models?version={versionId}`. Open **Compare**, then **Add Model**; the URL selects a version, not an Eval. Verify a chosen `modelId` and `evaluationId` with `model_evals_get`; only a supported `selected_evaluation` drilldown with `openModelEval` and `modelEvalId` pins it. See [model diagnosis](./model-diagnosis.md#comparing-candidates) for fallback and NAS navigation.

**For diagnosis, start with `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md`.** It maps panels to root causes and data needs. The improvement playbook covers training changes.

Evaluation panel reads require the `model-eval:read` scope and return `409 model_eval_not_done` while a run is still in progress.

| Panel | Tool |
|---|---|
| Find an evaluation | `model_evals_list` (default limit 50, max 200; `project_id` or `model_id` can combine with `version_number` locally, but combined filters inspect only the newest 200 upstream evaluations) |
| Check a cross-version target before starting | `model_evals_check_compatibility` |
| Start or rerun an evaluation | `model_evals_create` |
| Evaluation summary | `model_evals_get`; fields may be null and do not establish an F1-optimal threshold. Only a verified `app_url_kind=selected_evaluation` Models drilldown pins one Eval; `models_page` selects the version. `/evaluation/` is obsolete |
| Compare evaluated models on one target version | `model_evals_compare(project_id, version_number, frontier_metric?)`; use `availableMetrics`, exclusions, leakage and frontier. Action Recognition latency is ms per video second; other supported types use ms. Oriented detection defaults to heading-aware `mAP5095` when fronts exist; use browser Compare if MCP lacks an advertised agnostic metric. See [model diagnosis](./model-diagnosis.md#comparing-candidates) for the full choice and no-winner recovery |
| Model Improvement Recommendations | `model_evals_get_recommendations` (`{"generated": false}` when never produced) |
| Performance by Class | `model_evals_get_performance_by_class` (`split` = train/valid/test) |
| Available per-split metrics by task type, including mAP and object-size scores for detection-like tasks | `model_evals_get_map_results` |
| Confusion Matrix | `model_evals_get_confusion_matrix` (`split`, `confidence` 0-100). Read the returned `confidenceThreshold`; omission usually reads the stored default (20%), not the F1-optimal threshold. Request an available optimal threshold from `model_evals_get_confidence_sweep` when needed |
| Production Metrics Explorer | `model_evals_get_confidence_sweep` |
| Vector Explorer | `model_evals_get_vector_analysis`, then `model_evals_get_image_predictions` for per-image TP/FP/FN and cluster ids |
| Dataset Health Check | `projects_health` (`regenerate=True` to recompute; first run can take minutes) |

## Viewing & Comparing Models

Project > Models lists trained and Instant models; Universe holds starred models. Preview on test images, uploads, or webcam for detection, segmentation, classification, and keypoints (not multimodal). A labeled project's ten-image app comparison shortlists models; each run uses Workflow credits. See [model diagnosis](./model-diagnosis.md#comparing-candidates) before selecting one.

## MCP Tools Reference

| Action | Tool |
|---|---|
| Generate version | `versions_generate` |
| Describe a model-specific training recipe | `trainings_describe_recipe(project_id, version_number, model_type)` |
| Start training | `trainings_create` |
| Find a training run | `trainings_list(project_id, version_number)` returns each run's `trainingId` and status |
| Check a known training run or its curves | `trainings_get(project_id, version_number, training_id, include_epochs=true)` for recorded curves; omit `include_epochs` for status and summary. Use the paginated NAS path above for child model details |
| Get model info | `models_get` |
| List models | `models_list` |
| Find evaluations | `model_evals_list` |
| Evaluation summary | `model_evals_get` |
| Evaluation recommendations | `model_evals_get_recommendations` |
| Per-class metrics | `model_evals_get_performance_by_class` |
| mAP by split / object size / class | `model_evals_get_map_results` |
| Confusion matrix | `model_evals_get_confusion_matrix` |
| Confidence sweep | `model_evals_get_confidence_sweep` |
| Vector analysis / per-image predictions | `model_evals_get_vector_analysis`, `model_evals_get_image_predictions` |
| Dataset health check | `projects_health` |

## Related Pages

- [`model-ids.md`](./model-ids.md) — exact training model IDs and COCO class coverage
- `skill://roboflow/roboflow-training-and-evaluation/training-recipes.md` — ready-version reuse, model-specific recipes, and scheduling several paid runs
- `skill://roboflow/roboflow-training-and-evaluation/training-curves.md` — recorded validation metrics and losses by epoch
- `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md` — start here for "why is my model bad / how do I improve it": run Model Evaluation, read each panel, map symptoms to root causes, decide which data to add
- `skill://roboflow/roboflow-training-and-evaluation/improvement-playbook.md` — diagnostic decision tree, confusion matrix and per-class metric guide, recommendation types, architecture switching, augmentation, overfitting, iterative checklist
- `skill://roboflow/roboflow-training-and-evaluation/active-learning.md` — production feedback loop: Project Model Workflow block, Active Learning, review, and retraining

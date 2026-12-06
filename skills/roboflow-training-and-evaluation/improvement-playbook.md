---
name: roboflow-model-improvement
description: Diagnostic playbook for improving trained model accuracy — decision tree, confusion matrix analysis, per-class metrics, label-quality and taxonomy checks, common failure modes, architecture switching, and iterative improvement checklist.
---

# Model Improvement Playbook

This page is the compact version: a decision tree, the tables for reading an evaluation, and the training-side fixes. Its companion `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md` is the long form, organised as Steps 0–5; each section below names the step to open when the short answer is not enough.

| Need | Page |
|---|---|
| A fast answer for a known symptom | This page: decision tree, then the matching section |
| The MCP recipe to pull an evaluation | Model diagnosis, **Step 1 — Run the Evaluation** |
| Why a symptom happens (taxonomy, labels, coverage, volume, bad data) | Model diagnosis, **Step 3 — Root-Cause Deep Dives** |
| Which images to collect next | Model diagnosis, **Step 4 — Which Data to Add** |
| Training-side fixes (augmentation, overfitting, architecture, size) | This page: **Common Issues** and **Architecture Switching Guide** |

## Diagnostic Decision Tree

```
Model misses the user's quality, latency, or cost target?
├─ Establish a baseline: Dataset Health, version data and settings, evaluation, training history
├─ Can the comparison data be trusted?
│  ├─ Related video/session frames cross train and test → Investigate leakage
│  ├─ Held-out examples miss deployment conditions → Inspect a representative production sample
│  └─ Target class or condition is barely represented → Report uncertainty; improve coverage
├─ Which failure is observed in the inspected examples?
│  ├─ Confused classes → Check class boundaries and labeling standards before changing taxonomy
│  ├─ Genuine false positives → Check missing labels, then collect negatives or adjust threshold
│  ├─ Missed conditions → Collect those conditions or test resolution if detail was lost
│  ├─ Loose boxes → Inspect label extents, source detail, resize, and crop settings
│  └─ Evaluation good, production bad → Check threshold and distribution shift
└─ No clear data cause, or a training-side hypothesis remains?
   ├─ Augmentation or resolution implicated → Compare a supported recipe setting on unchanged data
   ├─ Epoch curve still improving → Consider a bounded longer run
   ├─ Quality/latency tradeoff → Compare a supported model size or architecture
   └─ Initialization hypothesis → Compare compatible checkpoints deliberately
```

For the full walkthrough behind each branch — the MCP evaluation recipe, the recommendation types and their triggers, root-cause deep dives (taxonomy, mislabeled data, inconsistent label standards, coverage gaps, too little data, bad data), and which data to add for each finding — see `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md`.

For a model choice, call `model_evals_compare(project_id, version_number)` on one evaluated target Version. Read its `availableMetrics`, then pass `frontier_metric` only for an advertised key accepted by the connected tool; keep that metric for every candidate. With oriented boxes and any frozen class front, main AP, precision, recall, and F1 reject wrong-facing boxes, while `mAPHeadingAgnostic`, `mAP5095HeadingAgnostic`, and `mAP75HeadingAgnostic` ignore fronts when advertised. Without fronts, use one AP interpretation. If the connected MCP schema rejects an advertised OBB key, use the Models **Compare** metric selector and disclose the limit; a null `latency_unit` needs a verified project type before comparing speed. A heading-agnostic score cannot silently replace a heading-aware goal. Recommend only a completed, same-target-version, `onFrontier` row without `exclusionReason` or detected/unknown leakage; `classMismatch.targetOnly` means zero recall for those target classes. If none remains, say **no reliable winner** and explain the missing score, latency, trust, or evaluation evidence. See [the full comparison decision](./model-diagnosis.md#comparing-candidates).

For OBB diagnosis, read `model_evals_get_map_results(eval_id)` on the test split: compare main heading-aware AP with `headingAgnostic` AP to investigate localization versus front-direction errors, then inspect the images. A wrong-facing match can create both a false positive and a false negative in the heading-aware confusion matrix and vector/per-class panels. `heading.accuracy=null` with `heading.eligible=0` is unavailable, not zero accuracy.

## Reading the Confusion Matrix

| Cell position | Meaning | Action |
|---|---|---|
| Diagonal (dark) | Correct predictions | Goal: maximize these |
| Off-diagonal row | Model predicted class X but ground truth is class Y | Classes look similar — add distinguishing examples or merge |
| Off-diagonal, populated in both directions (X→Y and Y→X) | Neither the model nor the labelers separate the two classes | Taxonomy or label-standard problem, not a data-volume problem; test a merge with version-level Modify Classes, or write a boundary rule and relabel |
| "False Positive" column | Model detected object where none exists | Click the cell first: if the objects are real, the ground truth is missing labels. Otherwise add negative/background images and hard negatives |
| "False Negative" row | Model missed a real object | Add more examples, lower confidence, check label quality. If the misses share a condition, collect that condition |

For OBB with a frozen class front, an overlapping box facing the wrong way counts as both a false positive and a false negative. Inspect direction before applying the ordinary missing-label, negative-image, or threshold advice in this table. The vector explorer and per-class diagnostics use the same heading-aware matching.

**Tip:** Click any cell to see the actual images. Toggle between Ground Truth and Model Predictions to understand the failure mode. For each image decide: model wrong (data or model problem), label wrong (relabel), or label missing (the model is right). Select a cell and use **Add Tags** to tag its images, then search `tag:<name>` on the Images page to fix them in bulk.

Check the matrix's selected confidence threshold before interpreting its cells. For MCP, read `confidenceThreshold` from `model_evals_get_confusion_matrix`; omitting `confidence` usually reads the stored 20% report, not the F1-optimal threshold. Use the test `optimalThreshold` from `model_evals_get_confidence_sweep` and request that stored confidence when an optimal-threshold view is needed. Change the browser slider or request another available MCP confidence to see whether a problem disappears. If false positives fall with little loss on the diagonal, the operating threshold may be the cause.

Long form: **Step 2 — Confusion Matrix** and **Confidence Sweep** in `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md`; the click-through decision (model wrong / label wrong / label missing) is spelled out there.

## Reading Per-Class Metrics

| Metric | Low value means | Fix |
|---|---|---|
| Precision (class) | Too many false positives for this class | Add negative examples, improve label boundaries |
| Recall (class) | Too many missed detections | Add more positive examples, check label completeness |
| Both low | Class is fundamentally hard for model | Audit this class's labels first; then re-evaluate the class definition; then more data or a bigger model |
| mAP@50 fine, mAP@50-95 low | Objects found but boxes are loose | Inconsistent box extents between labelers, low resolution, or crop augmentation; see the localization branch above |
| mAP `null` | No instances of the class in the test split | The test set does not cover the class; fix the split before judging the class |
| Optimal threshold far from the global one | The class needs its own operating point | Deploy with per-class thresholds from the confidence sweep |

On OBB with fronts, inspect heading-aware versus heading-agnostic AP and eligible heading matches before treating low precision or recall as a coverage problem; null heading accuracy means unavailable, not 0%.

Evaluation also reports mAP by object size (small / medium / large). A low small-object bucket with healthy medium and large points at resolution, tiling, or capture distance rather than labels.

Long form: **Step 2 — Performance by Class** and **Improve Localization / IoU** in `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md`, which lists the causes of loose boxes (label extents, resolution, resize mode, crop) with a fix for each.

## Reading the Model Improvement Recommendations

The evaluation's recommendations panel draws on confusion, dataset, input-size, and measured latency evidence. Current types and what they usually mean underneath:

| Type | Usually means | First check |
|---|---|---|
| `missed_detection` | The class with the most false negatives lacks examples, or its misses share a condition | Click the class's false-negative cell |
| `wrong_class` | The most common misclassified pair; usually taxonomy overlap or labeler disagreement | Is the confusion symmetric? |
| `class_imbalance` | A class far below the median count | Add that class specifically; augmentation does not fix imbalance |
| `overconfident_fp` | A class with many confident false positives; very often unlabeled real objects | Toggle Ground Truth vs Predictions on the background FP cell |
| `dataset_health` | Test or valid split too small to trust the metrics | Regenerate with a larger held-out split |
| `input_resolution` | Source images have at least twice the model input pixels and measured latency may include substantial decode and resize work | Check `source_image_steps`, the crop-adjusted `capture_long_side`, and the serving device; test a smaller capture without losing needed detail |

MCP: `model_evals_list` → `model_evals_get_recommendations`, `model_evals_get_performance_by_class`, `model_evals_get_confusion_matrix`, `model_evals_get_map_results`, `model_evals_get_confidence_sweep`; dataset stats via `projects_health`. The ordered recipe, the exact trigger thresholds for each type, and how to narrate the result are in **Step 1 — Run the Evaluation** and **Step 2 — Recommendations** in `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md`.

## Common Issues & Roboflow-Specific Fixes

### Insufficient Data

| Action | How in Roboflow |
|---|---|
| **Production pipeline (active learning)** | Use a Project Model block with Active Learning so production inference images become reviewable data for annotation, retraining, and model improvement. Best for capturing real-world distribution. See `skill://roboflow/roboflow-training-and-evaluation/active-learning.md` |
| Fork from Universe | Universe > find similar dataset > fork to your project. Adds labeled images directly |
| AI Labeling | Upload unlabeled images > use AI-assisted labeling to annotate faster |
| Augmentation | Version settings > enable flip, rotation, crop, mosaic, etc. to synthetically expand training set |

Augmentation multiplies existing images; it does not add independent capture conditions or fix labels. Before collecting, decide *which* images with **Step 4 — Which Data to Add** in `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md`. Choose an amount from the observed gap and review budget, then measure the effect.

### Class Imbalance

| Symptom | Fix |
|---|---|
| Majority class dominates predictions | Add more images of minority classes |
| Rare class has near-zero recall | Inspect misses and labels; collect examples of underrepresented conditions |
| Check distribution | Look at per-class counts in dataset overview |

If the minority class is also confused with another class, check **Step 3 — Taxonomy problems** in `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md` before adding data: two overlapping classes stay confused however many examples you add.

### Wrong Augmentation

| Problem | Solution |
|---|---|
| Objects are orientation-sensitive but flip is on | Disable horizontal/vertical flip |
| Small objects disappear after crop | Reduce crop aggressiveness or disable |
| Color-dependent task with heavy color jitter | Reduce or disable hue/saturation/brightness augmentation |
| Over-augmented (mAP worse than no augmentation) | Generate new version with fewer augmentations and compare |

Crop and stretch also show up as loose boxes (mAP@50 fine, mAP@50-95 poor); see **Improve Localization / IoU** in `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md`.

### Overfitting

Do not infer overfitting from a plateau alone. Read recorded curves with `trainings_get(project_id, version_number, training_id, include_epochs=True)`; missing training losses cannot establish a train/validation gap. Sustained worsening validation quality and rising validation loss can support an overfitting hypothesis after checking split leakage and source differences.

| Fix | How |
|---|---|
| Add more data | Upload + annotate, or fork from Universe |
| Test augmentation or regularization | Compare a supported online recipe setting on the same ready version when baked data is unchanged |
| Use smaller model | e.g., switch from Large to Medium |
| Early stopping | Use "Stop Training Early" when graphs show divergence |

Near-duplicate frames across train and test can make the test score look too good, while a test set from a different source can mimic overfitting. Check both in **Step 0** and **Step 3 — Bad data** of `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md` before interpreting the curves.

## Architecture Switching Guide

Use the relevant label, taxonomy, and coverage checks in **Step 3** of `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md` to interpret failures. A supported architecture or size comparison can still be informative when no data cause is established. Explain the hypothesis and keep version data and evaluation policy compatible.

| Current → Try | When |
|---|---|
| YOLO → RF-DETR | Want better accuracy, can accept slightly slower inference |
| RF-DETR → YOLO | Need faster inference, edge deployment |
| Small → Large (same family) | Test whether capacity improves the target metric enough to justify latency and cost |
| Large → Small (same family) | Overfitting, or need faster inference |
| Any → Roboflow Instant | Quick PoC, want results in minutes (OD only) |

## Roboflow Instant vs Full Training

| | Roboflow Instant | Full Training |
|---|---|---|
| Speed | Minutes | Hours |
| Cost | Free | Credits-based |
| Task types | Object Detection only | All types |
| Data size | Check current model and dataset eligibility | Check the chosen model's recipe and dataset requirements |
| Preprocessing | None | Full control |
| Augmentation | None | Full control |
| Accuracy | Measure on representative data | Measure on representative data |
| **Use when** | Prototyping or validating a concept | The task needs a supported trained model and controlled evaluation |

## mAP Field Reference

The mAP@50 metric appears under different field names depending on the endpoint:

| Source | Field | Type |
|---|---|---|
| `versions_get` | `map` | string |
| `models_list` | `map50` | number |

Both name mAP@50, but their source, split, and oriented heading policy can differ. Cast to number for display; for model selection use eligible Eval rows on one target Version and metric instead of comparing these headlines.

## Iterative Improvement Checklist

1. **Define the target and baseline** -- Read `projects_health(project_id)`, `versions_get(project_id, version_number)`, relevant evaluation panels, and training history. Choose the metric, threshold policy, latency, and cost limits that match the task.
2. **Inspect actual failures** -- Review weak classes, confusion cells, and representative images. State the hypothesis, evidence, changed variable, fixed conditions, and success criterion. Treat recommendations as leads.
3. **Prepare a controlled experiment** -- Fix confirmed annotation issues through review, collect the missing condition, or test a training setting. Reuse a ready version when data and baked preprocessing stay fixed. For a recipe change, call `trainings_describe_recipe(project_id, version_number, model_type)` and edit its supported template; pass it as `train_recipe` to `trainings_create(project_id, version_number, model_type, train_recipe=...)` after required cost approval. Choose a compatible checkpoint deliberately; do not automatically reuse the prior model.
4. **Measure the result** -- Track the returned run with `trainings_get(project_id, version_number, training_id, include_epochs=True)` when curves are useful; missing metrics are unavailable, not zero. Compare the target metric and regressions on compatible held-out data with the same threshold policy. Before cross-version scoring, call `model_evals_check_compatibility(model_id, project_id, version_number)` and inspect blocks, leakage, and class differences before a confirmed paid `model_evals_create`. To choose among completed results on one target version, call `model_evals_compare(project_id, version_number)` first and pass `frontier_metric` only if its key appears in `availableMetrics` and the connected tool accepts it. Follow [the full comparison decision](./model-diagnosis.md#comparing-candidates), including exclusions, leakage, missing rows, and no-winner outcomes.
5. **Continue within scope** -- Report the measured effect and uncertainty, keep the control when a candidate regresses, then prepare the next useful test. Stop when the user's target is met or no useful experiment remains within authorized scope, available data, and resources; explain the limit. Request specific missing input or approval at its action boundary.

## Related Pages

- `skill://roboflow/roboflow-training-and-evaluation/model-diagnosis.md` — full diagnosis walkthrough: evaluation panels, MCP recipe, root-cause deep dives, which data to add
- `skill://roboflow/roboflow-training-and-evaluation/active-learning.md` — set up a production feedback loop with a Project Model block and Active Learning

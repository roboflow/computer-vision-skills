---
name: roboflow-model-diagnosis
description: Diagnose why a model underperforms before changing anything — run Model Evaluation, read the confusion matrix, per-class metrics, object-size mAP, confidence sweep and vector explorer, map each symptom to a root cause (taxonomy, mislabeled data, inconsistent label standards, coverage gaps, too little data, bad data), and decide exactly which data to add next.
---

# Diagnosing an Underperforming Model

"Improve my model" has no default fix. The same low mAP can come from a taxonomy that no model can learn, from mislabeled images, from labelers applying different standards, from conditions the dataset never shows, from too few examples, from leaked or duplicated data, or simply from the wrong confidence threshold. Each has a different cure, and several cures are cheaper than training again.

Two rules:

1. **Inspect before choosing an experiment.** Use Model Evaluation, Dataset Health, version settings, and training history as available. Look at the images behind the largest relevant failure before assigning a cause.
2. **Choose one informative change.** Data collection, annotation review, threshold adjustment, and training settings are candidates. State the evidence and success criterion, then compare the result on compatible held-out data.

This page is the entry point when a user asks "why is my model bad" or "how do I improve it". The companion `skill://roboflow/roboflow-training-and-evaluation/improvement-playbook.md` is the compact version: a decision tree for a fast answer, the short tables for reading an evaluation, and the training-side fixes (Insufficient Data, Class Imbalance, Wrong Augmentation, Overfitting, Architecture Switching, Instant vs Full Training). This page is the long form behind each branch of that tree; sections below name the playbook section that holds the fix.

## Comparing candidates

The app's instant comparison scores model candidates on the same ten labeled project images and lets you inspect their predictions side by side. Each candidate consumes Workflow credits. Use the result to spot differences, then check whether they hold on more representative labeled images before selecting a model. The comparison runs in a browser session; it is not an MCP tool or a replacement for a full Model Evaluation.

## Quick Reference: Symptom → Cause → First Action

| Symptom | Check first | Most likely cause | First action |
|---|---|---|---|
| Overall quality misses the user's target | Dataset Health, version settings, failure examples, project type | Label, coverage, preprocessing, or model limitations | Inspect failures and choose the most informative supported test |
| Train split metrics high, test low | `map-results` per split; how splits were made | Overfitting, or test set from a different distribution, or the reverse: train leaked into test | Check for duplicate/near-duplicate frames across splits (**Step 3 — Bad data**); if clean, see **Overfitting** in the playbook |
| mAP@50 fine, mAP@50-95 / mAP@75 poor | `map-results` `map50` vs `map50_95`; box tightness on clicked cells | Inconsistent box extents between labelers, low training resolution, crop augmentation | Write a box-extent rule, relabel the weakest class, raise resolution (see **Improve localization / IoU**) |
| One class has low recall | Performance by Class; `missed_detection` recommendation | Too few examples, small objects, high visual variety, occlusion | Add that class specifically under the conditions where it is missed |
| Two classes confused both ways | Confusion matrix off-diagonal pair; inspect examples from both sides | Taxonomy overlap, labeler disagreement, or inadequate distinguishing data | Check the class boundary; agree on any class change before testing a merge |
| Background false-positive column full | Click the cell, toggle Ground Truth vs Predictions; `overconfident_fp` | **Unlabeled real objects in ground truth** (most common), no negative images, threshold too low | If the "false positives" are real objects: label them. Otherwise add null and hard-negative images |
| Small-object bucket low | `map-results` `byObjectSize.small` | Objects too small at training resolution, resize mode, crop | Tile preprocessing, higher resolution, dynamic crop, capture closer; check **Wrong Augmentation** in the playbook if crop is on |
| One vector cluster has low F1 | Vector Explorer; sample the cluster | A condition (lighting, camera, angle, background) the dataset under-covers | Name the condition, tag those images, collect more of exactly that |
| Precision/recall swing hard with threshold | Confidence sweep | Threshold left at a default rather than the F1-optimal value | Deploy at the optimal threshold (global or per class); this is a deployment fix, not a data fix |
| `dataset_health` recommendation | Split sizes and target-class coverage | The metric may be noisy or miss important conditions | Explain uncertainty; improve held-out coverage while preserving a comparable control |
| Great in evaluation, bad in production | Compare a representative production sample to held-out examples | Test set may not represent deployment (camera, lighting, distance, resolution) | Review the sample; add independent examples to training and held-out data, establishing a new control if test membership changes |
| Metrics barely move version to version | Changes, run variation, failure examples, and training curves | The tested change may not address the bottleneck | Revise the hypothesis; test a relevant data, recipe, size, or architecture change |

## Step 0 — Decide What "Better" Means and Trust the Test Set

**Pick the metric that matches the job.** A single mAP number hides what the user cares about.

| Use case | Metric to track | Why |
|---|---|---|
| "Does it find the objects?" (counting, presence, alerts) | mAP@50, per-class recall | Loose overlap is fine; a box that touches the object counts |
| Box tightness matters (measurement, cropping, downstream OCR, tracking) | mAP@50-95, mAP@75 | These reward precise localization; mAP@50 does not |
| Missing an object is expensive (safety, defects) | Recall at a fixed acceptable precision, read off the confidence sweep | Optimize the threshold for recall, then work on precision |
| False alarms are expensive (automated actions, alerts to humans) | Precision at a fixed acceptable recall | The reverse trade |
| Semantic segmentation | mIoU, per-class IoU | Pixel-level; confusion-matrix counts are pixels, not objects |
| Classification | Accuracy plus the confusion matrix | Accuracy alone hides class imbalance |

**Make sure the test set can be trusted.** Every metric below is only as good as the held-out data.

- **Held out and representative.** The test split should look like deployment: same cameras, distances, lighting, and object mix. If deployment conditions are missing from the test set, a high score means nothing.
- **No leakage.** Near-duplicate images across train and test inflate every metric. Video is the usual culprit: consecutive frames from one clip end up in both splits. Keep all frames from one video, session, or scene in the same split, and lower the frame sampling rate on upload. Roboflow drops exact duplicates on upload, not near-duplicates.
- **Enough evidence for this decision.** The evaluation engine may flag small test or valid splits. Inspect target-class and condition coverage and disclose uncertainty; no universal image count establishes production readiness.
- **Stable across versions.** Keep held-out test membership, metric, and threshold policy fixed for a controlled comparison. Put new examples into train and validation for iteration; establish a new control if corrected labels or test coverage change the ground truth.

## Step 1 — Run the Evaluation

Model Evaluation runs automatically for paid workspaces after every training (and for uploaded weights). It scores the model on the **test and valid** splits. It can take minutes for hundreds of images and hours for thousands.

To score an existing model on a different version of its project, call `model_evals_check_compatibility(model_id, project_id, version_number?)` before `model_evals_create(model_id, project_id, version_number?, rerun?)`. The check reports `allowed` and any `blocks` without starting a run. Different baked preprocessing, or missing preprocessing information for the model's training version, blocks cross-version evaluation; create then returns 409. Inspect the `leakage` tag even when the run is allowed: target test images previously used for training or validation, and target valid images previously used for training, can inflate scores. `leakage.status="unknown"` means the training version is unavailable, so the split overlap cannot be checked. `classMismatch.targetOnly` lists target classes the model cannot predict; `classMismatch.modelOnly` lists model classes absent from the target. Explain these differences before comparing metrics across versions. Null tags can occur on the model's own training version or uploaded weights without a version.

Starting an evaluation is a paid job; confirm with the user first. Create returns `evalId`, `status`, and `reused`. Without `rerun=true`, a matching completed or active evaluation is reused. `rerun=true` starts a fresh run only after a completed one; an active run is still reused. The public API allows at most ten pending or running evaluations per workspace; a new start over that limit returns 429. Poll `model_evals_get(eval_id)` about once a minute until `status="done"`, then read the panels below. If status is `failed`, report the failure rather than polling indefinitely.

**Web UI:** Project > Models > click the model version > **View Evaluation**. Deep link: `https://app.roboflow.com/{workspace}/{project}/evaluation/{versionId}`.

**MCP recipe.** Run these in order; each reads one panel of the evaluation page.

| Order | Tool | What to read |
|---|---|---|
| 1 | `models_list` / `models_get` | Which model and version the user means; note `map50` for context |
| 2 | `model_evals_list(project_id=…, status="done")` | Find the `evalId`: pick the entry whose `versionId` matches the version the user means. Filters are mutually exclusive: pass exactly one of `project_id`, `version_number`, or `model_id`; combinations return 400 |
| 3 | `model_evals_get(eval_id)` | Headline mAP@50, precision, recall at the F1-optimal threshold; `app_url` deep link to hand back to the user |
| 4 | `model_evals_get_recommendations(eval_id)` | The engine's own findings (see the five types below). `{"generated": false}` means the eval is done but recommendations were never produced; move on |
| 5 | `model_evals_get_performance_by_class(eval_id, split="test")` | Per-class `map50`, `map50_95`, precision, recall, F1, `optimalThreshold`. Sort by recall then precision to find the weakest class |
| 6 | `model_evals_get_map_results(eval_id)` | `map50` vs `map50_95` vs `map75` per split, and `byObjectSize` small/medium/large. Compare train vs test for overfitting or leakage |
| 7 | `model_evals_get_confusion_matrix(eval_id, split="test")` | Off-diagonal pairs and the background row/column. Defaults to the optimal threshold; pass `confidence` (0-100) to see how it moves |
| 8 | `model_evals_get_confidence_sweep(eval_id)` | Precision/recall/F1 per threshold, global and per class; the F1-optimal threshold |
| 9 | `model_evals_get_vector_analysis(eval_id)` then `model_evals_get_image_predictions(eval_id, split="test", limit=…)` | Clusters with low `f1Mean`; per-image TP/FP/FN and `cluster.id` to find the images in a weak cluster |
| 10 | `projects_health(project_id)` | Class distribution per split, missing vs null annotations, image dimensions. First call or `regenerate=True` can take a couple of minutes |

Panel tools return `409 model_eval_not_done` while the evaluation is still running; wait and retry rather than concluding the data is missing. Evaluation is a paid-plan feature: if `model_evals_list` returns nothing for a trained model on a free workspace, say so and fall back to the training-page metrics plus Dataset Health.

**How to report it.** Lead with the one biggest problem and the numbers behind it (for example: "`helmet` recall is 0.41; 63 of 107 test instances are missed, and 40 of those are in the low-light cluster"). Name the likely cause, say how you confirmed it (which cell you looked at), and propose one change for the next version. Do not list every panel. When the change is training-side, take it from the matching section of `skill://roboflow/roboflow-training-and-evaluation/improvement-playbook.md`.

## Step 2 — Read Each Panel

### Recommendations

The engine currently emits five recommendation types. The triggers are current platform behavior and may be tuned; the meaning underneath is the useful part.

| Type | Current trigger | What it usually means | Do this |
|---|---|---|---|
| `missed_detection` | The class with the most false negatives | Too few or too varied examples of that class; small or occluded instances; or labels that mark objects the model was never shown enough of | Click the false-negative cell for the class. If the misses share a condition, collect that condition. If they look like the training data, add more of the class |
| `wrong_class` | The most common off-diagonal pair (correct location, wrong class) | Taxonomy overlap or labeler disagreement between the two classes, far more often than model capacity | Check whether the confusion is symmetric. If both directions are populated, the classes are not separable as defined: merge, redefine, or write a boundary rule |
| `class_imbalance` | A class with fewer than `max(30, 0.05 × √total instances)` instances, or under 25% of the median class count | The model has not seen enough of the class to learn it | Add images of that class specifically; augmentation does not fix imbalance (playbook: **Class Imbalance**) |
| `overconfident_fp` | A class with ≥ 30 predictions, ≥ 30 false positives, and precision under 65% | Very often **real objects that were never labeled** (the model is right, the ground truth is wrong); otherwise missing negative examples or a threshold that is too low | Open the background false-positive cell and toggle Ground Truth vs Predictions before doing anything else |
| `dataset_health` | The engine flags small test or valid splits | The estimate may be noisy, especially for rare conditions | Inspect coverage and uncertainty; expand held-out data if needed and establish a new control |

### Performance by Class

| Pattern | Meaning | Next step |
|---|---|---|
| Precision low, recall fine | The model over-predicts this class | Background false positives (missing labels or missing negatives) or confusion with another class; check the confusion matrix row and column |
| Recall low, precision fine | The model is conservative or has not seen enough variety | More examples under the missed conditions; check object size; consider a lower per-class threshold |
| Both low | The class is hard as currently defined, or its labels are inconsistent | Audit labels for this class first; then consider the taxonomy; then data volume |
| mAP is `null` | No instances of the class in this split | The test split does not cover the class; fix the split before judging the class |
| Optimal threshold far from the global one | The class needs its own operating point | Deploy with per-class thresholds |

### Confusion Matrix

Rows are ground truth, columns are predictions, and `background` is the extra row and column.

| Cell | Meaning | Interpretation |
|---|---|---|
| Diagonal | Correct class at an overlapping location | The goal; low diagonal for one class with a high row total means it is being called something else |
| Off-diagonal, class A row → class B column | Model found the object but called it B | If A→B and B→A are both populated: taxonomy or label disagreement. If only one direction: A lacks examples that distinguish it, or A instances were labeled B in some batches |
| Background column (row = class A) | Ground truth has A, model predicted nothing | A false negative: missed object. Data volume, object size, occlusion, or condition gap |
| Background row (column = class A) | Model predicted A where ground truth has nothing | A false positive: check whether the object is really there. If yes, the label is missing. If no, add negatives or raise the threshold |

**Click-through checklist.** For every cell you act on, open it and inspect at least a handful of images with the Ground Truth / Model Predictions toggle. Decide per image:

1. **Model wrong, label right** → a data or model problem; note the condition the failures share.
2. **Label wrong** (wrong class, sloppy box) → a labeling problem; fix the label, and look for the same mistake elsewhere.
3. **Label missing** (object present, not annotated) → a labeling-completeness problem; the model is doing its job.

**Tag the cell, fix in the dataset.** Select a cell and use **Add Tags** to tag every image in it (for example `eval-fp-helmet-v3`). Then search `tag:eval-fp-helmet-v3` on the Images page, fix or relabel, and generate the next version. This is the fastest loop from evaluation to corrected data.

Drag the confidence slider (or pass `confidence` to the MCP tool) to see whether a problem is a threshold problem: if the background row empties out at a slightly higher threshold with little loss on the diagonal, deploy at that threshold.

### Improve Localization / IoU (mAP@50 vs mAP@50-95, object size)

`map50` counts a prediction as correct at 50% overlap. `map50_95` averages over overlap thresholds from 50% to 95% and rewards tight boxes; `map75` is the single strict point. A large gap between `map50` and `map50_95` means the model finds objects but draws them loosely, and the cause is almost always in the data or the input pipeline rather than the architecture.

| Cause | How to confirm | Fix |
|---|---|---|
| Labelers draw boxes differently (tight vs padded, include vs exclude shadows/handles/occluded parts) | Click diagonal cells and compare box edges across images labeled in different jobs (`job:<id>` search) | Write an explicit box-extent rule; relabel the class with the widest variation |
| Training resolution too low for the object size | `byObjectSize.small` far below medium/large | Raise the model's training resolution; use Tile preprocessing for high-resolution sources; Dynamic Crop around a parent class |
| Resize mode distorts aspect ratio | Dimension Insights shows wide aspect ratios; "Stretch to" resize in the version | Use "Fit within" where supported; for oriented detection, generate the next version with "Fit (black edges) in" or another offered format. Existing versions remain usable. |
| Crop or aggressive augmentation cuts objects | mAP@50-95 dropped after adding augmentation | Reduce crop, disable it for small objects, compare against a version without it (playbook: **Wrong Augmentation**) |
| Mixed annotation types (polygons converted to boxes vs hand-drawn boxes) | Some boxes hug the object, others do not | Standardize on one annotation method for the class |
| Objects genuinely tiny in frame | Small-object bucket low even at high resolution | Capture closer or with a longer lens; the model cannot localize what it cannot see |

For instance and semantic segmentation the same logic applies to mask edges: inconsistent polygon detail across labelers shows up as low IoU with fine mAP@50. Smart Polygon with a consistent complexity setting produces more uniform edges than hand-drawn polygons.

### Confidence Sweep

The sweep shows precision, recall, and F1 at every threshold and marks the F1-optimal one, globally and per class. Once evaluation completes, that optimal threshold becomes the model's inference default, with per-class thresholds where available.

- If the user's complaint is "too many false alarms" or "it misses things" **in production**, check which threshold they deploy at before touching data. Many "bad model" reports are a default threshold of 0.5 on a model whose optimal is 0.3.
- Choose the operating point from the use case (Step 0): a safety detector wants the threshold where recall is acceptable; an automation trigger wants the precision point.
- The threshold cannot fix a class with both precision and recall low; that is a data or taxonomy problem.

### Vector Explorer

The evaluation embeds every image, projects to 2D, and clusters them. Each cluster carries mean F1, precision, and recall. A cluster with low F1 is a **condition the dataset under-covers**: a camera, a lighting regime, a background, a viewpoint, a time of day. Cluster `-1` is unclustered noise.

1. Open the weakest cluster (or filter `model_evals_get_image_predictions` by `cluster.id`).
2. Look at a dozen images and name what they share.
3. Tag them, then collect independent examples of that condition. Keep held-out examples separate; establish a new control if test membership changes.

This is the most reliable way to turn "the model is bad sometimes" into a concrete collection list.

### Dataset Health

Project sidebar > Health Check (`/{workspace}/{project}/health`, MCP `projects_health`).

| Panel | What to look for |
|---|---|
| Class balance per split | A class present in train but nearly absent from test (or the reverse); a class under a few dozen instances |
| Missing vs null annotations | **Missing** = uploaded but never labeled: exclude or label before training. **Null** = deliberately empty background images: you want some (see negatives below) |
| Dimension Insights | Mixed resolutions or aspect ratios that a stretch resize will distort |
| Annotation heatmap | Objects concentrated in one region of the frame; the model may learn position instead of appearance. Collect objects elsewhere in the frame or use crop/translate augmentation |
| Object-count histogram | If deployment images have many objects but training images have one, add dense scenes (and the reverse) |

## Step 3 — Root-Cause Deep Dives

### Taxonomy problems

The class list itself is the bug: two classes are not visually separable, one class is really an attribute of another, or definitions overlap so labelers choose differently.

| | |
|---|---|
| **Signs** | Symmetric off-diagonal confusion between two classes; a `wrong_class` recommendation that persists across versions; annotators disagree when shown the same image; classes with names like `defect-minor` / `defect-major` or `person-standing` / `person-walking` |
| **Confirm** | Show five images from the confused cell to two people and ask them to label; if they disagree, the model cannot do better. Check whether the distinction is visible in a single frame at the deployed resolution |
| **Fix** | Test a merge without touching the project: generate a version with the **Modify Classes** preprocessing step mapping both classes to one, train, compare. If the merged model is better, apply the merge at project level. Move attributes (color, state, severity) into a second stage: a classification project on Isolate Objects crops, or a Workflow step after detection. Split a class only when the sub-classes look different and each will have enough examples |

### Mislabeled data

| | |
|---|---|
| **Signs** | The background false-positive cell is full of real objects; false-negative cells show obvious, large, unoccluded objects; training-split mAP is surprisingly low; precision and recall are both low for one class |
| **Confirm** | Click through cells with the Ground Truth toggle. Search the dataset by `class:<name>` and scan for wrong classes. Run Label Assist with the current model on already-labeled images: disagreements between the model and the label are the images to review. Search `max-annotations:0` (excluding nulls) for unlabeled images that slipped into training |
| **Fix** | Tag the bad images from the confusion matrix, relabel them, and route future batches through Review mode. Turn on **Lock Annotation Classes** so typos do not create new classes. Re-run the evaluation after relabeling before adding any new data |

### Inconsistent label standards

Different people, or the same person on different days, apply different rules: whether to box occluded objects, how much padding to leave, whether a stack of items is one object or many, what the minimum size is, whether to label objects at the frame edge.

| | |
|---|---|
| **Signs** | mAP@50 acceptable but mAP@50-95 poor; recall for a class varies by batch; boxes on the diagonal cells vary in tightness; the model "misses" small or partial objects that some labelers boxed and others did not |
| **Confirm** | Search `job:<id>` for two different labeling jobs and compare how the same class was drawn. On premium plans, Annotation Insights shows per-labeler rejection counts and first-pass approval rate; a labeler with a much lower approval rate is applying a different standard |
| **Fix** | Write labeling instructions per batch (Add Instructions on the batch) that answer the specific ambiguities you found: box extent, occlusion rule, minimum size, group vs individual, edge-of-frame rule, when to mark null. Keep one reviewer as the arbiter. Relabel the weakest class first rather than the whole dataset. Prefer one annotation method per class (all boxes, or all Smart Polygon) |

### Missing data (coverage gaps)

The dataset never shows the model what it fails on.

| | |
|---|---|
| **Signs** | A vector cluster with low F1; production failures under conditions absent from the dataset (night, rain, a new camera, a new product variant); the annotation heatmap is concentrated; false negatives share a visible condition |
| **Confirm** | Name the condition from the failing images. Search the dataset for it (free-text semantic search works: `night`, `occluded`, `reflection`). If there are only a handful of matches, it is a coverage gap |
| **Fix** | Build a targeted collection list: conditions, viewpoints, distances, backgrounds, object variants. Include **negatives** (images with no target, marked null) and **hard negatives** (things that look like the target but are not). Set up Active Learning with a class or condition filter so production supplies these automatically; see `skill://roboflow/roboflow-training-and-evaluation/active-learning.md` |

### Not enough data

| | |
|---|---|
| **Signs** | Low mAP across all classes; `class_imbalance` recommendations; large gap between train and test metrics; the model improves every time data is added |
| **Decision** | Inspect the weak class's examples, condition mix, label quality, and held-out coverage. Counts show where to look; they do not establish a universal minimum or a cause by themselves |
| **Fix** | Collect real images of the missing class or condition under a consistent labeling standard. Augmentation cannot create independent capture conditions. Check a domain-similar Universe dataset against the camera and labeling standard before using it. Choose an initialization deliberately when retraining; prior model weights are a separate experiment, not the default. See **Insufficient Data** in the playbook |

### Bad data

| | |
|---|---|
| **Signs** | Metrics that look too good (leakage); a test set that is a copy of train; blurry or tiny images; off-domain Universe images mixed in; frames from one video in every split |
| **Confirm** | Search `like-image:<id>` on a test image and see whether near-duplicates appear in train. Check Dimension Insights for outlier sizes. Compare a random test sample to production frames |
| **Fix** | Keep all frames from one video or session in one split. Lower the frame rate on video upload. Remove off-domain images or keep them in train only. Use Random Sample in version generation to thin dense near-duplicate sets. Drop images below the resolution the model will see in production. If metrics were high only because of leakage, the model may also be overfitting once the splits are fixed (playbook: **Overfitting**) |

### Model-side causes

Training-side experiments may be useful when the inspected failures support them, even if every data check is not settled. When evidence identifies a label or coverage problem, address that through the appropriate review or collection flow. See `skill://roboflow/roboflow-training-and-evaluation/improvement-playbook.md`:

| Lever | Playbook section |
|---|---|
| mAP dropped after augmentation; orientation- or color-sensitive classes; small objects cropped away | **Wrong Augmentation** |
| Train high, test low, no leakage | **Overfitting** |
| Quality or speed target remains unmet; compare model capacity or architecture on compatible data | **Architecture Switching Guide** |
| Proof of concept in minutes vs production training | **Roboflow Instant vs Full Training** |
| Small dataset, otherwise healthy | **Insufficient Data** (Universe fork, AI labeling, augmentation) |

Before a paid training experiment, inspect `versions_get(project_id, version_number)` and call `trainings_describe_recipe(project_id, version_number, model_type)` for its supported settings. Keep the version when only online recipe settings change. Compare the control and candidate with the same held-out data and metric policy; disclose settings that an architecture change requires you to alter.

## Step 4 — Which Data to Add

Use the diagnosis to decide what goes into the next batch. "More of the same" only helps when the dataset is small and otherwise healthy.

| Diagnosis | Add | Do not |
|---|---|---|
| Labels are wrong or inconsistent | Nothing yet. Fix the standard and relabel the weakest class first | Add images labeled to the old standard |
| Class imbalance | Images containing the minority class, ideally several instances each | Rely on augmentation or oversampling |
| Background false positives (after confirming the labels are complete) | Null images of the deployment scene with no target, plus hard negatives: look-alike objects, reflections, printed pictures of the target | Add more positives; that raises confidence on false alarms too |
| Two classes confused | Contrastive examples: both classes side by side, and the borderline cases the boundary rule now settles | Add only the majority class of the pair |
| Small objects missed | Higher-resolution captures, closer viewpoints, images where the object is small but clearly visible | Upscale existing images |
| Coverage gap (a named condition) | That condition under the same labeling standard, reserving independent held-out examples | A random grab bag |
| Good in eval, bad in production | A representative production sample through Active Learning; use reviewed examples for training and independent examples for evaluation | Hand-picked "interesting" production frames only |
| Small dataset, otherwise healthy | More of everything, keeping class balance and condition mix | Duplicate frames from the same clips |

**How much, and how.** Choose a batch from the observed coverage gap and available annotation budget, then measure whether the targeted error moves. Preserve a held-out control and vary one hypothesis at a time. Add null background images only when inspected false positives show that genuine empty deployment scenes are missing; choose their share from the deployment mix and measured error.

## Step 5 — Iterate

1. **Baseline.** Read `projects_health(project_id)`, `versions_get(project_id, version_number)`, the relevant evaluation, and training history. Record the task's target metric, regressions to watch, threshold policy, and known uncertainty.
2. **Choose a test.** State the inspected failure, hypothesis, changed variable, fixed conditions, and success criterion. Correct confirmed labels through review, collect a missing condition, or test a supported recipe, size, architecture, or initialization.
3. **Prepare training.** When data and baked preprocessing stay fixed, reuse the ready version. For a training setting, call `trainings_describe_recipe(project_id, version_number, model_type)`, edit its supported template, and use `trainings_create(project_id, version_number, model_type, train_recipe=...)` only within the user's authorization and cost approval. Reproduce the original initialization when establishing a control after corrected data; use a compatible prior-model checkpoint only for a deliberate comparison.
4. **Measure.** Use `trainings_get(project_id, version_number, training_id, include_epochs=True)` for recorded curves; absent metrics cannot prove convergence or overfitting. Compare the target metric and regressions on the same held-out data and threshold policy. Before cross-version evaluation, use `model_evals_check_compatibility(model_id, project_id, version_number)` and inspect blocks, leakage, and class differences before `model_evals_create`.
5. **Continue or stop.** Report the measured effect and uncertainty. Preserve the control if the candidate regresses; prepare another informative experiment within scope. Stop when the user's target is met or no useful next test remains with available capabilities, data, and resources. If external data, a review decision, or approval is needed, name that specific action.

## Related Pages

- `skill://roboflow/roboflow-training-and-evaluation/improvement-playbook.md` — the compact companion: decision tree, confusion matrix and per-class tables, and the training-side fixes referenced throughout this page (Insufficient Data, Class Imbalance, Wrong Augmentation, Overfitting, Architecture Switching Guide, Instant vs Full Training)
- `skill://roboflow/roboflow-training-and-evaluation/active-learning.md` — collect the missing conditions from production with a Project Model block and Active Learning
- `skill://roboflow/roboflow-data-management/labeling.md` — annotation tools, Label Assist, Smart Polygon, labeling instructions, jobs and review
- `skill://roboflow/roboflow-data-management/SKILL.md` — RoboQL search, tags, Modify Classes, Filter Null, Tile and Resize preprocessing, Dataset Analytics

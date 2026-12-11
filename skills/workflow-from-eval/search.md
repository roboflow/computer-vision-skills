# The search: portfolio, smoke, joint scoring, tune and prune

The job decides the architecture more than any threshold does, so the search starts wide and
narrows. Every round is one Run that scores every live candidate on the whole suite. A Run
takes up to 400 Executions; keep live candidates at or below 60, and fewer when most of them
call the same heavy native model.

## Bulk comparisons of existing candidates

When a ready Eval already has approved Cases and checks, compare a project's finished
models, exact inference model IDs, or saved Workflow IDs with the model comparison
tools. This path prepares inline model Workflow subjects or saved Workflow bindings in
the background;
it does not require hand-writing one Subject and BindingSet per candidate. Use
`candidates={"kind":"project","project":"<slug or id>","includeNas":true}`
for a project (`includeNas` defaults to true; set it deliberately),
`{"kind":"modelIds","modelIds":["<project>/3", ...]}` for exact inference model
IDs, including version IDs and registered `<workspace>/<modelSlug>` IDs,
or `{"kind":"workflows","workflowIds":["<saved Workflow id>", ...]}` for saved
Workflows. Explicit lists contain at most 400 distinct IDs. A saved Workflow
whose outputs cannot be bound to the Eval's checks can be skipped as
`needs_bindings`; inspect all skipped reasons.

1. Call `workflow_evals_model_comparison_estimate(eval_id, candidates,
   case_selection?, execution_reuse?, inference_server?)`. Use all approved
   Cases unless the user approved a narrower scope. Review the resolved candidate
   IDs, named skipped reasons, selected Case and inference counts, server, reuse
   policy, and `cost`. Omitted Case selection means all eligible Cases; omitted
   server uses the Eval's saved server, and omitted reuse prefers retained outputs
   unless a latency Check forces re-execution. A local server cannot run a model
   comparison. An accepted start creates a comparison and can create a Run, Executions, and saved
   results. Model candidates use inline Workflow subjects; saved candidate Workflows
   and the Eval are not changed. Identify these resources and effective settings
   before requesting approval.
   `cost.totalCredits` can be null and `cost.inferenceEstimateComplete` false when
   prices are unknown, especially for saved Workflows. Reused outputs can
   lower inference charges. Explain the estimate and uncertainty, then get
   the user's explicit approval for the paid comparison.
2. Call `workflow_evals_model_comparison_start` once with the same arguments
   and a UUIDv4 `idempotency_key`. Save that key and the returned
   comparison `id` for later calls as `comparison_id`. If the response is lost,
   retry only with the same key;
   a fresh key could start another paid comparison. The response includes
   `idempotencyKey`; if a caller omitted the key, MCP
   generates one and returns it or includes it in the error. Recover that key
   before retrying. If none can be recovered, page `workflow_evals_runs_list`
   and inspect recent `workflow_evals_runs_configuration` for `modelComparisonId`.
   An accepted comparison may have no Run yet; if its state remains unknown,
   report the uncertainty and seek approval before another paid start. The accepted response
   means preparation started, not that the candidates were scored. If estimate or
   start refuses with 422 because none of the selected candidates can run, report
   the refusal and named `error.details.skippedCandidates` reasons supplied (the
   list can be a sample). If none are supplied, say the individual skip reasons
   are not specified.
   Classify other 422 responses from `error.code`, `error.message` and `error.details`:
   `candidateCount` above `maxCandidateCount` needs a smaller approved selection;
   an empty finished NAS frontier needs a different approved project or exact model IDs;
   an invalid Spec or unready Dataset needs its named Eval problem repaired before
   re-estimating. Do not report those as skipped candidate results. Preparation
   can also fail after acceptance with the same no-candidate message: poll
   `workflow_evals_model_comparison_get` to a terminal state, then inspect its
   `state`, `error.code`, `error.message`, top-level `skippedCandidates`, and
   `runIds`. A failed comparison with no Run scored nothing; if it has a Run,
   inspect its Executions before reporting what ran. The failed GET is not a
   second HTTP 422 and does not put reasons under `error.details`. Seek a revised,
   approved candidate set; do not retry the unchanged paid start with a fresh key.
3. Poll `workflow_evals_model_comparison_get(eval_id, comparison_id)` while
   its state is `preparing`, `starting`, or `running`. It ends as
   `completed`, `partially_completed`, `failed`, or `cancelled`. Report
   `skippedCandidateCount` and the named `skippedCandidates` with reasons
   separately from failed Executions. `leaders` holds at most five
   candidates and is provisional while `isFinal` is false or
   `progress.unavailableResultCount` is positive.
4. Page through `workflow_evals_model_comparison_rank(eval_id,
   comparison_id, check_id?, order_by?, offset?, limit?)` for the full
   ranking (up to 50 per page). Its rows cover finished candidates with
   available results; `total` and `unavailableResultCount` describe what
   is missing. Choose the scored `check_id` that matches the Goal Card;
   `order_by="latency"` is available when speed is the criterion. The
   default check is the first scoring check, or latency if none scored.
   Name a winner only when `isFinal` is true, the relevant results are available,
   and a completed or partially completed Execution has usable evidence for the
   chosen criterion: a primary-Check score for quality, or measured median latency
   for speed-only ranking. Map each row's `candidateId` to the selected model or saved Workflow
   ID and its `runId` and `executionId` to `workflow_evals_executions_get` for state.
   Missing Check scores and missing or incompatible measured latency sort last;
   a rank position is not an approved gate verdict. Check each row's `checks`, and
   `workflow_evals_results_overview` when needed, against every approved required
   Check score and pass-rate gate; disqualify and explain each failed rule. Page
   `workflow_evals_results_cases_list(eval_id, run_id, execution_id, limit?, cursor?)`
   through `nextCursor` for each finalist and pass returned row `id` values as `case_id` to
   `workflow_evals_results_case_get(eval_id, run_id, execution_id, case_id)` for
   needed judgments. Reconcile the saved Case IDs and Check outcomes
   with the approved Case inventory and must-never rules. Hidden, missing, or unusable
   required Case evidence cannot establish a pass; aggregates alone are insufficient.
   Missing gate evidence is unavailable, not a pass. Exclude failed and cancelled Executions,
   and treat a missing required Check score as unavailable evidence. For a speed decision,
   require measured `medianLatencyMs` values from the same `latencySource`; mixed inference
   and round-trip measurements cannot identify a speed winner. If an otherwise
   eligible candidate lacks comparable timing, report no definitive speed winner
   for the selected set and seek approval for a fresh timed Run or narrower comparison.
   Explain ties,
   failed Cases and missing results. If no eligible result remains, say there is
   no winner and ask for a corrected Eval or candidate set.

For a search that designs and tunes new Workflow architectures, continue with
the portfolio and joint Run process below.

## Candidates are saved Workflows with descriptive names

Delegate each candidate build to `agent_chat` with its intended approach, model and output
contract. The Roboflow in-app agent validates before saving; poll `agent_chat_result` for long
builds. Record the returned Workflow in `created.json` with its id, url slug, family, parent
(if tuned from another candidate), and the change in one sentence. Saved rather than inline: the user can
open any candidate in the UI, Run payloads stay small, and cleanup is a list of slugs.

**Name pattern:** `<model or checkpoint> + <approach> (<key change>) · cNN · <timestamp>`.
Examples: `Qwen 27B + evidence booleans (quarter-height close-up) · c30 · 1856`,
`CLIP scene + crop → PP-OCR digits, no possession · c11 · 1856`. Descriptive part first
because the results table truncates from the right; model first because it is the strongest
signal. Everything else goes in `business_context` and in `created.json`, not in the name.

Pre-existing Workflows the user brings join the portfolio with `pre-existing: true` in the
registry. They are never modified, renamed, or deleted.

Ask `agent_chat` to save a tuned candidate as a separate new Workflow with `parent` set in
the registry, retaining the parent for comparison. If the user instead authorizes replacing
it, continue its agent conversation; edits are drafts and require authorized publication
before a Run by Workflow ID uses them. If deploy gates refuse
an update, follow [publishing with checks or manual approval](../roboflow-inference/workflows.md#publishing-with-checks-or-manual-approval).
A saved draft does not replace the published version; do not bypass its gates.

## Keep prompts DRY

Generate manifests from one script (`candidates/generate.py` style): shared field
definitions, one context sentence, and the decision rules in `expression` blocks rather than
in prose. Variants then differ by one named change, which is what the round analysis needs.

## The portfolio

Target 20 to 40 candidates in the first round, spread over families. Not every family fits
every job; skip the ones that cannot produce the Goal Card's answer types. For each family,
check the block schema with `workflow_blocks_get_schema` (`manifest` = block type) and the
available models with `models_list`, `universe_search`, and `autolabel_models_list` before
writing anything.

| Family | What goes in | Typical answer types |
| --- | --- | --- |
| VLM, evidence pattern (default) | `qwen_vlm@v4` (native Qwen 3.8 VL 27B, 3.5 VL 2B/0.8B, 3 VL 2B), `open_ai@v7`, `google_gemini@v6`, `anthropic_claude@v3`; the VLM returns observable booleans, `expression` blocks decide | label, boolean, count |
| VLM, direct structured answer | same blocks, prompt returns the answer directly, `json_parser` | label, boolean, count, labelSet |
| VLM as classifier or detector | `vlm_as_classifier@v2`, `vlm_as_detector@v2` with foundation detectors | label, positionedObjects, count |
| Two-stage | `absolute_static_crop` or a detector crop, then a VLM or OCR on the crop; or a cheap model for the easy answers plus a strong one for the hard one | label, boolean, count |
| OCR on a fixed region | `absolute_static_crop` + `pp_ocr@v1` (reads 18 px digits; EasyOCR did not) + `property_definition` digit extraction | count, label |
| Foundation and public detectors | `roboflow_object_detection_model@v3` with public checkpoints (`yolov8n-640` COCO), zero-shot detectors | positionedObjects, count |
| Universe models | `universe_search` for models trained on the same objects | depends on the model |
| Detector plus logic blocks | detector, `detections_filter`, `detections_nearest_neighbor`, `dynamic_crop` + `clip_comparison` + `detections_classes_replacement`, `expression` | count, boolean, label derived from detections |
| Zero-shot CLIP | `clip_comparison@v2` with one prompt per value | label (weak on broadcast scenes: 37 of 37 pitch frames wrong) |
| Ensemble | two families answering, an `expression` reconciling, or two calls of the same model for different answers | label, boolean, count |
| Pre-existing | the user's own Workflows | as they are |

**Out of the defaults until the platform changes:** custom Python
(`dynamic_blocks_definitions`) times out inside Eval Runs; `qwen3_5vl@v2` and `smolvlm2@v1`
expose only a `parsed_output` of the wrong kind, so no parser can read them; Qwen 2.5 VL 7B
native fails to load; `enable_thinking` on Qwen 27B yields unparseable output.

What testing found: small native VLMs (2B, 0.8B) invent numbers (they answered
"11-11" for a 1-1 scoreboard) and fail any exact gate; the 27B reads a scoreboard from the
full frame as well as from a crop; the evidence pattern needs observable evidence, written as
things you could point at (player height relative to the frame, number of players visible,
a legible shirt number), and then beats or ties direct answering.

Within a family, vary one axis at a time between candidates so the round analysis can
attribute wins.

## Smoke, outside the Eval

Every manifest passes `workflow_specs_validate`, then `workflow_specs_run` on two or three
examples chosen to cover the answer values, before it is saved. A manifest that errors or
returns the wrong shape (scores as strings, a list where a string is due) is fixed or dropped
(registry: `dropped: smoke, <reason>`). Delegate "validate, smoke, save" for a batch of
manifests to one subagent working from `candidates/to-save-rN.json`, writing
`candidates/saved-rN.json`. Never read a ranking from smoke, and never read latency from it:
`workflow_specs_run` returns no timing.

## Submitting a Run

Say what the Run is before starting it: "round 1: 13 candidates × 77 examples".

```json
{
  "eval_id": "<eval>",
  "executions": [
    { "subject": { "kind": "savedWorkflow", "workflowId": "<id>", "subjectKey": "c13" },
      "bindingSet": { ...the validated BindingSet from the Eval... } }
  ],
  "case_selection": { "kind": "all" },
  "execution_reuse": "prefer",
  "idempotency_key": "<uuid4>"
}
```

- Every Execution uses the same `bindingSet`, which is why output names are frozen.
- `caseSelection` is always `all`. The suite is the unit of scoring.
- Reuse applies only when the Spec has no runtime (latency) check and the Dataset snapshot is
  unchanged since the candidate last ran; the response echoes `executionReuse: never`
  otherwise, and every candidate is re-executed. Budget for that after a correction round.
- Start polling with `workflow_evals_runs_get(wait_seconds=25)` immediately after submission
  and continue until the Run reaches a terminal state. Show meaningful progress changes and
  surface failures promptly; do not wait a fixed interval before the first poll. In testing,
  13 × 77 took 5 minutes, 9 × 77 with retries 12 minutes.
- If Eval setup, preview, or Run start is refused with 403 and the upstream
  `error.details.reason` is `model_unavailable`, read
  `details.models` for the affected step, provider, model, reason, and offered `recovery`
  codes (`omittedModelCount` means more steps were omitted). Nothing was saved or run. Explain
  the offered remedy: use or add a provider key, choose a model available through Roboflow,
  or upgrade only when `upgrade_plan` is offered. Ask before changing a model the user chose;
  do not retry the same request. A billing or credit refusal is a separate problem.
- If the server rejects the joint Run for a transient size or capacity reason, inspect the
  returned code and retry eligibility before proposing smaller Runs within the approved cost
  and retry limits. Do not split and retry an unchanged access, setup, billing or
  `model_unavailable` refusal. Record the error (code, message, requestId) in the report.

## Reading a round

1. Diagnose an incomplete Run before retrying: read
   `workflow_evals_runs_get(eval_id, run_id)` and
   `workflow_evals_executions_list(eval_id, run_id)` to identify affected Executions,
   then `workflow_evals_executions_get(eval_id, run_id, execution_id)` for each.
   In each `summary.caseOutcomes`, `failed` and `failureReasons` count runtime or scoring
   failures; a completed Case with a failed quality Check still counts as `completed` and
   needs result review, not an operational retry. `skipped` and `cancelled` are separate
   from failures. The Run's `summary.inputReadinessSkippedCases` counts distinct Cases
   excluded before execution and is not included in `caseOutcomes.skipped`; report it
   separately. Run outcome counts are per Execution × Case. If
   `executionsWithoutCaseBreakdown` is nonzero, older Executions lack reliable reason and
   skip counts: inspect their Execution summaries and do not treat the Run breakdown as
   complete. `failureReasons.unknown` means no recognized stored reason; browser-reported
   reasons come from browser capture, not a server diagnosis.
   If the diagnosed Run has `retry.allowed` and `retryableFailed` Cases, use
   `workflow_evals_runs_retry_failed` for operational failures, up to twice; then read the
   Run and Executions again. Native backends have returned transient 500s under load, but
   do not assume that is the cause of another Run. Export is refused on a partially
   completed Run with retryable Cases unless `allow_pending_retries` is set; use that only
   to read diagnostics.
2. Export once (`workflow_evals_exports_start`, JSON, then `exports_get_job` with
   `async_task_id`), download the artifact with a script, and run `rounds/analyze.py` on it:
   per candidate, gate errors, errors per Check, errors per answer value, median and p90
   latency, the failing Case names. Exports carry judgments and measurements, not the
   predicted value; `workflow_evals_results_case_get` gives it (8 KB per call), so fetch it
   only for the Cases you must see.
3. Gates. Reconcile each candidate's saved result Cases with the approved Case inventory;
   page `workflow_evals_results_cases_list` and inspect needed Case judgments before
   asserting must-never rules. A hidden, missing, or unusable required Case is
   unverified, not a pass. Compute each must-never rule and every approved required
   Check score and pass-rate threshold from the rows per Execution. Gate-breakers are marked `disqualified`, with
   the failed rule explained, but stay in the table for analysis. Only completed or
   partially completed Executions with evidence for the chosen ranking criterion can
   enter a final ranking: a primary-Check score for quality or measured comparable
   median latency for speed-only ranking. Failed and cancelled Executions cannot
   establish a winner, nor can missing evidence for an approved required gate.
4. Rank the eligible results by the Goal Card's order, criterion by criterion. If none
   remains, report no winner. Use comparable measured median latency only; missing
   latency or different `latencySource` values among otherwise eligible candidates
   mean there is no definitive speed leader for that round.
5. Noise. From round 2 on, compare every unchanged candidate with its previous round. The
   largest move per criterion is the noise band (in testing: 0-2 on a 77-frame scene
   label, up to 6 on possession). Differences inside the band are ties, broken on the next
   criterion; say so in the round line.
6. Analysis, written to `rounds/r<N>/analysis.md`: per family, what it gets right and wrong,
   with example ids; which failures are shared by everyone (send them to the user as a
   contact sheet with key and actual predictions printed for review); which are
   family-specific. To diagnose a shared miss, read the predicted values for a few of them.
7. Tell the user: a table of candidates with errors per criterion and latency, one or two
   sentences of insight, a link to that completed Run ("Explore results"), and what
   the next round adds and prunes. Call the best eligible candidate a provisional
   leader until final validation; if none is eligible, say there is no leader.
   Use visual evidence below when it clarifies the result.

## Linking app results

After each completed round, link its exact Run so the user can browse all candidates and
Cases in the app. In the final delivery, include both the Eval link ("Open Eval") for
its history and the completed finalists Run link ("Explore final results") for the scores
being reported. Keep these links alongside the summary and in `report.md`.

Use the Eval's returned `url` slug and the actual workspace slug to build the
registered app routes in `gotchas.md`; use the returned Run `id` for its detail route.
If a future response supplies an app URL, prefer that authoritative URL. A signed artifact
`readUrl` is not an app results link. If the required URL or identifiers are unavailable,
give the known resource id and say the link is unavailable; never invent a URL or present
pending results as complete.

## Showing saved-result evidence

Reuse the completed Run's saved results; never rerun inference solely to render a visual.
Choose a small set of same-Case comparisons covering gains, regressions, and remaining
failures when present. Fetch actual predictions only for these examples with
`workflow_evals_results_case_get`. Use `draw-vision` as routed in `SKILL.md` to show ground
truth beside named candidates' predictions and check outcomes, with Case ids and video
timestamps. Caption scalar labels; overlay boxes or masks only when retained predictions
or ground truth contain that geometry. Mark missing predictions/geometry unavailable; never
reconstruct them from pass/fail. This presentation sample does not replace whole-suite scoring.

When a tradeoff needs explaining, plot the Goal Card's quality metric against measured
latency with ordinary plotting tools suited to the environment. Name the metric, its better
direction, and latency units/statistic (median or p90). Default to a scatter plot with latency
on X and the selected Goal Card quality metric on Y: one point per candidate Workflow,
colored by family, with finalists labeled and the latency budget drawn as a vertical line
when specified. Prefer PNG/SVG for display and sharing; use interactive HTML only when the
interaction adds value and the host supports it.
Compare only compatible checks, ground-truth snapshots, scoring populations, and
measured runtime/reuse conditions. Separate and label incompatible historical runs; show
latency as unavailable when unmeasured, and do not invent an aggregate quality score. Trace
metrics to saved Run/Execution ids and suite revisions, not screenshot captions.

For historical Runs of one Eval, page through `workflow_evals_runs_list(eval_id, limit?,
cursor?)` and compare the Run summaries before interpreting score deltas. Require
equal `datasetSnapshotFingerprint` and `compiledSpecFingerprint` when present, equal
`selectedCaseCount`, and a verifiably identical selected Case population. Read
`workflow_evals_runs_configuration(eval_id, run_id)` for each Run. For each fingerprint
that is null on both Runs, independently compare that frozen dimension:
`sharedConfiguration.compiledSpec` for the Spec, and the Dataset manifest's stable
fields (Dataset ID, generation, revisions, contracts, selection and skipped Case IDs)
for the Dataset.
Shard IDs are storage references, not Case-content fingerprints. Page saved Case results
and compare each selected Case ID, frozen inputs, ground truth, slices and relevant
media identity, not expiring signed URLs, with `workflow_evals_results_case_get`.
Hidden, missing or
unverifiable frozen Case evidence prevents comparison.
Equal nulls or Case counts alone prove nothing. If a fingerprint is present on only
one Run, the cross-Run ranking API returns 409. Verify the same
frozen Dataset and Case population when both select all Cases, or compare exact
selected `caseIds` when both selections are explicit. If frozen inputs or selection
cannot be verified, or the API returns 409 for a mismatch or unverifiable selection,
treat the Runs as incomparable,
present the Runs separately, and name no cross-Run winner if no eligible comparable
result remains. MCP `workflow_evals_model_comparison_rank` ranks one model comparison,
not arbitrary Runs; read their saved Execution results and use
`workflow_evals_results_compare(eval_id, execution_ids)` only for completed compatible
Executions. Check runtime and reuse conditions as well.

If temporal context helps explain a transition, optionally render a short saved clip or frame
sequence with `draw-vision`. Align predictions to actual source timestamps and mark unscored
gaps; do not interpolate predictions. Per-frame evidence is not stateful video validation or
live inference, and recorded latency replay is not camera/edge FPS.

Inspect visual artifacts for legibility and save them with the report. Display them in the
conversation when supported; otherwise attach or open the saved files. Choose only visuals
that help the current question; charts and clips are not required for every round.

## Tune and prune rounds

Each round:

- **Keep** the survivors unchanged, so every round compares the full field.
- **Add** tuned variants of the top candidates (default: top 3 to 5, one to three variants
  each), each targeted at one named failure: one definition rewritten in observable terms,
  one threshold, one phrasing of the hard question, one model swap. Each variant is a new
  saved Workflow with `parent` set.
- **Prune** the bottom third and every disqualified candidate that has no obvious fix.
  Pruned candidates stay in `created.json` (`pruned: round N`) for cleanup.
- **Run** once on the whole suite, read, re-rank, re-analyze. One line to the user: round,
  completed Run link, provisional leader if any, errors per criterion, what changed,
  what the next round does.

Stop when an eligible provisional leader is perfect on the suite for two rounds, when two
rounds in a row
change nothing in the top three beyond the noise band, or when the budget from Checkpoint 2
is spent. Default: 3 tune rounds after round 1.

## The finalists Run (Phase 5)

Rerun the top three plus every pre-existing Workflow alone, `execution_reuse: "never"`, on
the whole suite including any new examples. When speed is in the Goal Card, first add the
`latency@1` check to the Spec (`workflow_evals_specs_update` with the revision) so this Run
measures it without load from other candidates. Explain that this changes the Eval's
shared Spec and forces fresh inference; obtain approval for that revision and the
finalists Run cost before saving or starting it. Report, per candidate, the range across the
last tune round and this Run, the rare-value slices, and the per-Case diff between
eligible finalists (`workflow_evals_results_compare` with two execution ids; it returned
`INTERNAL_ERROR` twice in testing, so compute the diff from the two exports when
it fails). Without a new source, say so; never carve a holdout out of the suite.

Pick a winner only from final available evidence after every approved required Check score,
pass-rate and must-never gate is met. Rank eligible completed or partially completed
Executions by the Goal Card order with ties inside the noise band broken on the next
criterion. Missing primary scores or comparable measured median latency cannot decide
those criteria. If otherwise eligible finalists lack comparable timing when speed decides,
report no definitive speed winner. Tell the user when the strict order and the
noise-aware order disagree, and which one you applied. If no candidate remains eligible,
report no winner and each
failed or unavailable rule; ask what to revise before another paid Run.

## Provider down

When a provider returns 500 on every call: probe each provider with a one-image caption spec
through `workflow_specs_run`, port the design to a working provider (native Qwen 27B is a
good stand-in), keep the down family's manifests as files so they can join a later round, and
record the errors and reference ids in the report. Diagnose from the returned status, code
and message: authentication or key-configuration errors warrant checking the workspace's
managed-key status or supplying a key; rate-limit and server errors do not establish a key
problem. If the error is inconclusive, report the cause as unknown. How long a failure
persists does not identify its cause; use working providers meanwhile.

## Cleanup

Read `created.json`. If no finalist passes all approved required gates, retain every
created candidate Workflow; do not prepare champion-dependent deletion. With a supported
winner, propose deleting the other Workflows with `pre-existing: false` in one named
list. `workflows_delete` takes the **url slug**, not the id, and
is a soft delete to the workspace Trash, restorable for 30 days with
`trash_restore_workflow`. Runs keep a frozen snapshot of each Subject, so deleting candidate
Workflows does not erase the results. Delegate the deletes to a subagent from
`cleanup-list.json`, then verify any retained winner still exists with `workflows_get`. Offer
separately to delete the Runs (two-step deletion with impact and `deletion_key`). Never
propose deleting a pre-existing Workflow, the Eval, the Spec, or the Dataset.

## report.md

```
# <slug>: Workflow optimization, <dates>

## Goal Card
<as approved, with the rules added during the review>

## Test suite
Eval <name> (<id>), Spec (<id>, revision), Dataset (<id>, <count> Cases). Examples by source,
coverage per answer value, not-applicable examples, corrections the user made, caveats.
Eval app link for browsing the suite and Run history.

## Portfolio
| id | name | family | change | source (me / pre-existing) | status |
Dropped before any Run, and why. Families that could not enter (provider down).

## Runs
| Run id | purpose | candidates | examples | started |
Link each completed Run using the app-link guidance above.

## Round 1
| candidate | gate | criterion 1 | criterion 2 | latency | status |
Analysis: per family, shared failures, answer-key corrections that followed.

## Tune rounds
| round | Run | added | pruned | provisional leader (if any) | errors per criterion | what changed |
Noise band measured on unchanged candidates.

## Validation on new examples / finalists Run
| candidate | criterion 1 (round / rerun) | criterion 2 (round / rerun) | latency | rare slices |
Per-Case diff of eligible finalists when available. Or: no new source; validated on search examples only.

## Decision
If no candidate meets all required gates or evidence is unavailable, state no winner and
name the failed or missing rules and the candidate Workflows retained for review.
Otherwise describe the winner in words: key settings, scores, why it beat the
runner-up, and where it still fails (with the frames). Give its saved name and id,
and compare it with any pre-existing Workflow.
Validation limitations, including whether any new source was available. Visual artifact paths
and the Run/Execution and suite revision supporting each comparison or chart.
Eval link and completed finalists Run link for exploring the final results in the app.

## Resources
| kind | name | id | status (kept / deleted / pre-existing) |

## Notes for the workflow-from-eval skill
Pointer to skill-bugs.md and friction.md.
```

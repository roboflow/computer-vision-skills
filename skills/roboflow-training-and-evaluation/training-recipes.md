# Version reuse and training recipes

## Choose a ready version

Use `versions_get(project_id, version_number)` to check readiness and the images, labels, and splits. Reuse a ready version when those match the requested training. Generate a new version only when the data or version-level transforms need to change. MCP `versions_generate` uses the REST generation route: it applies version preprocessing and augmentation and has no training-purpose option.

A modern version can support several trainings with different architectures or recipes, including concurrent runs. Check existing runs with `trainings_list(project_id, version_number)` before starting another. A legacy single-model-per-version version that already has its model rejects a second training with a 409; generate a fresh version in that case.

## Configure a model-specific recipe

Call `trainings_describe_recipe(project_id, version_number, model_type)` for the chosen architecture and version. Read its `schema` for supported hyperparameters, online preprocessing and augmentation steps, and input rules. Start from its ready-to-submit `template`, edit only the requested settings, and pass the **whole template** to `trainings_create(project_id, version_number, model_type=..., train_recipe=...)`.

Keep `hyperparameters` sparse: omitted keys retain the server's tuned defaults. Set online augmentation steps in the supported `{name, params: {...}}` shape. Version-generation preprocessing and augmentation options use a different shape; do not pass them as recipe steps. The recipe description reports recipe access and runtime availability, not the model registry's size lock. For ConvNeXt Base or Large, verify the current workspace model lock separately; `availability.entitled` does not establish size eligibility. If recipe access is refused or no usable schema/template is returned, do not invent a recipe or silently drop it and start a different training; agree on any change to the paid run with the user. Ordinary training without a custom recipe does not require a recipe description.

## Schedule and track several runs

Agree on parallel or sequential execution before launching several paid runs, and confirm each candidate's architecture, recipe, and credit use. Launch one `trainings_create` per approved candidate; retain each returned `trainingId` and use it with `trainings_get(project_id, version_number, training_id)` to track that run. A queued launch is not a completed training.

# Version reuse and training recipes

## Choose a ready version

Use `versions_get(project_id, version_number)` to check readiness and the images, labels, and splits. Reuse a ready version when those match the requested training. Generate a new version only when the data or version-level transforms need to change. MCP `versions_generate` uses the REST generation route: it applies version preprocessing and augmentation and has no training-purpose option.

A modern version can support several trainings with different architectures or recipes, including concurrent runs. Check existing runs with `trainings_list(project_id, version_number)` before starting another. A legacy single-model-per-version version that already has its model rejects a second training with a 409; generate a fresh version in that case.

## Configure a model-specific recipe

Call `trainings_describe_recipe(project_id, version_number, model_type)` for the chosen architecture and version. Read its `schema` for supported hyperparameters, online preprocessing and augmentation steps, and input rules. Start from its ready-to-submit `template`, edit only the requested settings, and pass the **whole template** to `trainings_create(project_id, version_number, model_type=..., train_recipe=...)`.

Keep `hyperparameters` sparse: omitted keys retain the server's tuned defaults. Set online augmentation steps in the supported `{name, params: {...}}` shape. Version-generation preprocessing and augmentation options use a different shape; do not pass them as recipe steps. The recipe description reports access and runtime availability. If recipe access is refused, do not silently drop the recipe and start a different training; agree on any change to the paid run with the user.

## Filter by Tag

All required tags must match and any excluded tag removes a match. The preflight count uses current project tags and can skip filters without named tags, including **Images Without Any Tags**. Check the version's Images page and the submitted recipe separately.

For `recipe_filter_tags_keep_no_images`, compare the required and omitted tags with the intended data. Ask before relaxing the filter. A later stage can be refused after earlier stages start. Check `trainings_list` for the parent and each stage before retrying a paid launch.

## Schedule and track several runs

Agree on parallel or sequential execution before launching several paid runs, and confirm each candidate's architecture, recipe, and credit use. Launch one `trainings_create` per approved candidate; retain each returned `trainingId` and use it with `trainings_get(project_id, version_number, training_id)` to track that run. A queued launch is not a completed training.

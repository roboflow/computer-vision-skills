# Roboflow Training Model IDs

Use these exact `model_id` values. Do not guess: wrong IDs cause training failures.

RF-DETR Atto, Femto, and Pico are object detection sizes licensed under PML-1.0; they are not RF-DETR Seg sizes.

## Custom training recipes

Call `trainings_describe_recipe(project_id, version_number, model_type)` for the selected dataset version. Its `schema` lists valid hyperparameters, supported online preprocessing and augmentation, and resolution rules; its `template` is a ready-to-submit recipe. Change only settings needed for the user's goal, then pass the whole template as `trainings_create(project_id, version_number, model_type=..., train_recipe=...)`. Omitted hyperparameters keep the server's tuned defaults. Check recipe availability and validation errors before starting a paid run.

For RF-DETR detection and instance segmentation, `train_recipe.hyperparameters.num_queries` controls the maximum detections per image. Leave it unset unless the task needs a different count. An explicit value must be 1–600 and at most the encoder token count at the recipe's effective input resolution. The token count is `(grid-rounded resolution / model patch size)²`; lowering resolution may lower this cap. The recipe schema gives the static 1–600 bound and the model's resolution rounding rule, while the platform checks the resolution-dependent cap when training starts.

When `num_queries` is omitted, the effective value is **the smaller of the model size's default and that encoder token count**. Detection defaults are 300 for Atto and Nano through 2XL, and 200 for Femto and Pico. RF-DETR Seg defaults are 100 for Nano/Small, 200 for Medium/Large, and 300 for XL/2XL. The server fills in the capped value when the resolution has fewer tokens than the size's default. Keypoint and semantic segmentation models do not expose `num_queries`.

For DINOv3, custom training resolution is rounded to the nearest multiple of 16 pixels (minimum 16) to match its patch grid. Check the effective resolution before comparing runs or estimating image detail.

## Object Detection

| Family | model_id values |
|---|---|
| **RF-DETR** (named-model default) | `rfdetr-atto`, `rfdetr-femto`, `rfdetr-pico`, `rfdetr-nano`, `rfdetr-small`, `rfdetr-base`, `rfdetr-medium`, `rfdetr-large`, `rfdetr-xlarge`, `rfdetr-2xlarge` |
| YOLO26 | `yolo26n`, `yolo26s`, `yolo26m`, `yolo26l`, `yolo26x` |
| YOLOv12 | `yolov12n`, `yolov12s`, `yolov12m`, `yolov12l`, `yolov12x` |
| YOLOv11 | `yolov11n`, `yolov11s`, `yolov11m`, `yolov11l`, `yolov11x` |
| YOLOv8 | `yolov8n`, `yolov8s`, `yolov8m`, `yolov8l`, `yolov8x` |
| YOLO-NAS | `yolo_nas_s`, `yolo_nas_m`, `yolo_nas_l` |
| YOLOLite CPU | `yololite-edge-n`, `yololite-edge-s`, `yololite-edge-m`, `yololite-edge-l`, `yololite-edge-xl` |
| YOLOLite GPU | `yololite-n`, `yololite-s`, `yololite-m`, `yololite-l`, `yololite-xl` |

## Instance Segmentation

| Family | model_id values |
|---|---|
| **RF-DETR Seg** (named-model default) | `rfdetr-seg-nano`, `rfdetr-seg-small`, `rfdetr-seg-medium`, `rfdetr-seg-large`, `rfdetr-seg-xlarge`, `rfdetr-seg-2xlarge` |
| YOLO26 Seg | `yolo26n-seg`, `yolo26s-seg`, `yolo26m-seg`, `yolo26l-seg`, `yolo26x-seg` |
| YOLOv11 Seg | `yolov11n-seg`, `yolov11s-seg`, `yolov11m-seg`, `yolov11l-seg`, `yolov11x-seg` |
| YOLOv8 Seg | `yolov8n-seg`, `yolov8s-seg`, `yolov8m-seg`, `yolov8l-seg`, `yolov8x-seg` |
| SAM3 | `sam3-large` |

## Keypoint / Pose

`rfdetr-keypoint-two-stage` is a two-stage training architecture, currently enabled by MCP only for eligible staging workspaces. Check the project's unlocked catalog; availability and validation errors are authoritative. For `trainings_create(model_type="rfdetr-keypoint-two-stage", stages={...})`, configure `detector` and `keypointHead` separately using the available stage models. Set epochs within each stage, not at the top level. Use the exact trained model reference returned by the training tools for inference. If the architecture is unavailable, explain the limit and discuss supported alternatives; honor explicit supported choices.

For pretrained inference on the COCO human body skeleton, use `roboflow/rfdetr-pose-<detector>-<head>` with each size `nano`, `small`, `medium`, or `large` (for example `roboflow/rfdetr-pose-nano-nano`). The first size is the person detector, the second is the keypoint head; the head runs once per person. These are inference IDs, not training `model_type` values. They do not predict whole-body hand or detailed face landmarks, animals, or arbitrary custom skeletons.

| Family | model_id values |
|---|---|
| **RF-DETR Pose** (custom training, when available and unlocked) | `rfdetr-keypoint-two-stage` |
| YOLO26 Pose | `yolo26n-pose`, `yolo26s-pose`, `yolo26m-pose`, `yolo26l-pose`, `yolo26x-pose` |
| YOLOv11 Pose | `yolov11n-pose`, `yolov11s-pose`, `yolov11m-pose`, `yolov11l-pose`, `yolov11x-pose` |
| YOLOv8 Pose | `yolov8n-pose`, `yolov8s-pose`, `yolov8m-pose`, `yolov8l-pose`, `yolov8x-pose` |

## Classification

| Family | model_id values |
|---|---|
| ViT | `vit-base-patch16-224-in21k` |
| ResNet | `resnet18`, `resnet34`, `resnet50`, `resnet101` |
| ConvNeXt | `convnext_nano`, `convnext_tiny`, `convnext_small`, `convnext_base`, `convnext_large` |
| DINOv3 | `vit_base_patch16_dinov3.lvd1689m`, `vit_small_patch16_dinov3.lvd1689m` |

All five ConvNeXt IDs are 224x224 classification choices. Nano, Tiny, and Small pass the model-size paid-plan gate; Base and Large need `isPaidPlan` or `canTrainAllModels`. Check the workspace's current size lock when exposed; a recipe description reports recipe access, not this lock. If the lock cannot be checked, disclose that uncertainty and offer a size that passes this gate, subject to other availability checks, or a plan/feature review. Do not launch Base or Large until its current lock confirms eligibility. Pass the user's selected ID as `model_type` to `trainings_create`; omitting it selects the classification default ViT.

## Semantic Segmentation

| Family | model_id values |
|---|---|
| DeepLabV3+ | `deeplabv3plus` |

## Multimodal / VLM

| Family | model_id values |
|---|---|
| Qwen3.5 VL | `qwen3_5-2b-peft`, `qwen3_5-0.8b-peft` |
| Qwen3 VL | `qwen3vl-2b-instruct`, `qwen3vl-2b-instruct-peft` |
| SmolVLM | `smolvlm2-peft`, `smolvlm-256m-peft` |
| Florence 2 | `florence-2-base`, `florence-2-large`, `florence-2-base-peft`, `florence-2-large-peft` |
| PaliGemma 2 | `paligemma2-3b-pt-224`, `paligemma2-3b-pt-448`, `paligemma2-3b-pt-896`, `paligemma2-3b-pt-224-peft` |
| Qwen2.5 VL | `qwen25-vl-7b`, `qwen25-vl-7b-peft` |

## Other

| Model | model_id | Notes |
|---|---|---|
| SAM3 (zero-shot, workflows) | `sam3/sam3_final` | Always set `class_names`; no other props unless user asks |
| Custom / workspace | `workspace/model` or `dataset/version` | e.g., `construction-safety/2` |

## COCO 80 Classes (RF-DETR coverage)

person, bicycle, car, motorcycle, airplane, bus, train, truck, boat, traffic light, fire hydrant, stop sign, parking meter, bench, bird, cat, dog, horse, sheep, cow, elephant, bear, zebra, giraffe, backpack, umbrella, handbag, tie, suitcase, frisbee, skis, snowboard, sports ball, kite, baseball bat, baseball glove, skateboard, surfboard, tennis racket, bottle, wine glass, cup, fork, knife, spoon, bowl, banana, apple, sandwich, orange, broccoli, carrot, hot dog, pizza, donut, cake, chair, couch, potted plant, bed, dining table, toilet, tv, laptop, mouse, remote, keyboard, cell phone, microwave, oven, toaster, sink, refrigerator, book, clock, vase, scissors, teddy bear, hair drier, toothbrush.

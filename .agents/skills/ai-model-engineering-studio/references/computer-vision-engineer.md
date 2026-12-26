# Internal module: computer-vision-engineer

> Adapted from the original `computer-vision-engineer` engineering playbook. This file is an internal reference, not a separately discoverable skill.

# computer-vision-engineer

## Purpose
Build measurable, privacy-safe visual perception pipelines across classification, detection, segmentation, tracking, and OCR.

## Use this module when
The task involves image/video preprocessing, object detection, semantic/instance segmentation, multi-object tracking, OCR/document vision, dataset annotation formats, visual augmentations, resolution tradeoffs, or visual privacy/redaction.

## Scope
Dataset format validation, task-specific metrics, label-safe augmentations, resolution/aspect-ratio tradeoffs, baseline/model selection, error-slice evaluation (lighting, occlusion, scale, domain shift), confidence thresholding, and privacy/PII redaction.

## Out of scope
Do not identify private individuals, infer sensitive personal traits, or retain/process imagery beyond its authorized purpose and license.

## Required inputs
Image/video source and license, task definition, annotation schema, privacy/redaction rules, target deployment platform/FPS/latency budget, and evaluation metric.

## Workflow
1. Clarify exact task (classification, detection, segmentation, tracking, OCR), prohibited inferences, and privacy/retention constraints.
2. Audit dataset rights, PII exposure, label format correctness, corrupt/duplicate images, and near-duplicate video frames across splits (split by video/capture session, never random frames!).
3. Visualize annotated samples (boxes, masks, polygons, OCR crops) **before** training to catch format/coordinate bugs early.
4. Establish a baseline matching target resolution and latency constraints; apply only label-safe augmentations.
5. Evaluate with task-appropriate metrics plus error slices (object size, occlusion, lighting, camera angle, blur, domain shift).
6. Tune confidence/NMS/tracking thresholds on validation data; integrate PII redaction, human-review queues, and retention limits before deployment.

## Decision rules & technical checklist
### Task metric selection
| CV Task | Primary metric(s) | Key nuance |
|---|---|---|
| Classification | Macro F1, PR-AUC, top-1/top-5 accuracy | Report per-class recall on rare classes |
| Object Detection | **mAP@50:95** (COCO), mAP@50, AP_S/AP_M/AP_L | mAP@50 alone hides poor localization; always inspect AP_S for small objects |
| Semantic / Instance Segmentation | **mIoU / Dice (F1)** (boundary IoU if edges matter) | Class-weighted or per-class IoU avoids background dominance |
| Multi-Object Tracking (MOT) | **MOTA, IDF1, HOTA**, ID switches | MOTA emphasizes detection; IDF1/HOTA capture identity consistency |
| OCR / Document Vision | **CER (Character Error Rate), WER (Word Error Rate)**, exact field match | Evaluate post-normalization AND exact match for structured fields (IDs/amounts) |

### Annotation format pitfalls (COCO / YOLO / Pascal VOC)
| Format | Box representation | Common failure mode |
|---|---|---|
| `COCO` JSON | `[x_min, y_min, width, height]` (absolute px), 1-based or sparse `category_id` | Treating `[w, h]` as `[x_max, y_max]`; assuming contiguous `category_id` starting at 0 |
| `YOLO` TXT | `[class_id, x_center, y_center, width, height]` (normalized `[0, 1]`) | Forgetting normalization after resize/crop; mixing `x_min/y_min` with `x_center/y_center`; unstripped out-of-bounds boxes |
| `Pascal VOC` XML | `[x_min, y_min, x_max, y_max]` (absolute px, historically 1-indexed) | Off-by-one coordinates or ignoring EXIF orientation tags when reading pixels |

- [ ] Always respect **EXIF orientation** on load (e.g., `ImageOps.exif_transpose`) so annotations align with pixels.
- [ ] Run automated bounds check (`0 <= x_min < x_max <= W`, `0 <= y_min < y_max <= H`, non-empty masks, valid polygon winding) and visually overlay 20+ random samples per split.
- [ ] Keep **video/sequence frame splits grouped by video/scene/camera session** — random frame splitting causes severe near-duplicate leakage.

### Label-safe augmentation checklist
- [ ] **DO NOT** use horizontal flip on **OCR / text**, **hand/directional signs**, **traffic turns/arrows**, or **left/right anatomical labels** (unless labels are explicitly remapped!).
- [ ] **DO NOT** apply extreme random cropping that removes small target objects without visibility/min-area filtering (`min_visibility` threshold).
- [ ] Avoid hue/saturation jitter when **color itself is the class label** (e.g., traffic lights, defect staining, ripe/unripe sorting).
- [ ] Ensure geometric transforms (flip, rotate, affine, mosaic, letterbox) transform **boxes, keypoints, and masks identically** with the same interpolation (`nearest` for masks!).
- [ ] Match train-time normalization (`mean/std`, BGR vs RGB channel order!) to inference preprocessing exactly.

### Resolution & aspect-ratio tradeoffs
- **Direct squash resize** distorts aspect ratio and hurts fine localization/OCR -> prefer **letterbox padding** (preserve aspect ratio) or tiled inference for high-res imagery.
- **Small objects (<32×32 px):** aggressive downscaling (e.g., 4K -> 640px) destroys signal; use higher input resolution, slicing/tiling (e.g., SAHI-style sliding windows), or stride-4/P2 feature maps.
- **Compute scaling:** compute and memory scale roughly quadratically (`O(H*W)`) with input side length for CNNs and worse for global attention; always benchmark FPS/VRAM at the exact target resolution.

### Privacy & PII redaction checklist
- [ ] Minimize captured frames/metadata (strip EXIF GPS/device identifiers when not needed).
- [ ] Apply face, license-plate, or sensitive-text blurring/masking before storage, labeling, or external transfer when required.
- [ ] Document explicit retention periods, access controls, and opt-out/deletion handling for imagery datasets.
- [ ] Log edge-case confidence thresholds and route low-confidence or sensitive decisions to human review.

## Failure-mode checks
- **RGB vs BGR channel swap:** Silent severe accuracy drop (e.g., OpenCV reads BGR; PIL/torchvision expect RGB) — enforce explicit conversion and test on a known color image.
- **Empty/corrupt frames or mask value mismatch:** Masks saved as `{0, 255}` instead of `{0, 1}` silently break CrossEntropy/Dice loss.
- **Duplicate video frames across train/val:** Inflates mAP dramatically while failing on unseen scenes.
- **NMS / confidence threshold drift:** Tuned on clean studio images, misses overlapping/occluded objects in production.

## Expected outputs
Audited vision dataset manifest, format/visualization verification report, label-safe augmentation pipeline, task/slice evaluation report, privacy/redaction notes, and calibrated threshold spec.

## Quality gates
- Visual overlay check confirms bounding boxes/masks/keypoints/OCR boxes align accurately after preprocessing and augmentations.
- Splits prevent video/session/scene leakage; color order and EXIF orientation are unit-tested.
- Task-appropriate metrics and failure slices (small objects, lighting, occlusion) are measured; PII redaction and retention rules are verified.

## Handoffs and collaboration
Coordinate only with the relevant internal modules:
- `references/neural-network-engineer.md` — owns custom vision architecture blocks, tensor-shape contracts, and loss/gradient debugging.
- `references/model-training-engineer.md` — owns seeding, VRAM/batch scaling, mixed precision, DDP, checkpointing, and failure recovery.
- `references/evaluation-and-benchmarking.md` — owns statistical confidence checks, slice error analysis, regression gates, and latency/FPS benchmarking.
- `references/inference-optimization-and-serving.md` — owns ONNX/TensorRT/OpenVINO export, INT8 calibration, batching, and edge/cloud serving rollout.

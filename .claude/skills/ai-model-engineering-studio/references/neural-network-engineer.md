# Internal module: neural-network-engineer

> Adapted from the original `neural-network-engineer` engineering playbook. This file is an internal reference, not a separately discoverable skill.

# neural-network-engineer

## Purpose
Translate a learning or inference task into a mathematically sound, debuggable neural architecture with verified tensor contracts and healthy optimization dynamics.

## Use this module when
The task involves designing, modifying, or debugging custom neural network architectures, tensor shapes, layer blocks, activations, loss functions, initialization, normalization, gradient diagnostics, LR schedules, or regularization.

## Scope
Architecture selection, tensor-shape specifications and assertions, layer/block composition, activation and normalization choices, loss/output alignment, initialization, gradient/NaN debugging, LR schedules, and regularization.

## Out of scope
Do not ship toy architectures without task/data justification or skip sanity checks before launching multi-hour training runs.

## Required inputs
Task definition, input/output tensor specs (shapes, dtypes, value ranges), label semantics, dataset size, compute limits, target metric, and framework conventions.

## Workflow
1. Confirm the task cannot be solved more simply by a linear/GBDT baseline or off-the-shelf pretrained backbone.
2. Specify input/output tensor contracts (including batch, sequence/spatial, channel dims, and masks) before coding layers.
3. Implement modular blocks with explicit shape assertions and matching output/loss semantics (logits vs probabilities).
4. Run the **1-batch overfit sanity check** and initial loss check before full training.
5. Verify initialization, normalization, gradient norms, and learning-rate schedule on a short pilot run.
6. Diagnose learning curves (bias vs variance, gradient stability, error slices) before tuning capacity or regularization.

## Decision rules & technical checklist
### Tensor shape & loss contract assertions
- [ ] Assert expected rank and dimensions at module boundaries (e.g., `assert x.shape == (B, T, D)` or `einops`-style comments documenting every axis).
- [ ] Verify mask conventions explicitly (`True = keep` vs `True = mask/pad`) and dtype (`bool` vs additive `-inf`).
- [ ] Match loss input expectations: pass **raw logits** to `BCEWithLogitsLoss` / `CrossEntropyLoss` (avoid double `softmax`/`sigmoid`).
- [ ] Assert finite values on dummy forward/backward pass (`torch.isfinite(loss).all()`).
- [ ] Check parameter count and trainable-parameter ratio match expectations (no accidentally frozen or duplicated parameters).

### Mandatory 1-batch overfit sanity check
Run **before** any full training job:
1. Disable dropout, label smoothing, and stochastic augmentations (keep deterministic).
2. Slice 1 small batch (e.g., 2–8 examples).
3. Verify initial loss matches theory:
   - Balanced `C`-class classification: `loss ≈ ln(C)`.
   - Binary classification (50/50): `loss ≈ ln(2) ≈ 0.693`.
   - Zero-centered regression (normalized targets): loss ≈ target variance.
4. Train for ~50–200 steps on that single batch; loss must drop monotonically toward ~0 (or near noise floor for label ambiguity).
5. If it fails to overfit: check LR, disconnected graph (detached tensor / missing `nn.Parameter`), wrong loss/target shape broadcasting, bad mask, or inverted label sign.

### Initialization & normalization heuristics
| Layer / block | Heuristic |
|---|---|
| `Linear` / `Conv` with ReLU/GELU/SiLU | Kaiming (He) normal/uniform; Xavier/Glorot for tanh/sigmoid |
| Pre-LN Transformer blocks (default) | `RMSNorm` or `LayerNorm` before attention & MLP; more stable than Post-LN without long warmup |
| Deep residual branches | Zero-init or scale down final residual projection (`1 / sqrt(2 * num_layers)`) to stabilize early training |
| Imbalanced classification head bias | Initialize final bias to log-odds `log(p / (1 - p))` so initial loss doesn't spike |
| Small batch sizes (<16) | Prefer `GroupNorm` / `LayerNorm` over `BatchNorm` (noisy running stats) |

### Gradient norm, NaN, and exploding/vanishing debugging
- Log global gradient norm **before** clipping (`total_norm = clip_grad_norm_(params, max_norm)`).
- **Vanishing gradients (`norm << 1e-4`):** check dead ReLUs, saturated sigmoid/tanh, missing residual connections, excessive depth without norm, or zeroed inputs.
- **Exploding gradients / NaNs:** check LR too high, unmasked `log(0)` / `sqrt(negative)` / division by zero, `fp16` overflow (prefer `bf16` or enable `GradScaler`), attention logits overflow, or corrupted/NaN input batch.
- **Binary-search NaN triggers:** enable `torch.autograd.set_detect_anomaly(True)` temporarily on a single failing step (never leave enabled in production/full runs — large overhead).
- **Per-layer diagnostic:** print weight/grad norm ratios (`grad_norm / weight_norm`, healthy updates often around `1e-3` to `1e-2` times LR scale depending on optimizer).

### LR schedule & regularization rules
- Use **linear warmup + cosine decay** (5–10% warmup steps for Transformers/AdamW) with decoupled `weight_decay` excluded from biases and normalization layers (`1D` params).
- Separate overfitting vs underfitting first: only add dropout/weight decay/stochastic depth/label smoothing after confirming the model can fit training data.
- For fine-tuning pretrained backbones, start with 10×–50× smaller LR on pretrained layers than newly initialized heads.

## Failure-mode checks
- **Silent broadcasting bug in loss:** `(B, 1)` vs `(B,)` produces `(B, B)` loss tensor — always assert prediction and target shapes match strictly.
- **Train/eval mode mismatch:** Forgetting `model.eval()` / `torch.no_grad()` leaks dropout and mutates `BatchNorm` running stats during validation.
- **Weight decay on LayerNorm/biases:** Hurts representation scaling and optimization stability — use explicit parameter groups.
- **Shrinking gradient norm only in early layers:** Sign of broken skip connection or improper initialization scaling.

## Expected outputs
Architecture specification with tensor-flow table, reference module implementation with shape assertions, 1-batch overfit verification log, init/optimizer/LR config rationale, and gradient/loss diagnostics.

## Quality gates
- Explicit tensor shape/dtype/mask assertions pass on unit tests.
- 1-batch overfit check and theoretical initial-loss check succeed before full training.
- Zero NaNs/Infs in forward, loss, and backward passes; gradient norm logged and bounded.

## Handoffs and collaboration
Coordinate only with the relevant internal modules:
- `references/machine-learning-engineer.md` — owns feature/split governance, leakage audits, and classical baselines.
- `references/model-training-engineer.md` — owns deterministic seeding, VRAM/batch scaling, mixed precision, DDP/FSDP/DeepSpeed, checkpointing, and failure recovery.
- `references/computer-vision-engineer.md` — owns vision-specific backbones, label formats, augmentations, and spatial/tracking metrics.
- `references/evaluation-and-benchmarking.md` — owns formal evaluation harnesses, slice audits, and regression gates.

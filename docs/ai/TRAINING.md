# Training and reproducibility

The historical training archive contains `Yolov8n_training.py`, `args.yaml`,
`results.csv`, checkpoint weights and evaluation artifacts. The archived Python
script has an unquoted model expression and differs from the recorded arguments
(device, run name and custom augmentation config). The saved arguments are the
stronger evidence of the actual run. The recovered script is retained as a
[sanitized archival reference](training/original-script.py.txt), not runnable code.

The [recorded configuration](training/args.yaml) preserves all recovered argument
values except local data, project and save directory paths. Key settings are CPU,
image size 640, maximum 100 epochs, patience 10, batch -1, optimizer auto, seed 0,
deterministic true, workers 8, and cfg null. Training stopped after 43 epochs;
recorded elapsed training time was 13351.4 seconds. The older `augment.yaml` is
not established as having been used in this classification run. Recorded arguments
can include settings irrelevant to classification; their presence does not prove
that the classification trainer used every setting.

## Portable reconstruction (not executed against the original dataset)

Use a separate environment, not the production ROS environment. Install a Python
and PyTorch build compatible with Ultralytics 8.4.31 and the training machine,
then install the minimal requirements. The original Python/PyTorch versions and
full environment lock were not recovered. The original pretrained checkpoint
checksum is unavailable. Use a trusted local copy of official `yolo26n-cls.pt`.
PyTorch checkpoints must only be loaded from trusted sources.

From the repository root:

```bash
python3 -m venv ~/fault-detector-training-venv
source ~/fault-detector-training-venv/bin/activate
python -m pip install -r docs/ai/training/requirements.txt
python docs/ai/training/train.py \
  --data /path/to/classification_dataset \
  --weights /path/to/yolo26n-cls.pt \
  --project /path/to/training_runs \
  --dry-run
```

Remove `--dry-run` to initiate training only after confirming the dataset rights
and environment. The expected folder layout is train/val/test, each containing
`ok` and `spaghetti` subdirectories. The dry run checks directory presence and
resolves arguments; it does not validate images, load weights or train.

This entry point reconstructs the recorded arguments and is not the exact
historical source or a guarantee of matching weights or metrics. Exact dataset
reconstruction is not presently possible from the published source inventory.
No training data, pretrained weights or new checkpoints are supplied here.

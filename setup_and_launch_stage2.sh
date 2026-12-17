#!/usr/bin/env bash
set -euo pipefail

REMOTE_ROOT="$1"
DATA_ROOT="$2"
RUN_ROOT="$3"
SKIP_SMOKE="$4"
SKIP_LAUNCH="$5"
CONFIG_PATH="$6"

mkdir -p "$REMOTE_ROOT" "$DATA_ROOT" "$RUN_ROOT" "$RUN_ROOT/logs" "$RUN_ROOT/checkpoints" "$RUN_ROOT/export"
cd "$REMOTE_ROOT"

if [ -f "$REMOTE_ROOT/.env.runtime" ]; then
  sed -i 's/\r$//' "$REMOTE_ROOT/.env.runtime"
  set -a
  # shellcheck disable=SC1091
  source "$REMOTE_ROOT/.env.runtime"
  set +a
fi

if [ -z "${HF_TOKEN:-}" ]; then
  echo "[ERROR] HF_TOKEN is not set in $REMOTE_ROOT/.env.runtime"
  exit 1
fi

echo "[REMOTE] Python toolchain"
python3 --version
uv --version

if [ ! -d "$REMOTE_ROOT/.venv" ]; then
  uv venv "$REMOTE_ROOT/.venv" --python python3
fi

# shellcheck disable=SC1091
source "$REMOTE_ROOT/.venv/bin/activate"
export KAGGLE_CONFIG_DIR="/home/zeus/.kaggle"

echo "[REMOTE] Clearing stale bytecode after code upload"
find "$REMOTE_ROOT/model" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

echo "[REMOTE] Installing lean training dependencies"
uv pip install --upgrade pip setuptools wheel
uv pip install "torch>=2.6" torchvision --index-url https://download.pytorch.org/whl/cu126
uv pip install timm transformers scikit-learn pyyaml pillow kaggle huggingface_hub numpy

echo "[REMOTE] CUDA preflight"
python - <<'PY'
import subprocess
import torch

print("torch", torch.__version__, flush=True)
print("cuda_available", torch.cuda.is_available(), flush=True)
if not torch.cuda.is_available():
    raise SystemExit("CUDA is not available; refusing to launch training.")
print("device_count", torch.cuda.device_count(), flush=True)
print("device_name", torch.cuda.get_device_name(0), flush=True)
subprocess.run(["nvidia-smi"], check=False)
PY

echo "[REMOTE] Preparing ORCHID dataset"
mkdir -p "$DATA_ROOT"
if [ ! -d "$DATA_ROOT/ORCHID_train" ] || [ ! -d "$DATA_ROOT/ORCHID_val" ] || [ ! -d "$DATA_ROOT/ORCHID_test" ]; then
  kaggle datasets download -d nazmulxdxd/orchid-oscc-classification -p "$DATA_ROOT" --unzip
else
  echo "[REMOTE] ORCHID dataset already present at $DATA_ROOT"
fi

export ORALPATH_ORCHID_ROOT="$DATA_ROOT"
export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"
export TRANSFORMERS_CACHE="${TRANSFORMERS_CACHE:-$HF_HOME/transformers}"

echo "[REMOTE] Rebuilding case-disjoint split from downloaded ORCHID"
python scripts/build_lightning_case_disjoint_split.py

echo "[REMOTE] Dataset dry run"
python model/training/stage2_grading/train.py \
  --config "$CONFIG_PATH" \
  --dry-run

if [ "$SKIP_SMOKE" != "1" ]; then
  echo "[REMOTE] One-batch GPU smoke run"
  python model/training/stage2_grading/train.py \
    --config "$CONFIG_PATH" \
    --max-batches 1 \
    --max-epochs 1
fi

if [ "$SKIP_LAUNCH" = "1" ]; then
  echo "[REMOTE] Prepare-only mode complete; full training not launched."
  exit 0
fi

cat > "$REMOTE_ROOT/run_stage2_training.sh" <<EOS
#!/usr/bin/env bash
set -euo pipefail
cd "$REMOTE_ROOT"
set -a
source "$REMOTE_ROOT/.env.runtime"
set +a
source "$REMOTE_ROOT/.venv/bin/activate"
export ORALPATH_ORCHID_ROOT="$DATA_ROOT"
export KAGGLE_CONFIG_DIR="/home/zeus/.kaggle"
export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"
export TRANSFORMERS_CACHE="${TRANSFORMERS_CACHE:-$HF_HOME/transformers}"
python model/training/stage2_grading/train.py \
  --config "$CONFIG_PATH"
EOS
chmod +x "$REMOTE_ROOT/run_stage2_training.sh"

if [ -f "$RUN_ROOT/train.pid" ] && kill -0 "$(cat "$RUN_ROOT/train.pid")" 2>/dev/null; then
  echo "[REMOTE] Training is already running with PID $(cat "$RUN_ROOT/train.pid")"
else
  echo "[REMOTE] Launching full Stage 2 training under nohup"
  nohup "$REMOTE_ROOT/run_stage2_training.sh" > "$RUN_ROOT/train.log" 2>&1 &
  echo $! > "$RUN_ROOT/train.pid"
  echo "[REMOTE] Training PID $(cat "$RUN_ROOT/train.pid")"
  echo "[REMOTE] Log: $RUN_ROOT/train.log"
fi
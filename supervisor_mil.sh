#!/usr/bin/env bash
# OralPath — Production MIL training supervisor (CPU-only, multi-day, resumable).
#
# This script walks the 5 phases of the multi-source pipeline:
#   1. Download datasets (idempotent per source)
#   2. Write unified cases_manifest.json
#   3. Build source-stratified case-disjoint split CSV
#   4. Extract per-case UNI embeddings  (CPU, resume via --resume)
#   5. Train AttentionTopK MIL via 5-fold StratifiedGroupKFold CV
#
# Each phase writes a sentinel file ($RUN/.phase_<name>.done) when it succeeds.
# On Studio restart (after the 4-hour auto-shutdown), the supervisor picks up
# at the first incomplete phase. Embedding extraction resumes per-case via
# the existence of `<source>__<case_id>.pt` files; training resumes per-fold
# via `fold_<i>_last.pt` checkpoint state.
#
# Killing this supervisor and re-running it is always safe: phases are
# idempotent. It is launched by ~/.lightning_studio/on_start.sh under nohup.
#
# Logs are streamed to $RUN/supervisor.log.
set -uo pipefail

ROOT=/home/zeus/oralpath
DATA=/home/zeus/oralpath_data
RUN=/home/zeus/oralpath_runs/mil_prod
CONFIG="$ROOT/model/training/mil/config.lightning_mil_production.yaml"
PIDFILE="$RUN/supervisor.pid"
DONETEST="$RUN/.phase_training.done"

mkdir -p "$RUN" "$RUN/folds" "$RUN/embs" "$DATA/patch_cache"

log() { echo "[$(date -u +%FT%TZ) supervisor] $*"; }

# Guard: do not run two supervisors at once.
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  log "another supervisor already running (pid $(cat "$PIDFILE")); exit"
  exit 0
fi
echo $$ > "$PIDFILE"
trap 'rm -f "$PIDFILE"' EXIT

cd "$ROOT"

# Activate the existing venv if present, else create one.
if [ ! -d "$ROOT/.venv" ]; then
  log "creating venv"
  python3 -m venv "$ROOT/.venv"
fi
# shellcheck disable=SC1091
source "$ROOT/.venv/bin/activate"

# Install missing python deps (idempotent).
if ! python -c "import openslide, cv2, sklearn, yaml, tqdm" 2>/dev/null; then
  log "installing missing pip deps (cpu)"
  pip install --quiet --upgrade pip
  pip install --quiet opencv-python tqdm scikit-learn pyyaml pillow huggingface_hub numpy requests openslide-python
fi

# Source HF token + export env.
if [ -f "$ROOT/.env.runtime" ]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env.runtime"
  set +a
fi

export ORALPATH_DATA_ROOT="$DATA"
export KAGGLE_CONFIG_DIR=/home/zeus/.kaggle
export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"
export TRANSFORMERS_CACHE="${TRANSFORMERS_CACHE:-$HF_HOME/transformers}"

# Best-effort system OpenSlide install (passwordless sudo on Lightning).
if ! python -c "import openslide" 2>/dev/null; then
  log " installing system openslide-tools via sudo apt-get"
  sudo apt-get update -y >/dev/null 2>&1 || true
  sudo apt-get install -y openslide-tools >/dev/null 2>&1 || true
fi

log "supervisor start (state: download=$(test -f $RUN/.phase_download.done && echo done || echo todo), "
log "  manifest=$(test -f $RUN/.phase_manifest.done && echo done || echo todo), "
log "  split=$(test -f $RUN/.phase_split.done && echo done || echo todo), "
log "  embeddings=$(test -f $RUN/.phase_embeddings.done && echo done || echo todo), "
log "  training=$(test -f $RUN/.phase_training.done && echo done || echo todo))"

# ----- Phase 1: download all sources (idempotent per source) ----------------
if [ ! -f "$RUN/.phase_download.done" ]; then
  log "Phase 1: download datasets"
  if python -m model.data.datasets.orchestrator download --data_root "$DATA" 2>&1; then
    touch "$RUN/.phase_download.done"
    log "Phase 1 complete"
  else
    log "Phase 1 FAILED — will retry on next supervisor run"
    exit 1
  fi
fi

# ----- Phase 2: manifest ---------------------------------------------------
if [ ! -f "$RUN/.phase_manifest.done" ]; then
  log "Phase 2: write cases_manifest.json"
  if python -m model.data.datasets.orchestrator manifest \
        --data_root "$DATA" --out "$RUN/cases_manifest.json" 2>&1; then
    touch "$RUN/.phase_manifest.done"
    log "Phase 2 complete"
  else
    log "Phase 2 FAILED"
    exit 1
  fi
fi

# ----- Phase 3: split CSV --------------------------------------------------
if [ ! -f "$RUN/.phase_split.done" ]; then
  log "Phase 3: build multi-source split CSV"
  if python -m model.data.qa.multi_source_split_builder \
        --manifest "$RUN/cases_manifest.json" \
        --out "$ROOT/model/data/qa/artifacts/multi_source_case_disjoint_split.csv" \
        --ratios 0.70 0.15 0.15 2>&1; then
    touch "$RUN/.phase_split.done"
    log "Phase 3 complete"
  else
    log "Phase 3 FAILED"
    exit 1
  fi
fi

# ----- Phase 4: per-case UNI embeddings (longest on CPU) -------------------
if [ ! -f "$RUN/.phase_embeddings.done" ]; then
  log "Phase 4: extract per-case UNI embeddings (CPU, --resume)"
  if python model/training/mil/extract_embeddings.py \
        --manifest "$RUN/cases_manifest.json" \
        --output_dir "$RUN/embs" \
        --patch_cache_dir "$DATA/patch_cache" \
        --backbone uni \
        --batch_size 8 --device cpu --stain_norm reinhard --resume 2>&1; then
    touch "$RUN/.phase_embeddings.done"
    log "Phase 4 complete"
  else
    log "Phase 4 FAILED — will resume on next run (--resume skips done cases)"
    exit 1
  fi
fi

# ----- Phase 5: training ------------------------------------------------
if [ ! -f "$RUN/.phase_training.done" ]; then
  log "Phase 5: MIL v2 production training (5-fold CV, CPU)"
  if python model/training/mil/train_mil_v2.py \
        --config "$CONFIG" \
        --resume-state-root "$RUN/folds" 2>&1; then
    touch "$RUN/.phase_training.done"
    log "Phase 5 complete  ->  $RUN/report.json exists=$([ -f "$RUN/report.json" ] && echo yes || echo no)"
  else
    log "Phase 5 FAILED — per-fold state at $RUN/folds/fold_*_last.pt supports resume"
    exit 1
  fi
fi

log "supervisor finished (all phases reported done)"
log "Run status:"
test -f "$DONETEST" && echo "TRAINING_COMPLETE" || echo "INCOMPLETE — restart required"
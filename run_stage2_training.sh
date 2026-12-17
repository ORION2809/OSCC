#!/usr/bin/env bash
set -euo pipefail
cd "/home/zeus/oralpath"
set -a
source "/home/zeus/oralpath/.env.runtime"
set +a
source "/home/zeus/oralpath/.venv/bin/activate"
export ORALPATH_ORCHID_ROOT="/home/zeus/oralpath_data/orchid"
export KAGGLE_CONFIG_DIR="/home/zeus/.kaggle"
export HF_HOME="/teamspace/studios/this_studio/.cache/huggingface"
export TRANSFORMERS_CACHE="/teamspace/studios/this_studio/.cache/huggingface/transformers"
python model/training/stage2_grading/train.py   --config "model/training/stage2_grading/config.lightning_case_disjoint.yaml"

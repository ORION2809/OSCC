#!/bin/bash
set -e

cd /home/zeus/oralpath
set -a && source .env.runtime && set +a
source .venv/bin/activate

EXTRACTION_PID_FILE=/home/zeus/oralpath_runs/stage2_run_d/logs/extract.pid
if [ -f "$EXTRACTION_PID_FILE" ]; then
    EXTRACT_PID=$(cat "$EXTRACTION_PID_FILE")
    echo "Waiting for extraction PID $EXTRACT_PID to finish..."
    while kill -0 "$EXTRACT_PID" 2>/dev/null; do
        sleep 30
    done
fi

echo "Extraction done. Starting MIL training on CPU."

python model/training/mil/train_mil.py     --embedding_dir /home/zeus/oralpath_runs/stage2_run_d/embs     --split_csv /home/zeus/oralpath/model/data/qa/artifacts/orchid_case_disjoint_split.csv     --output_dir /home/zeus/oralpath_runs/stage2_run_d/mil_train     --num_classes 3     --L 1024     --D 128     --top_k 70     --dropout 0.3     --label_map wd:0 md:1 pd:2     --allowed_labels wd md pd     --class_weights 1.0 1.0 5.0     --focal_gamma 2.5     --lr 5e-5     --weight_decay 1e-4     --epochs 50     --batch_size 1     --device cpu     > /home/zeus/oralpath_runs/stage2_run_d/logs/train.log 2>&1

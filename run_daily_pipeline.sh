#!/bin/bash

cd /Users/fridaaakre/DBA26/oslo-bysykkel || exit 1

echo "Pipeline started at $(date)"

/opt/anaconda3/bin/python src/run_pipeline.py

echo "Pipeline finished at $(date)"
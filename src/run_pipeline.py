import subprocess
import sys

commands = [
    [sys.executable, "src/download_bysykkel_data.py"],
    [sys.executable, "-m", "jupyter", "nbconvert", "--execute", "--to", "notebook", "--inplace", "notebooks/data_understanding.ipynb"],
    [sys.executable, "-m", "jupyter", "nbconvert", "--execute", "--to", "notebook", "--inplace", "notebooks/feature_engineering.ipynb"],
    [sys.executable, "-m", "jupyter", "nbconvert", "--execute", "--to", "notebook", "--inplace", "notebooks/baseline_models.ipynb"],
    [sys.executable, "-m", "jupyter", "nbconvert", "--execute", "--to", "notebook", "--inplace", "notebooks/prediction_model.ipynb"],
    [sys.executable, "-m", "jupyter", "nbconvert", "--execute", "--to", "notebook", "--inplace", "notebooks/business_evaluation.ipynb"],
]

step_names = [
    "Download latest datasets",
    "Run data understanding notebook",
    "Run feature engineering notebook",
    "Run baseline models notebook",
    "Run prediction model notebook",
    "Run business evaluation notebook",
]

for i, cmd in enumerate(commands):
    print(f"Step {i+1}: {step_names[i]}...")
    subprocess.run(cmd, check=True)

print("Pipeline finished successfully.")
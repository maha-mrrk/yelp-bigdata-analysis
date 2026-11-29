# Lance toute la partie Student 2 dans l'ordre (PowerShell, a la racine du depot)
$ErrorActionPreference = "Stop"
python -m pip install -r requirements.txt
python sql/quality_control.py
python sql/run_queries.py
python ml/train_models.py
python experiments/run_e4_e5.py
python annotation/prepare_ia.py
python ml/build_final_table.py
python viz/generate_visualizations.py
Write-Host "Termine. Reste : annotation (Sheets), notebook Colab, compute_kappa.py, puis relancer build_final_table.py et generate_visualizations.py"

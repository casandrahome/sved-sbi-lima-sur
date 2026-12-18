import numpy as np
import pandas as pd
from src.risk_scoring.cariogenic_score import compute_cariogenic_risk, summarize_risk_validation
from src.ingestion.loader import load_raw_workbook


def test_theoretical_extremes_and_table4_cases():
    cases = pd.DataFrame([
        # Mínimo teórico: -1.10
        {"ceod_t0": 0, "dosis_fluor_barniz_D1206": 2, "estrato_cobertura_eess": "Alta (>=50%)", "edad_meses": 6},
        # Caso B frontera Bajo/Medio: +1.86
        {"ceod_t0": 0, "dosis_fluor_barniz_D1206": 1, "estrato_cobertura_eess": "Baja (<50%)", "edad_meses": 24},
        # Caso C Alerta 2da dosis: +3.13
        {"ceod_t0": 2, "dosis_fluor_barniz_D1206": 1, "estrato_cobertura_eess": "Baja (<50%)", "edad_meses": 42},
        # Caso D Frontera Medio/Alto: +4.29
        {"ceod_t0": 4, "dosis_fluor_barniz_D1206": 0, "estrato_cobertura_eess": "Alta (>=50%)", "edad_meses": 60},
        # Caso E Prioridad crítica: +6.59
        {"ceod_t0": 6, "dosis_fluor_barniz_D1206": 0, "estrato_cobertura_eess": "Baja (<50%)", "edad_meses": 60},
        # Máximo teórico: +14.50
        {"ceod_t0": 20, "dosis_fluor_barniz_D1206": 0, "estrato_cobertura_eess": "Baja (<50%)", "edad_meses": 83},
    ])
    res = compute_cariogenic_risk(cases)
    expected_scores = [-1.10, 1.86, 3.13, 4.29, 6.59, 14.50]
    expected_cats = ["Bajo", "Bajo", "Medio", "Medio", "Alto", "Alto"]

    np.testing.assert_allclose(res["s_riesgo"].values, expected_scores, atol=0.01)
    assert list(res["categoria"]) == expected_cats


def test_full_dataset_100_percent_concordance():
    df_base, _, _ = load_raw_workbook()
    summary = summarize_risk_validation(df_base)
    assert summary["algorithmic_concordance_pct"] == 100.0
    assert summary["category_counts"] == {"Bajo": 13481, "Medio": 13126, "Alto": 18393}
    assert summary["theoretical_domain"]["min"] == -1.1
    assert summary["theoretical_domain"]["max"] == 14.5

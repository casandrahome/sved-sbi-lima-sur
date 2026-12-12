from typing import Dict, Any
import numpy as np
import pandas as pd
from sklearn.metrics import (
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)
from src.risk_scoring.cariogenic_score import compute_cariogenic_risk


def compare_deterministic_score_vs_ml(ml_output: Dict[str, Any]) -> pd.DataFrame:
    """
    Compara en el mismo conjunto de prueba (test_df) el desempeño del Puntaje Compuesto
    determinístico S_riesgo (continuo y corte >= 4.3) frente a los modelos supervisados
    de Machine Learning para predecir progresión longitudinal de caries (Delta_ceod > 0).
    """
    test_df = ml_output["test_df"]
    y_true = test_df["progresion_caries"].values

    risk_df = compute_cariogenic_risk(test_df)
    s_score = risk_df["s_riesgo"].values
    s_pred_high = (s_score >= 4.3).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_true, s_pred_high).ravel()
    rows = [
        {
            "enfoque": "Índice Determinístico (S_riesgo >= 4.3)",
            "escenario": "Regla lineal fija (t0 + D1206 + EESS + edad)",
            "auc_roc": round(float(roc_auc_score(y_true, s_score)), 4),
            "accuracy": round(float(accuracy_score(y_true, s_pred_high)), 4),
            "precision_ppv": round(float(precision_score(y_true, s_pred_high, zero_division=0)), 4),
            "sensibilidad_recall": round(float(recall_score(y_true, s_pred_high, zero_division=0)), 4),
            "especificidad": round(float(tn / (tn + fp)), 4),
            "f1_score": round(float(f1_score(y_true, s_pred_high, zero_division=0)), 4),
            "brier_score": np.nan,
        }
    ]

    for scen_key, scen_data in ml_output["scenarios"].items():
        scen_label = "Escenario A: Solo basal t0" if "escenario_A" in scen_key else "Escenario B: Basal t0 + Preventivo"
        for model_name, m in scen_data["models"].items():
            rows.append({
                "enfoque": f"ML Supervisado ({model_name})",
                "escenario": scen_label,
                "auc_roc": m["auc_roc"],
                "accuracy": m["accuracy"],
                "precision_ppv": m["precision_ppv"],
                "sensibilidad_recall": m["recall_sensitivity"],
                "especificidad": m["specificity"],
                "f1_score": m["f1_score"],
                "brier_score": m["brier_score"],
            })

    return pd.DataFrame(rows)

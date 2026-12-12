from typing import Dict, Any
import numpy as np
import pandas as pd


def classify_clinical_followup_alerts(
    df: pd.DataFrame,
    min_interval_months: int = 1,
    max_interval_months: int = 6,
) -> pd.DataFrame:
    """
    Genera alertas operativas de seguimiento clínico de segunda dosis, diferenciadas
    de la contabilización administrativa de Ficha 10:
      - 0 dosis -> 'SIN APLICACION: Captacion urgente'
      - 1 dosis -> 'ALERTA: 2da dosis pendiente' (si existen fechas de dosis 1 y corte,
                   evalúa la ventana clínica configurable de 1 a 6 meses)
      - >= 2 dosis -> 'COMPLETO (2 dosis)'
    """
    if not (1 <= min_interval_months <= max_interval_months <= 12):
        raise ValueError("Ventana clínica de seguimiento inválida.")

    out = pd.DataFrame(index=df.index)
    dosis = df["dosis_fluor_barniz_D1206"].astype(int)

    out["estado_alerta_clinica"] = np.select(
        [dosis == 0, dosis == 1, dosis >= 2],
        [
            "SIN APLICACION: Captacion urgente",
            "ALERTA: 2da dosis pendiente",
            "COMPLETO (2 dosis)",
        ],
        default="SIN APLICACION: Captacion urgente",
    )

    if {"fecha_dosis_1", "fecha_corte_seguimiento"}.issubset(df.columns):
        f1 = pd.to_datetime(df["fecha_dosis_1"], errors="coerce")
        fc = pd.to_datetime(df["fecha_corte_seguimiento"], errors="coerce")
        meses_transcurridos = (fc - f1).dt.days / 30.4375
        out["meses_desde_dosis_1"] = meses_transcurridos.round(1)
        out["en_ventana_segunda_dosis"] = np.where(
            dosis == 1,
            meses_transcurridos.between(min_interval_months, max_interval_months),
            False,
        )
        out["vencido_plazo_maximo"] = np.where(
            dosis == 1,
            meses_transcurridos > max_interval_months,
            False,
        )
    else:
        out["meses_desde_dosis_1"] = np.nan
        out["en_ventana_segunda_dosis"] = np.nan
        out["vencido_plazo_maximo"] = np.nan

    return out


def summarize_alerts(df: pd.DataFrame) -> Dict[str, Any]:
    alerts_df = classify_clinical_followup_alerts(df)
    counts = alerts_df["estado_alerta_clinica"].value_counts().to_dict()
    pcts = (alerts_df["estado_alerta_clinica"].value_counts(normalize=True) * 100.0).round(2).to_dict()
    return {
        "counts": {k: int(v) for k, v in counts.items()},
        "percentages": pcts,
        "has_exact_application_dates": bool({"fecha_dosis_1", "fecha_corte_seguimiento"}.issubset(df.columns)),
        "clinical_note": (
            "Las alertas operativas miden oportunidad de recaptación nominal (ventana 1–6 meses "
            "sujeta a validación de la odontóloga responsable) y son independientes del cierre anual Ficha 10."
        ),
    }

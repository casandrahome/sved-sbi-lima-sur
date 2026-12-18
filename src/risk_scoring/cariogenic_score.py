from typing import Dict, Any
import numpy as np
import pandas as pd


def compute_cariogenic_risk(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula el Puntaje Compuesto de Riesgo Cariogénico (S_riesgo) según fórmula exacta:
      S_riesgo(i) = 0.55 * ceod_t0(i) + w_fluor(i) + w_EESS(i) + 0.70 * [(edad_meses(i) - 6) / 77]

    Ponderaciones:
      - w_fluor: 0 dosis -> +2.00 | 1 dosis -> +0.90 | >=2 dosis -> -0.70
      - w_EESS: Alta (>=50%) -> -0.40 | Baja (<50%) -> +0.80

    Clasificación determinística:
      - Bajo:  S_riesgo < 2.0
      - Medio: 2.0 <= S_riesgo < 4.3
      - Alto:  S_riesgo >= 4.3
    """
    required_cols = {"ceod_t0", "dosis_fluor_barniz_D1206", "estrato_cobertura_eess", "edad_meses"}
    missing = required_cols - set(df.columns)
    if missing:
        raise KeyError(f"Columnas faltantes para calcular S_riesgo: {missing}")

    ceod_t0 = df["ceod_t0"].astype(float)
    dosis = df["dosis_fluor_barniz_D1206"].astype(int)
    estrato = df["estrato_cobertura_eess"].astype(str)
    edad = df["edad_meses"].astype(float)

    comp_ceod = 0.55 * ceod_t0
    comp_fluor = np.where(dosis == 0, 2.00, np.where(dosis == 1, 0.90, -0.70))
    comp_eess = np.where(estrato == "Alta (>=50%)", -0.40, 0.80)
    comp_edad = 0.70 * ((edad - 6.0) / 77.0)

    s_riesgo = comp_ceod + comp_fluor + comp_eess + comp_edad
    categoria = np.select(
        [s_riesgo < 2.0, (s_riesgo >= 2.0) & (s_riesgo < 4.3), s_riesgo >= 4.3],
        ["Bajo", "Medio", "Alto"],
        default="Medio",
    )

    return pd.DataFrame(
        {
            "comp_ceod": comp_ceod,
            "comp_fluor": comp_fluor,
            "comp_eess": comp_eess,
            "comp_edad": comp_edad,
            "s_riesgo": s_riesgo,
            "categoria": categoria,
        },
        index=df.index,
    )


def summarize_risk_validation(df: pd.DataFrame) -> Dict[str, Any]:
    """Genera métricas de distribución y concordancia algorítmica de S_riesgo."""
    res = compute_cariogenic_risk(df)
    s = res["s_riesgo"]

    # Dominio teórico completo (ceod_t0 in [0, 20], edad in [6, 83])
    s_min_teorico = 0.55 * 0 - 0.70 - 0.40 + 0.0
    s_max_teorico = 0.55 * 20 + 2.00 + 0.80 + 0.70
    amplitud = s_max_teorico - s_min_teorico

    concordancia_pct = None
    if "riesgo_cariogenico_ml" in df.columns:
        concordancia_pct = float((res["categoria"] == df["riesgo_cariogenico_ml"]).mean() * 100.0)

    counts = res["categoria"].value_counts().to_dict()
    pcts = (res["categoria"].value_counts(normalize=True) * 100.0).round(2).to_dict()

    return {
        "theoretical_domain": {
            "min": round(s_min_teorico, 4),
            "max": round(s_max_teorico, 4),
            "amplitude": round(amplitud, 4),
            "component_shares_pct": {
                "ceod_t0": round((11.00 / amplitud) * 100, 2),
                "fluor_d1206": round((2.70 / amplitud) * 100, 2),
                "estrato_eess": round((1.20 / amplitud) * 100, 2),
                "edad_meses": round((0.70 / amplitud) * 100, 2),
            },
        },
        "empirical_summary": {
            "min": round(float(s.min()), 4),
            "max": round(float(s.max()), 4),
            "mean": round(float(s.mean()), 4),
            "std": round(float(s.std()), 4),
            "median": round(float(s.median()), 4),
        },
        "category_counts": {k: int(v) for k, v in counts.items()},
        "category_percentages": pcts,
        "algorithmic_concordance_pct": concordancia_pct,
        "note": "Índice determinístico de estratificación; no confundir con predicción clínica estocástica.",
    }

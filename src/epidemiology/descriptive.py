from typing import Dict, Any
import numpy as np
import pandas as pd


def compute_ceod_distribution(series: pd.Series) -> Dict[str, float]:
    """Calcula estadísticos paramétricos y no paramétricos completos del índice ceod."""
    q25 = float(series.quantile(0.25))
    q75 = float(series.quantile(0.75))
    return {
        "n": int(len(series)),
        "mean": round(float(series.mean()), 4),
        "sd": round(float(series.std(ddof=1)), 4),
        "median": round(float(series.median()), 4),
        "q25": round(q25, 4),
        "q75": round(q75, 4),
        "iqr": round(q75 - q25, 4),
        "min": int(series.min()),
        "max": int(series.max()),
    }


def compute_descriptive_epidemiology(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Calcula indicadores epidemiológicos descriptivos diferenciando:
      - Prevalencia diagnóstica CIE-10 K02 (cie10_caries_K02 == 1)
      - Experiencia de caries medida por índice ceod > 0
      - Variación intra-cohorte entre t0 y t1
    """
    n_total = len(df)
    prev_k02 = float(df["cie10_caries_K02"].mean() * 100.0)
    prev_ceod_pos = float((df["ceod_t1"] > 0).mean() * 100.0)
    delta_ceod = df["ceod_t1"] - df["ceod_t0"]

    return {
        "simulated_data_warning": "Indicadores calculados sobre base sintética calibrada (N = 45,000 SIS).",
        "population_evaluated": int(n_total),
        "prevalence_cie10_k02_pct": round(prev_k02, 4),
        "prevalence_ceod_t1_gt_0_pct": round(prev_ceod_pos, 4),
        "ceod_t0_stats": compute_ceod_distribution(df["ceod_t0"]),
        "ceod_t1_stats": compute_ceod_distribution(df["ceod_t1"]),
        "delta_ceod_t1_minus_t0_stats": compute_ceod_distribution(delta_ceod),
    }

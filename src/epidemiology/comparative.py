from typing import Dict, Any
import numpy as np
import pandas as pd
from src.epidemiology.descriptive import compute_ceod_distribution


def compute_oe1_fluoride_comparison(df: pd.DataFrame) -> Dict[str, Any]:
    """
    OE1: Compara grupos de adherencia a D1206 (0 dosis, 1 dosis, >=2 dosis)
    calculando medias, medianas, RIC, diferencia absoluta de medias y razón cruda de medias.
    """
    groups_summary = {}
    means_t1 = {}
    for d_val, label in [(0, "0_dosis"), (1, "1_dosis"), (2, "2_o_mas_dosis")]:
        sub = df[df["dosis_fluor_barniz_D1206"] == d_val] if d_val < 2 else df[df["dosis_fluor_barniz_D1206"] >= 2]
        means_t1[label] = float(sub["ceod_t1"].mean())
        groups_summary[label] = {
            "n": int(len(sub)),
            "pct_cohort": round(float(len(sub) / len(df) * 100.0), 2),
            "prevalence_k02_pct": round(float(sub["cie10_caries_K02"].mean() * 100.0), 2),
            "ceod_t0": compute_ceod_distribution(sub["ceod_t0"]),
            "ceod_t1": compute_ceod_distribution(sub["ceod_t1"]),
        }

    m0 = means_t1["0_dosis"]
    m1 = means_t1["1_dosis"]
    m2 = means_t1["2_o_mas_dosis"]

    rm_1_vs_0 = m1 / m0
    rm_2_vs_0 = m2 / m0

    return {
        "groups": groups_summary,
        "absolute_mean_differences_ceod_t1": {
            "1_dosis_vs_0_dosis": round(m1 - m0, 4),
            "2_mas_dosis_vs_0_dosis": round(m2 - m0, 4),
            "doc_reference_values": {"1_vs_0": -1.04, "2_mas_vs_0": -1.95},
        },
        "crude_ratio_of_means": {
            "1_dosis_vs_0_dosis": {
                "rm": round(rm_1_vs_0, 4),
                "relative_reduction_pct": round((1.0 - rm_1_vs_0) * 100.0, 2),
            },
            "2_mas_dosis_vs_0_dosis": {
                "rm": round(rm_2_vs_0, 4),
                "relative_reduction_pct": round((1.0 - rm_2_vs_0) * 100.0, 2),
            },
        },
    }


def compute_oe2_institutional_gap(df: pd.DataFrame) -> Dict[str, Any]:
    """
    OE2: Calcula la brecha territorial de prevalencia K02 entre EESS con cobertura >=50%
    y EESS con cobertura <50%, reportando tanto el estrato de referencia (53 vs 54 EESS)
    como el semáforo operativo calculado dinámicamente (52 vs 55 EESS).
    """
    # 1. Según columna estrato_cobertura_eess (53 vs 54 EESS)
    eess_ref = df.groupby("id_eess")["estrato_cobertura_eess"].first()
    prev_ref_alta = float(df[df["estrato_cobertura_eess"] == "Alta (>=50%)"]["cie10_caries_K02"].mean() * 100.0)
    prev_ref_baja = float(df[df["estrato_cobertura_eess"] == "Baja (<50%)"]["cie10_caries_K02"].mean() * 100.0)

    # 2. Según semáforo operativo dinámico por EESS (cobertura D1206 >= 2 >= 50%)
    cov_eess = df.groupby("id_eess")["dosis_fluor_barniz_D1206"].apply(lambda s: float((s >= 2).mean() * 100.0))
    green_ids = set(cov_eess[cov_eess >= 50.0].index)
    red_ids = set(cov_eess[cov_eess < 50.0].index)
    prev_dyn_green = float(df[df["id_eess"].isin(green_ids)]["cie10_caries_K02"].mean() * 100.0)
    prev_dyn_red = float(df[df["id_eess"].isin(red_ids)]["cie10_caries_K02"].mean() * 100.0)

    return {
        "by_catalog_reference_stratum": {
            "eess_high_count": int((eess_ref == "Alta (>=50%)").sum()),
            "eess_low_count": int((eess_ref == "Baja (<50%)").sum()),
            "prevalence_high_pct": round(prev_ref_alta, 2),
            "prevalence_low_pct": round(prev_ref_baja, 2),
            "gap_pp": round(prev_ref_alta - prev_ref_baja, 2),
        },
        "by_dynamic_eess_semaphore": {
            "eess_green_count": int(len(green_ids)),
            "eess_red_count": int(len(red_ids)),
            "prevalence_green_pct": round(prev_dyn_green, 2),
            "prevalence_red_pct": round(prev_dyn_red, 2),
            "gap_pp": round(prev_dyn_green - prev_dyn_red, 2),
        },
        "doc_reference_values": {
            "eess_high_count": 53,
            "eess_low_count": 54,
            "prevalence_high_pct": 53.1,
            "prevalence_low_pct": 78.2,
            "gap_pp": -25.1,
        },
    }

from typing import Dict, Any
import pandas as pd


def compute_oe3_longitudinal_series(df: pd.DataFrame) -> Dict[str, Any]:
    """
    OE3: Evolución longitudinal 2022–2026 conservando una serie homogénea SIS.
    Si existe la columna 'tipo_seguro', filtra explícitamente 'SIS' para evitar
    contaminación de denominadores ante futuras incorporaciones de EsSalud.
    """
    data = df.copy()
    if "tipo_seguro" in data.columns:
        data = data[data["tipo_seguro"] == "SIS"].copy()

    rows = []
    for yr in sorted(data["anio_atencion"].unique()):
        sub = data[data["anio_atencion"] == yr]
        rows.append({
            "anio": int(yr),
            "n_registros": int(len(sub)),
            "cobertura_d1206_ge1_pct": round(float((sub["dosis_fluor_barniz_D1206"] >= 1).mean() * 100.0), 2),
            "cobertura_d1206_ge2_pct": round(float((sub["dosis_fluor_barniz_D1206"] >= 2).mean() * 100.0), 2),
            "avance_ficha10_pct": round(float((sub["cumplimiento_ficha10"] == "CUMPLE").mean() * 100.0), 2),
            "prevalencia_k02_pct": round(float(sub["cie10_caries_K02"].mean() * 100.0), 2),
            "ceod_t1_medio": round(float(sub["ceod_t1"].mean()), 4),
            "ceod_t1_mediana": round(float(sub["ceod_t1"].median()), 2),
            "riesgo_alto_pct": round(float((sub["riesgo_cariogenico_ml"] == "Alto").mean() * 100.0), 2),
        })

    ts_df = pd.DataFrame(rows)
    r22 = ts_df[ts_df["anio"] == 2022].iloc[0]
    r26 = ts_df[ts_df["anio"] == 2026].iloc[0]

    return {
        "cohort_composition": "100% SIS homogéneo (serie longitudinal simulada 2022–2026)",
        "annual_series": rows,
        "net_variation_2026_minus_2022": {
            "cobertura_ge1_dosis_pp": round(float(r26["cobertura_d1206_ge1_pct"] - r22["cobertura_d1206_ge1_pct"]), 2),
            "cobertura_ge2_dosis_pp": round(float(r26["cobertura_d1206_ge2_pct"] - r22["cobertura_d1206_ge2_pct"]), 2),
            "prevalencia_k02_pp": round(float(r26["prevalencia_k02_pct"] - r22["prevalencia_k02_pct"]), 2),
            "ceod_t1_medio_dientes": round(float(r26["ceod_t1_medio"] - r22["ceod_t1_medio"]), 4),
        },
        "doc_reference_values": {
            "cobertura_2022_to_2026": "32.4% a 74.8% (+42.4 pp)",
            "prevalencia_2022_to_2026": "82.1% a 55.4% (-26.7 pp)",
            "ceod_2022_to_2026": "4.85 a 2.64 (-2.21 dientes)",
        },
    }

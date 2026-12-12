from typing import Dict, Any
import numpy as np
import pandas as pd


def get_expected_achievement_pct(eoc_per_dentist: float) -> float:
    """
    Determina el Logro Esperado (%) oficial de la Ficha Técnica N.° 10 (MINSA 2026)
    según la carga anual de Evaluaciones Orales Completas (EOC) por odontólogo:
      - < 100 EOC:      50 %
      - 100 a 199 EOC:  40 %
      - 200 a 299 EOC:  30 %
      - 300 a 399 EOC:  25 %
      - >= 400 EOC:     20 %
    """
    if eoc_per_dentist < 100:
        return 50.0
    if eoc_per_dentist < 200:
        return 40.0
    if eoc_per_dentist < 300:
        return 30.0
    if eoc_per_dentist < 400:
        return 25.0
    return 20.0


def compute_formula_1b_compliance(achieved_pct: float, expected_pct: float, threshold_pct: float = 10.0) -> float:
    """
    Fórmula 1B (Ficha Técnica N.° 10 - MINSA 2026):
      Cumplimiento (%) = [(Logro alcanzado - Valor umbral) / (Logro esperado - Valor umbral)] * 100
    """
    denom = expected_pct - threshold_pct
    if denom <= 0:
        raise ValueError("El logro esperado debe ser estrictamente mayor al valor umbral (10%).")
    return ((achieved_pct - threshold_pct) / denom) * 100.0


def evaluate_ficha10_and_coverage_indicators(
    df: pd.DataFrame,
    df_cat: pd.DataFrame | None = None,
    dentists_per_eess: int = 1,
) -> Dict[str, Any]:
    """
    Diferencia obligatoriamente los cuatro indicadores solicitados:
      1. Avance Ficha 10 (Fórmula 1A): paquete preventivo completo / denominador EOC.
      2. Cumplimiento de Meta Institucional (Fórmula 1B): escala según carga EOC por odontólogo.
      3. Cobertura de aplicación de Flúor Barniz D1206 (>= 1 dosis).
      4. Cobertura de esquema completo de Flúor Barniz (>= 2 dosis) y semáforo operativo EESS (>=50%).

    Nota metodológica:
      - Conserva serie homogénea SIS si existe 'tipo_seguro'.
      - Evalúa tanto la regla operacional del Excel (>=2 de D1330, D1310, D1206, D1110)
        como la regla estricta Grupo 2 que exige sellantes D1351 > 0 cuando está indicado.
      - Mientras no se cargue la tabla oficial REUNIS/INEI de población asignada y dotación
        de odontólogos por EESS, utiliza los registros EOC evaluados (o peso_eoc del catálogo)
        como denominador operativo documentado.
    """
    data = df.copy()
    if "tipo_seguro" in data.columns:
        data = data[data["tipo_seguro"] == "SIS"].copy()

    # Elegibilidad etaria Ficha 10: 6 a 83 meses y D0150 == 1
    eligible = data[(data["edad_meses"].between(6, 83)) & (data["atencion_D0150"] == 1)].copy()
    n_denom = int(len(eligible))

    # Regla 1: Paquete base de 4 procedimientos >= 2 entregas
    pkg_4_ok = (
        (eligible["higiene_oral_D1330"] >= 2)
        & (eligible["asesoria_nut_D1310"] >= 2)
        & (eligible["dosis_fluor_barniz_D1206"] >= 2)
        & (eligible["profilaxis_D1110"] >= 2)
    )
    # Regla 2: Estricto Grupo 2 exige además sellantes_D1351 >= 1 (si se asume indicación clínica)
    pkg_strict_g2_ok = pkg_4_ok & ((eligible["edad_meses"] < 24) | (eligible["sellantes_D1351"] >= 1))

    n_num_excel_rule = int(pkg_4_ok.sum())
    n_num_strict_g2 = int(pkg_strict_g2_ok.sum())

    avance_1a_pct = (n_num_excel_rule / n_denom) * 100.0 if n_denom > 0 else 0.0
    avance_1a_strict_g2_pct = (n_num_strict_g2 / n_denom) * 100.0 if n_denom > 0 else 0.0

    # Indicadores específicos de Flúor Barniz D1206 (separados de Ficha 10)
    cov_d1206_ge1_pct = float((eligible["dosis_fluor_barniz_D1206"] >= 1).mean() * 100.0)
    cov_d1206_ge2_pct = float((eligible["dosis_fluor_barniz_D1206"] >= 2).mean() * 100.0)

    # Cálculo por EESS (Fórmula 1A, Fórmula 1B y Semáforo operativo >= 50%)
    eess_grp = eligible.groupby(["id_eess", "cod_renipress", "ris", "distrito", "establecimiento", "categoria_eess"], as_index=False).agg(
        denominador_eoc=("id_registro", "count"),
        numerador_f10_base=("dosis_fluor_barniz_D1206", lambda s: int(pkg_4_ok.loc[s.index].sum())),
        numerador_f10_estricto_g2=("dosis_fluor_barniz_D1206", lambda s: int(pkg_strict_g2_ok.loc[s.index].sum())),
        n_d1206_ge1=("dosis_fluor_barniz_D1206", lambda s: int((s >= 1).sum())),
        n_d1206_ge2=("dosis_fluor_barniz_D1206", lambda s: int((s >= 2).sum())),
        prevalencia_k02_pct=("cie10_caries_K02", lambda s: round(float(s.mean() * 100.0), 2)),
    )

    eess_grp["avance_ficha10_1a_pct"] = (eess_grp["numerador_f10_base"] / eess_grp["denominador_eoc"]) * 100.0
    eess_grp["cobertura_d1206_ge1_pct"] = (eess_grp["n_d1206_ge1"] / eess_grp["denominador_eoc"]) * 100.0
    eess_grp["cobertura_d1206_ge2_pct"] = (eess_grp["n_d1206_ge2"] / eess_grp["denominador_eoc"]) * 100.0

    # Carga EOC por odontólogo (aplicando piso normativo 50 EOC en evaluación)
    eess_grp["eoc_por_odontologo_est"] = np.maximum(eess_grp["denominador_eoc"] / max(dentists_per_eess, 1), 50.0)
    eess_grp["logro_esperado_f10_pct"] = eess_grp["eoc_por_odontologo_est"].apply(get_expected_achievement_pct)
    eess_grp["cumplimiento_meta_1b_pct"] = eess_grp.apply(
        lambda r: round(compute_formula_1b_compliance(r["avance_ficha10_1a_pct"], r["logro_esperado_f10_pct"], 10.0), 2),
        axis=1,
    )
    eess_grp["semaforo_operativo_eess"] = np.where(
        eess_grp["cobertura_d1206_ge2_pct"] >= 50.0,
        "VERDE (>=50%)",
        "ROJO (<50%)",
    )

    # Redondear columnas porcentuales
    for col in ["avance_ficha10_1a_pct", "cobertura_d1206_ge1_pct", "cobertura_d1206_ge2_pct"]:
        eess_grp[col] = eess_grp[col].round(2)

    mean_compliance_1b = float(eess_grp["cumplimiento_meta_1b_pct"].mean())

    return {
        "distinct_indicators_summary": {
            "1_avance_ficha10_formula_1a_pct": round(avance_1a_pct, 2),
            "1b_avance_ficha10_estricto_sellantes_g2_pct": round(avance_1a_strict_g2_pct, 2),
            "2_cumplimiento_meta_institucional_formula_1b_promedio_eess_pct": round(mean_compliance_1b, 2),
            "3_cobertura_fluor_d1206_al_menos_1_dosis_pct": round(cov_d1206_ge1_pct, 2),
            "4_cobertura_fluor_d1206_esquema_completo_ge2_dosis_pct": round(cov_d1206_ge2_pct, 2),
        },
        "eess_semaphore_counts": eess_grp["semaforo_operativo_eess"].value_counts().to_dict(),
        "eess_table": eess_grp,
        "normative_caveats": [
            "Serie homogénea SIS (2022–2026); no mezcla población EsSalud.",
            "Fórmula 1A (Avance) y Fórmula 1B (Cumplimiento de meta según tramos EOC/odontólogo) se reportan por separado.",
            "Para cálculo oficial REUNIS/INEI se requiere incorporar población infantil asignada 2024 y dotación exacta de cirujanos dentistas por EESS.",
        ],
    }

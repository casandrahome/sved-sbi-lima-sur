from typing import Dict, Any
import numpy as np
import pandas as pd


def compute_ficha10_official_denominator(
    poblacion_asignada_6m_6a: float,
    odontologos_ups_3033: int = 1,
    precondition_share: float = 0.30,
    min_eoc_per_dentist: int = 50,
    max_eoc_per_dentist_cap: int = 225,
) -> Dict[str, float]:
    """
    Calcula el denominador oficial de la Ficha Técnica N.° 10 (MINSA 2026) a partir de
    la población infantil asignada (6m a 6a) según REUNIS/INEI y la dotación de cirujanos
    dentistas (UPS 3033-):
      - Base normativa: 30 % de la población asignada (6m–6a).
      - Piso mínimo: 50 evaluaciones (EOC) por odontólogo cuando el cálculo es menor.
      - Tope máximo: 225 evaluaciones (EOC) por odontólogo cuando el cálculo supera 225.
    """
    n_dent = max(int(odontologos_ups_3033), 1)
    raw_30_pct = float(poblacion_asignada_6m_6a) * float(precondition_share)
    eoc_per_dentist_raw = raw_30_pct / n_dent
    eoc_per_dentist_bounded = float(np.clip(eoc_per_dentist_raw, min_eoc_per_dentist, max_eoc_per_dentist_cap))
    denominador_oficial = eoc_per_dentist_bounded * n_dent
    return {
        "poblacion_asignada_6m_6a": float(poblacion_asignada_6m_6a),
        "odontologos_ups_3033": int(n_dent),
        "eoc_30pct_bruto": round(raw_30_pct, 2),
        "eoc_por_odontologo_normado": round(eoc_per_dentist_bounded, 2),
        "denominador_oficial_eoc": round(denominador_oficial, 2),
    }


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
    assigned_pop_6m_6a_per_eess: float | None = None,
    reunis_params_df: pd.DataFrame | None = None,
    threshold_pct: float = 10.0,
) -> Dict[str, Any]:
    """
    Diferencia obligatoriamente los indicadores normativos y operativos:
      1A (Principal). Avance Ficha 10 (Fórmula 1A - Regla base universal): paquete preventivo
          de 4 procedimientos universales (D1330, D1310, D1206, D1110 >= 2) / denominador EOC.
      1A (Desagregado Grupo 02). Avance Ficha 10 estricto con sellantes (D1351 >= 1 en 24–83m).
      1B. Cumplimiento de Meta Institucional (Fórmula 1B) parametrizada por población asignada
          REUNIS/INEI (6m–6a, 30%, piso 50 / tope 225 EOC) y odontólogos (UPS 3033-).
      3. Cobertura de aplicación de Flúor Barniz D1206 (>= 1 dosis).
      4. Cobertura de esquema completo de Flúor Barniz (>= 2 dosis), diferenciando Estrato Basal
         de Referencia (53 Alta / 54 Baja) frente a Semáforo Operativo Simulado (52 Verde / 55 Rojo).
    """
    data = df.copy()
    if "tipo_seguro" in data.columns:
        data = data[data["tipo_seguro"] == "SIS"].copy()

    eligible = data[(data["edad_meses"].between(6, 83)) & (data["atencion_D0150"] == 1)].copy()
    n_denom_eoc_registros = int(len(eligible))

    # Regla base principal: paquete universal de 4 procedimientos >= 2 entregas
    pkg_4_ok = (
        (eligible["higiene_oral_D1330"] >= 2)
        & (eligible["asesoria_nut_D1310"] >= 2)
        & (eligible["dosis_fluor_barniz_D1206"] >= 2)
        & (eligible["profilaxis_D1110"] >= 2)
    )
    # Regla desagregada Grupo 02: exige además sellantes_D1351 >= 1 (necesidad clínica Ficha 10)
    pkg_strict_g2_ok = pkg_4_ok & ((eligible["edad_meses"] < 24) | (eligible["sellantes_D1351"] >= 1))

    eligible["_pkg_4_ok"] = pkg_4_ok.astype(int)
    eligible["_pkg_strict_g2_ok"] = pkg_strict_g2_ok.astype(int)

    n_num_excel_rule = int(pkg_4_ok.sum())
    n_num_strict_g2 = int(pkg_strict_g2_ok.sum())

    avance_1a_pct = (n_num_excel_rule / n_denom_eoc_registros) * 100.0 if n_denom_eoc_registros > 0 else 0.0
    avance_1a_strict_g2_pct = (n_num_strict_g2 / n_denom_eoc_registros) * 100.0 if n_denom_eoc_registros > 0 else 0.0

    cov_d1206_ge1_pct = float((eligible["dosis_fluor_barniz_D1206"] >= 1).mean() * 100.0) if n_denom_eoc_registros > 0 else 0.0
    cov_d1206_ge2_pct = float((eligible["dosis_fluor_barniz_D1206"] >= 2).mean() * 100.0) if n_denom_eoc_registros > 0 else 0.0

    # Agrupación por llave primaria única id_eess
    eess_grp = eligible.groupby(["id_eess"], as_index=False).agg(
        cod_renipress=("cod_renipress", "first"),
        ris=("ris", "first"),
        distrito=("distrito", "first"),
        establecimiento=("establecimiento", "first"),
        categoria_eess=("categoria_eess", "first"),
        estrato_basal_referencia=("estrato_cobertura_eess", "first"),
        eoc_evaluadas_simuladas=("id_registro", "count"),
        numerador_f10_base=("_pkg_4_ok", "sum"),
        numerador_f10_estricto_g2=("_pkg_strict_g2_ok", "sum"),
        n_d1206_ge1=("dosis_fluor_barniz_D1206", lambda s: int((s >= 1).sum())),
        n_d1206_ge2=("dosis_fluor_barniz_D1206", lambda s: int((s >= 2).sum())),
        prevalencia_k02_pct=("cie10_caries_K02", lambda s: round(float(s.mean() * 100.0), 2)),
    )

    # Normalización de RENIPRESS duplicado en bitácora (EESS_017 -> 6006-B) manteniendo id_eess único
    eess_grp["cod_renipress_bitacora"] = eess_grp["cod_renipress"].astype(str)
    eess_grp.loc[eess_grp["id_eess"] == "EESS_017", "cod_renipress_bitacora"] = "6006-B (Bitácora)"

    # Parametrización REUNIS/INEI (población asignada 6m-6a y odontólogos UPS 3033-)
    if reunis_params_df is not None and {"id_eess", "poblacion_asignada_6m_6a", "odontologos_ups_3033"}.issubset(reunis_params_df.columns):
        eess_grp = eess_grp.merge(
            reunis_params_df[["id_eess", "poblacion_asignada_6m_6a", "odontologos_ups_3033"]],
            on="id_eess",
            how="left",
        )
        eess_grp["odontologos_ups_3033"] = eess_grp["odontologos_ups_3033"].fillna(dentists_per_eess).astype(int)
        use_reunis = True
    else:
        eess_grp["odontologos_ups_3033"] = max(int(dentists_per_eess), 1)
        if assigned_pop_6m_6a_per_eess is not None and assigned_pop_6m_6a_per_eess > 0:
            eess_grp["poblacion_asignada_6m_6a"] = float(assigned_pop_6m_6a_per_eess)
            use_reunis = True
        else:
            eess_grp["poblacion_asignada_6m_6a"] = np.nan
            use_reunis = False

    if use_reunis:
        denom_list = []
        eoc_dent_list = []
        for _, r in eess_grp.iterrows():
            pop_val = r["poblacion_asignada_6m_6a"]
            dent_val = int(r["odontologos_ups_3033"])
            if pd.notna(pop_val) and pop_val > 0:
                d_info = compute_ficha10_official_denominator(pop_val, dent_val)
                denom_list.append(d_info["denominador_oficial_eoc"])
                eoc_dent_list.append(d_info["eoc_por_odontologo_normado"])
            else:
                d_sim = float(r["eoc_evaluadas_simuladas"])
                denom_list.append(d_sim)
                eoc_dent_list.append(max(d_sim / max(dent_val, 1), 50.0))
        eess_grp["denominador_eoc"] = denom_list
        eess_grp["eoc_por_odontologo_est"] = eoc_dent_list
        denom_mode = "Parametrizado REUNIS/INEI (30% pob. 6m-6a, piso 50 / tope 225 EOC por odontólogo UPS 3033-)"
    else:
        eess_grp["denominador_eoc"] = eess_grp["eoc_evaluadas_simuladas"].astype(float)
        eess_grp["eoc_por_odontologo_est"] = np.maximum(
            eess_grp["denominador_eoc"] / eess_grp["odontologos_ups_3033"], 50.0
        )
        denom_mode = "Cohorte simulada calibrada (denominador EOC evaluado; parámetros REUNIS/INEI listos para ingreso)"

    eess_grp["avance_ficha10_1a_pct"] = (eess_grp["numerador_f10_base"] / eess_grp["denominador_eoc"]) * 100.0
    eess_grp["avance_ficha10_estricto_g2_pct"] = (eess_grp["numerador_f10_estricto_g2"] / eess_grp["denominador_eoc"]) * 100.0
    eess_grp["cobertura_d1206_ge1_pct"] = (eess_grp["n_d1206_ge1"] / eess_grp["eoc_evaluadas_simuladas"]) * 100.0
    eess_grp["cobertura_d1206_ge2_pct"] = (eess_grp["n_d1206_ge2"] / eess_grp["eoc_evaluadas_simuladas"]) * 100.0

    eess_grp["logro_esperado_f10_pct"] = eess_grp["eoc_por_odontologo_est"].apply(get_expected_achievement_pct)
    eess_grp["cumplimiento_meta_1b_pct"] = eess_grp.apply(
        lambda r: round(compute_formula_1b_compliance(r["avance_ficha10_1a_pct"], r["logro_esperado_f10_pct"], threshold_pct), 2),
        axis=1,
    )
    eess_grp["cumplimiento_meta_1b_estricto_g2_pct"] = eess_grp.apply(
        lambda r: round(compute_formula_1b_compliance(r["avance_ficha10_estricto_g2_pct"], r["logro_esperado_f10_pct"], threshold_pct), 2),
        axis=1,
    )

    eess_grp["semaforo_operativo_simulado"] = np.where(
        eess_grp["cobertura_d1206_ge2_pct"] >= 50.0,
        "VERDE (>=50%)",
        "ROJO (<50%)",
    )
    eess_grp["discordancia_estrato_vs_semaforo"] = (
        ((eess_grp["estrato_basal_referencia"] == "Alta (>=50%)") & (eess_grp["semaforo_operativo_simulado"] == "ROJO (<50%)"))
        | ((eess_grp["estrato_basal_referencia"] == "Baja (<50%)") & (eess_grp["semaforo_operativo_simulado"] == "VERDE (>=50%)"))
    )

    for col in [
        "avance_ficha10_1a_pct",
        "avance_ficha10_estricto_g2_pct",
        "cobertura_d1206_ge1_pct",
        "cobertura_d1206_ge2_pct",
    ]:
        eess_grp[col] = eess_grp[col].round(2)

    mean_compliance_1b = float(eess_grp["cumplimiento_meta_1b_pct"].mean()) if len(eess_grp) > 0 else 0.0
    mean_compliance_1b_g2 = float(eess_grp["cumplimiento_meta_1b_estricto_g2_pct"].mean()) if len(eess_grp) > 0 else 0.0

    return {
        "denominator_mode": denom_mode,
        "distinct_indicators_summary": {
            "1a_avance_ficha10_base_4_proc_pct": round(avance_1a_pct, 2),
            "1a_avance_ficha10_desagregado_sellantes_g2_pct": round(avance_1a_strict_g2_pct, 2),
            "1b_cumplimiento_meta_base_promedio_eess_pct": round(mean_compliance_1b, 2),
            "1b_cumplimiento_meta_sellantes_g2_promedio_eess_pct": round(mean_compliance_1b_g2, 2),
            "3_cobertura_fluor_d1206_al_menos_1_dosis_pct": round(cov_d1206_ge1_pct, 2),
            "4_cobertura_fluor_d1206_esquema_completo_ge2_dosis_pct": round(cov_d1206_ge2_pct, 2),
        },
        "basal_stratum_counts": eess_grp["estrato_basal_referencia"].value_counts().to_dict(),
        "simulated_semaphore_counts": eess_grp["semaforo_operativo_simulado"].value_counts().to_dict(),
        "eess_table": eess_grp,
        "normative_caveats": [
            "Base simulada calibrada (100% SIS homogéneo 2022–2026); excluye población EsSalud.",
            "Reporta en paralelo Fórmula 1A base (4 procedimientos universales) y desagregado Grupo 02 con sellantes D1351 >= 1.",
            "Variables de población asignada REUNIS/INEI (6m–6a, 30%, piso 50 / tope 225 EOC) y odontólogos (UPS 3033-) parametrizadas en código e interfaz.",
        ],
    }

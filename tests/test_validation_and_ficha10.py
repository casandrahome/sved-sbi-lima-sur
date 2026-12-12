import numpy as np
from src.ingestion.loader import load_raw_workbook, build_enriched_v3_dataset
from src.validation.quality_checks import run_quality_and_formula_audit
from src.indicators.ficha10_minsa import (
    get_expected_achievement_pct,
    compute_formula_1b_compliance,
    evaluate_ficha10_and_coverage_indicators,
)


def test_excel_formulas_and_data_quality():
    df_base, df_cat, _ = load_raw_workbook()
    audit = run_quality_and_formula_audit(df_base, df_cat)
    assert audit["row_count"] == 45000
    assert audit["column_count"] == 29
    assert audit["schema_exact_match"] is True
    assert audit["columns_with_nulls"] == {}
    assert audit["duplicate_id_registro"] == 0
    assert audit["duplicate_paciente_anio"] == 0
    assert audit["excel_formula_verification"]["verified_exact"] is True


def test_ficha10_brackets_and_distinct_indicators():
    assert get_expected_achievement_pct(80) == 50.0
    assert get_expected_achievement_pct(150) == 40.0
    assert get_expected_achievement_pct(250) == 30.0
    assert get_expected_achievement_pct(350) == 25.0
    assert get_expected_achievement_pct(450) == 20.0

    # Logro alcanzado = 30%, umbral = 10%, esperado = 50% -> (20/40)*100 = 50%
    assert np.isclose(compute_formula_1b_compliance(30.0, 50.0, 10.0), 50.0)

    df_base, df_cat, _ = load_raw_workbook()
    df_v3 = build_enriched_v3_dataset(df_base)
    ind = evaluate_ficha10_and_coverage_indicators(df_v3, df_cat)
    summary = ind["distinct_indicators_summary"]
    assert summary["1_avance_ficha10_formula_1a_pct"] == 30.0
    assert summary["1b_avance_ficha10_estricto_sellantes_g2_pct"] < summary["1_avance_ficha10_formula_1a_pct"]
    assert summary["3_cobertura_fluor_d1206_al_menos_1_dosis_pct"] == 64.0
    assert summary["4_cobertura_fluor_d1206_esquema_completo_ge2_dosis_pct"] == 30.0

import json
from pathlib import Path
from src.config_loader import get_project_root
from src.ingestion.loader import load_raw_workbook, run_etl_pipeline, build_enriched_v3_dataset
from src.validation.quality_checks import run_quality_and_formula_audit
from src.risk_scoring.cariogenic_score import summarize_risk_validation
from src.epidemiology.descriptive import compute_descriptive_epidemiology
from src.epidemiology.comparative import compute_oe1_fluoride_comparison, compute_oe2_institutional_gap
from src.epidemiology.longitudinal import compute_oe3_longitudinal_series
from src.epidemiology.statistical_models import fit_exploratory_protective_models
from src.indicators.ficha10_minsa import evaluate_ficha10_and_coverage_indicators
from src.alerts.follow_up_rules import summarize_alerts
from src.machine_learning.train_evaluate import train_and_evaluate_progression_models
from src.machine_learning.comparison import compare_deterministic_score_vs_ml


def main() -> None:
    root = get_project_root()
    out_dir = root / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("1. Ejecutando ETL e ingesta...")
    etl_info = run_etl_pipeline()
    df_base, df_cat, _ = load_raw_workbook()
    df_v3 = build_enriched_v3_dataset(df_base)

    print("2. Ejecutando auditoría de calidad y fórmulas Excel...")
    audit_report = run_quality_and_formula_audit(df_base, df_cat)
    with open(out_dir / "reporte_auditoria_calidad.json", "w", encoding="utf-8") as f:
        json.dump(audit_report, f, ensure_ascii=False, indent=2, default=str)

    print("3. Validando Puntaje Compuesto de Riesgo Cariogénico (S_riesgo)...")
    risk_summary = summarize_risk_validation(df_v3)

    print("4. Calculando indicadores epidemiológicos (OE1, OE2, OE3 y modelos exploratorios)...")
    epi_results = {
        "descriptive": compute_descriptive_epidemiology(df_v3),
        "oe1_fluoride": compute_oe1_fluoride_comparison(df_v3),
        "oe2_institutional_gap": compute_oe2_institutional_gap(df_v3),
        "oe3_longitudinal_sis": compute_oe3_longitudinal_series(df_v3),
        "exploratory_models": fit_exploratory_protective_models(df_v3),
        "risk_scoring_validation": risk_summary,
        "alerts_summary": summarize_alerts(df_v3),
    }
    with open(out_dir / "resultados_epidemiologia.json", "w", encoding="utf-8") as f:
        json.dump(epi_results, f, ensure_ascii=False, indent=2, default=str)

    print("5. Calculando Ficha Técnica N.° 10 (MINSA 2026) e indicadores diferenciados...")
    f10_res = evaluate_ficha10_and_coverage_indicators(df_v3, df_cat)
    f10_res["eess_table"].to_csv(out_dir / "resultados_ficha10_eess.csv", index=False, encoding="utf-8-sig")

    print("6. Entrenando y evaluando módulo predictivo de Machine Learning (Delta_ceod > 0)...")
    ml_out = train_and_evaluate_progression_models(df_v3)
    comp_df = compare_deterministic_score_vs_ml(ml_out)
    comp_df.to_csv(out_dir / "resultados_ml_comparacion_s_riesgo.csv", index=False, encoding="utf-8-sig")

    ml_serializable = {
        "scientific_disclaimer": ml_out["scientific_disclaimer"],
        "dataset_split_summary": ml_out["dataset_split_summary"],
        "scenarios": ml_out["scenarios"],
    }
    with open(out_dir / "resultados_ml_metricas.json", "w", encoding="utf-8") as f:
        json.dump(ml_serializable, f, ensure_ascii=False, indent=2, default=str)

    print("[OK] Pipeline completado exitosamente. Artefactos guardados en data/processed/.")


if __name__ == "__main__":
    main()

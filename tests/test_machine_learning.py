from src.ingestion.loader import load_raw_workbook, build_enriched_v3_dataset
from src.machine_learning.dataset_builder import prepare_ml_datasets, FORBIDDEN_LEAKAGE_COLS
from src.machine_learning.train_evaluate import train_and_evaluate_progression_models
from src.machine_learning.comparison import compare_deterministic_score_vs_ml


def test_no_leakage_and_patient_group_split():
    df_base, _, _ = load_raw_workbook()
    df_v3 = build_enriched_v3_dataset(df_base)
    bundle = prepare_ml_datasets(df_v3)

    assert bundle["target_summary"]["patient_overlap_count"] == 0
    assert bundle["target_summary"]["train_n"] == 36000
    assert bundle["target_summary"]["test_n"] == 9000

    for scen in bundle["scenarios"].values():
        used = set(scen["num_cols"] + scen["cat_cols"])
        assert used.isdisjoint(FORBIDDEN_LEAKAGE_COLS)


def test_ml_training_and_score_comparison():
    df_base, _, _ = load_raw_workbook()
    df_v3 = build_enriched_v3_dataset(df_base)
    ml_out = train_and_evaluate_progression_models(df_v3)

    gb_a = ml_out["scenarios"]["escenario_A_basal_t0"]["models"]["GradientBoosting"]
    gb_b = ml_out["scenarios"]["escenario_B_basal_mas_preventivo"]["models"]["GradientBoosting"]

    assert 0.75 <= gb_a["auc_roc"] <= 0.90
    assert 0.80 <= gb_b["auc_roc"] <= 0.95

    comp_df = compare_deterministic_score_vs_ml(ml_out)
    assert len(comp_df) == 7

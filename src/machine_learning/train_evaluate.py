from typing import Dict, Any, List
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
)
from src.machine_learning.dataset_builder import prepare_ml_datasets


def _evaluate_binary_predictions(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.50,
) -> Dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    sensitivity = float(recall_score(y_true, y_pred, zero_division=0))
    ppv = float(precision_score(y_true, y_pred, zero_division=0))
    npv = float(tn / (tn + fn)) if (tn + fn) > 0 else 0.0

    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=10, strategy="uniform")

    return {
        "threshold": threshold,
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_ppv": round(ppv, 4),
        "recall_sensitivity": round(sensitivity, 4),
        "specificity": round(specificity, 4),
        "npv": round(npv, 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "auc_roc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "calibration_curve": {
            "mean_predicted_prob": [round(float(x), 4) for x in prob_pred],
            "fraction_of_positives": [round(float(x), 4) for x in prob_true],
        },
    }


def train_and_evaluate_progression_models(
    df: pd.DataFrame,
    random_state: int = 2026,
) -> Dict[str, Any]:
    """
    Entrena y evalúa Regresión Logística, Random Forest y Gradient Boosting
    para predecir progresión de caries (Delta_ceod > 0) en los dos escenarios temporales.
    """
    bundle = prepare_ml_datasets(df, test_size=0.20, random_state=random_state)
    train_df = bundle["train_df"]
    test_df = bundle["test_df"]
    y_train = train_df[bundle["target_col"]].values
    y_test = test_df[bundle["target_col"]].values

    results_by_scenario: Dict[str, Any] = {}
    fitted_pipelines: Dict[str, Pipeline] = {}
    test_probabilities: Dict[str, np.ndarray] = {}

    for scen_key, scen_info in bundle["scenarios"].items():
        num_cols = scen_info["num_cols"]
        cat_cols = scen_info["cat_cols"]
        feature_cols = num_cols + cat_cols

        preprocessor = ColumnTransformer(
            transformers=[
                ("num", StandardScaler(), num_cols),
                ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), cat_cols),
            ]
        )

        classifiers = {
            "LogisticRegression": LogisticRegression(max_iter=1000, random_state=random_state),
            "RandomForest": RandomForestClassifier(
                n_estimators=200,
                max_depth=8,
                min_samples_leaf=20,
                random_state=random_state,
                n_jobs=-1,
            ),
            "GradientBoosting": GradientBoostingClassifier(
                n_estimators=150,
                max_depth=4,
                learning_rate=0.05,
                random_state=random_state,
            ),
        }

        scen_models = {}
        for model_name, clf in classifiers.items():
            pipe = Pipeline([("prep", preprocessor), ("clf", clf)])
            pipe.fit(train_df[feature_cols], y_train)
            y_prob = pipe.predict_proba(test_df[feature_cols])[:, 1]
            metrics = _evaluate_binary_predictions(y_test, y_prob, threshold=0.50)

            # Importancia / coeficientes interpretables
            ohe = pipe.named_steps["prep"].named_transformers_["cat"]
            cat_names = list(ohe.get_feature_names_out(cat_cols))
            all_feat_names = num_cols + cat_names
            if hasattr(clf, "feature_importances_"):
                imp = dict(zip(all_feat_names, [round(float(v), 4) for v in clf.feature_importances_]))
                metrics["top_features"] = dict(sorted(imp.items(), key=lambda x: abs(x[1]), reverse=True)[:8])
            elif hasattr(clf, "coef_"):
                coefs = dict(zip(all_feat_names, [round(float(v), 4) for v in clf.coef_[0]]))
                metrics["top_features"] = dict(sorted(coefs.items(), key=lambda x: abs(x[1]), reverse=True)[:8])

            scen_models[model_name] = metrics
            full_key = f"{scen_key}__{model_name}"
            fitted_pipelines[full_key] = pipe
            test_probabilities[full_key] = y_prob

        results_by_scenario[scen_key] = {
            "description": scen_info["description"],
            "features_used": feature_cols,
            "models": scen_models,
        }

    return {
        "scientific_disclaimer": (
            "Modelo experimental entrenado sobre datos sintéticos calibrados (DIRIS Lima Sur). "
            "Métricas elevadas en datos simulados NO demuestran validez clínica externa."
        ),
        "dataset_split_summary": bundle["target_summary"],
        "scenarios": results_by_scenario,
        "test_df": test_df,
        "test_probabilities": test_probabilities,
        "fitted_pipelines": fitted_pipelines,
    }

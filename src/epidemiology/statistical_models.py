from typing import Dict, Any
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors


def fit_exploratory_protective_models(df: pd.DataFrame, random_seed: int = 2026) -> Dict[str, Any]:
    """
    Estima de forma exploratoria sobre los datos sintéticos:
      1. Modelo lineal generalizado Binomial Negativo con errores estándar robustos
         agrupados por establecimiento (cluster = id_eess) para Razón de Medias (RM = exp(beta)).
      2. Emparejamiento por puntaje de propensión (PSM 1:1 vecino más cercano sin reemplazo)
         comparando esquema completo (>=2 dosis) frente a 0 dosis.

    Nota científica: Los resultados corresponden a asociaciones estadísticas en datos sintéticos
    y NO deben presentarse como efectos causales clínicamente demostrados.
    """
    work = df.copy()
    work["dosis_cat"] = pd.Categorical(work["dosis_fluor_barniz_D1206"], categories=[0, 1, 2])

    nb_fit = smf.glm(
        formula="ceod_t1 ~ C(dosis_cat) + ceod_t0 + edad_meses + C(sexo) + C(estrato_cobertura_eess)",
        data=work,
        family=sm.families.NegativeBinomial(alpha=1.0),
    ).fit(cov_type="cluster", cov_kwds={"groups": work["id_eess"]})

    params = nb_fit.params
    conf = nb_fit.conf_int()

    nb_results = {}
    for term, label in [("C(dosis_cat)[T.1]", "1_dosis_vs_0"), ("C(dosis_cat)[T.2]", "2_mas_dosis_vs_0")]:
        beta = float(params[term])
        rm = float(np.exp(beta))
        ci_low, ci_high = [float(np.exp(v)) for v in conf.loc[term]]
        nb_results[label] = {
            "beta": round(beta, 4),
            "ratio_of_means_rm": round(rm, 4),
            "ci_95_low": round(ci_low, 4),
            "ci_95_high": round(ci_high, 4),
            "relative_reduction_pct": round((1.0 - rm) * 100.0, 2),
        }

    # Propensity Score Matching (>=2 dosis vs 0 dosis)
    df_psm = work[work["dosis_fluor_barniz_D1206"].isin([0, 2])].copy()
    df_psm["treat"] = (df_psm["dosis_fluor_barniz_D1206"] == 2).astype(int)
    X_ps = pd.get_dummies(
        df_psm[["ceod_t0", "edad_meses", "sexo", "estrato_cobertura_eess", "anio_atencion"]],
        drop_first=True,
    )
    ps_model = LogisticRegression(max_iter=1000, random_state=random_seed)
    ps_model.fit(X_ps, df_psm["treat"])
    df_psm["propensity_score"] = ps_model.predict_proba(X_ps)[:, 1]

    treated = df_psm[df_psm["treat"] == 1].reset_index(drop=True)
    control = df_psm[df_psm["treat"] == 0].reset_index(drop=True)
    nn = NearestNeighbors(n_neighbors=1)
    nn.fit(control[["propensity_score"]])
    _, indices = nn.kneighbors(treated[["propensity_score"]])
    matched_control = control.iloc[indices.flatten()].reset_index(drop=True)

    mean_treated = float(treated["ceod_t1"].mean())
    mean_control = float(matched_control["ceod_t1"].mean())
    att_rm = mean_treated / mean_control

    return {
        "disclaimer": "Asociación estadística estimada en datos sintéticos calibrados; no constituye evidencia clínica causal.",
        "negative_binomial_clustered_eess": nb_results,
        "propensity_score_matching_2_vs_0": {
            "matched_pairs_n": int(len(treated)),
            "treated_ceod_t1_mean": round(mean_treated, 4),
            "matched_control_ceod_t1_mean": round(mean_control, 4),
            "att_mean_difference": round(mean_treated - mean_control, 4),
            "att_ratio_of_means": round(att_rm, 4),
            "att_relative_reduction_pct": round((1.0 - att_rm) * 100.0, 2),
        },
        "doc_declared_synthetic_reference": {
            "rm_2_vs_0": 0.63,
            "relative_reduction_pct": 37.1,
        },
    }

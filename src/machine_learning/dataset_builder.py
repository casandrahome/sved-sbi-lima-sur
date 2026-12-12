from typing import Tuple, List, Dict, Any
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit


BASELINE_T0_NUM = ["ceod_t0", "edad_meses"]
BASELINE_T0_CAT = ["sexo", "ris", "categoria_eess_norm", "estrato_cobertura_eess"]

EXPOSURE_T0_T1_NUM = [
    "ceod_t0",
    "edad_meses",
    "dosis_fluor_barniz_D1206",
    "higiene_oral_D1330",
    "asesoria_nut_D1310",
    "profilaxis_D1110",
    "sellantes_D1351",
]
EXPOSURE_T0_T1_CAT = ["sexo", "ris", "categoria_eess_norm", "estrato_cobertura_eess"]

FORBIDDEN_LEAKAGE_COLS = {
    "ceod_t1",
    "delta_ceod",
    "progresion_caries",
    "cie10_caries_K02",
    "riesgo_cariogenico_ml",
    "s_riesgo_puntaje",
    "s_riesgo_categoria",
    "id_registro",
    "id_paciente_anon",
}


def prepare_ml_datasets(
    df: pd.DataFrame,
    test_size: float = 0.20,
    random_state: int = 2026,
) -> Dict[str, Any]:
    """
    Prepara los conjuntos de entrenamiento y prueba sin fuga de información temporal ni
    mezcla de pacientes entre particiones (GroupShuffleSplit por id_paciente_anon).

    Construcción del desenlace experimental (sujeto a validación odontológica):
      - delta_ceod = ceod_t1 - ceod_t0
      - progresion_caries = 1 si delta_ceod > 0, 0 si delta_ceod == 0

    Separa estrictamente:
      - Escenario A (Basal t0): Solo variables disponibles en el ingreso clínico t0.
      - Escenario B (Basal t0 + Exposición preventiva): Incorpora D1206 y paquete preventivo,
        excluyendo absolutamente ceod_t1 y cie10_caries_K02.
    """
    work = df.copy()
    if "categoria_eess_norm" not in work.columns:
        work["categoria_eess_norm"] = work["categoria_eess"].astype(str).str.upper().str.strip()

    work["delta_ceod"] = work["ceod_t1"] - work["ceod_t0"]
    work["progresion_caries"] = (work["delta_ceod"] > 0).astype(int)

    # Verificar que no haya regresión negativa no documentada (ceod_t1 < ceod_t0)
    if (work["delta_ceod"] < 0).any():
        raise ValueError("Se detectaron valores ceod_t1 < ceod_t0; revisar consistencia longitudinal.")

    gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train_idx, test_idx = next(gss.split(work, work["progresion_caries"], groups=work["id_paciente_anon"]))

    train_df = work.iloc[train_idx].copy()
    test_df = work.iloc[test_idx].copy()

    # Validación explícita de cero intersección de pacientes
    overlap = set(train_df["id_paciente_anon"]).intersection(set(test_df["id_paciente_anon"]))
    if len(overlap) > 0:
        raise RuntimeError(f"Fuga de pacientes entre train y test: {len(overlap)} pacientes repetidos.")

    # Verificación explícita de cero fuga de columnas prohibidas
    for col_set in [BASELINE_T0_NUM + BASELINE_T0_CAT, EXPOSURE_T0_T1_NUM + EXPOSURE_T0_T1_CAT]:
        leaked = set(col_set).intersection(FORBIDDEN_LEAKAGE_COLS)
        if leaked:
            raise ValueError(f"Fuga de variables prohibidas detectada: {leaked}")

    return {
        "train_df": train_df,
        "test_df": test_df,
        "target_col": "progresion_caries",
        "scenarios": {
            "escenario_A_basal_t0": {
                "description": "Predicción prospectiva usando exclusivamente variables disponibles al ingreso (t0).",
                "num_cols": BASELINE_T0_NUM,
                "cat_cols": BASELINE_T0_CAT,
            },
            "escenario_B_basal_mas_preventivo": {
                "description": "Predicción con variables basales (t0) + dosis de flúor barniz D1206 y paquete preventivo (sin ceod_t1 ni K02).",
                "num_cols": EXPOSURE_T0_T1_NUM,
                "cat_cols": EXPOSURE_T0_T1_CAT,
            },
        },
        "target_summary": {
            "total_records": int(len(work)),
            "progression_positive_n": int(work["progresion_caries"].sum()),
            "progression_positive_pct": round(float(work["progresion_caries"].mean() * 100.0), 2),
            "train_n": int(len(train_df)),
            "test_n": int(len(test_df)),
            "patient_overlap_count": 0,
        },
    }

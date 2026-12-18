from pathlib import Path
from typing import Tuple, Dict, Any
import numpy as np
import pandas as pd
from src.config_loader import get_project_root, load_settings
from src.risk_scoring.cariogenic_score import compute_cariogenic_risk


def load_raw_workbook(excel_path: str | Path | None = None) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Carga las hojas reales del libro Excel maestro sin modificar los datos originales:
      - Base_Datos_45000 (45,000 x 29)
      - Catalogo_107_EESS (107 establecimientos)
      - Diccionario_Variables (29 variables)
    """
    settings = load_settings()
    root = get_project_root()
    path = Path(excel_path) if excel_path else (root / settings["paths"]["raw_excel"])
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el libro Excel en: {path}")

    sheets = settings["paths"]["sheets"]
    xl = pd.ExcelFile(path)
    required = {sheets["database"], sheets["catalog"], sheets["dictionary"]}
    missing = required - set(xl.sheet_names)
    if missing:
        raise ValueError(f"Hojas faltantes en el Excel: {missing}. Hojas disponibles: {xl.sheet_names}")

    df_base = pd.read_excel(xl, sheet_name=sheets["database"])
    df_cat_raw = pd.read_excel(xl, sheet_name=sheets["catalog"], header=3)
    df_cat = df_cat_raw.dropna(subset=["ID EESS"]).iloc[:107].copy()
    df_dic = pd.read_excel(xl, sheet_name=sheets["dictionary"], header=2).dropna(subset=["Nombre de Variable"]).copy()

    return df_base, df_cat, df_dic


def build_enriched_v3_dataset(df_base: pd.DataFrame) -> pd.DataFrame:
    """
    Construye el DataFrame analítico enriquecido (v3) conservando intactas las 29 columnas
    originales (incluida estrato_cobertura_eess) y agregando variables derivadas documentadas:
      - tipo_seguro: 'SIS' (cohorte simulada homogénea 2022-2026)
      - categoria_eess_norm: normalización de mayúsculas ('i-3' -> 'I-3')
      - delta_ceod: ceod_t1 - ceod_t0
      - progresion_caries: indicador binario (delta_ceod > 0)
      - s_riesgo_puntaje y s_riesgo_categoria: puntaje determinístico verificado
    """
    df = df_base.copy()
    df["tipo_seguro"] = "SIS"
    df["categoria_eess_norm"] = df["categoria_eess"].astype(str).str.upper().str.strip()
    df["delta_ceod"] = df["ceod_t1"] - df["ceod_t0"]
    df["progresion_caries"] = (df["delta_ceod"] > 0).astype(int)

    if "alerta_2da_dosis" not in df.columns and "dosis_fluor_barniz_D1206" in df.columns:
        dosis = df["dosis_fluor_barniz_D1206"].astype(int)
        df["alerta_2da_dosis"] = np.select(
            [dosis == 0, dosis == 1, dosis >= 2],
            [
                "SIN APLICACION: Captacion urgente",
                "ALERTA: 2da dosis pendiente",
                "COMPLETO (2 dosis)",
            ],
            default="SIN APLICACION: Captacion urgente",
        )

    risk_res = compute_cariogenic_risk(df)
    df["s_riesgo_puntaje"] = risk_res["s_riesgo"]
    df["s_riesgo_categoria"] = risk_res["categoria"]
    return df


def run_etl_pipeline(excel_path: str | Path | None = None) -> Dict[str, Any]:
    """Ejecuta la ingesta, exporta el CSV plano fiel y guarda la versión v3 enriquecida."""
    settings = load_settings()
    root = get_project_root()

    df_base, df_cat, df_dic = load_raw_workbook(excel_path)
    df_v3 = build_enriched_v3_dataset(df_base)

    csv_out = root / settings["paths"]["processed_csv"]
    v3_csv_out = root / settings["paths"]["processed_v3_csv"]
    csv_out.parent.mkdir(parents=True, exist_ok=True)

    df_base.to_csv(csv_out, index=False, encoding="utf-8-sig")
    df_v3.to_csv(v3_csv_out, index=False, encoding="utf-8-sig")

    return {
        "rows_loaded": int(len(df_base)),
        "cols_original": int(df_base.shape[1]),
        "cols_v3": int(df_v3.shape[1]),
        "csv_path": str(csv_out),
        "v3_csv_path": str(v3_csv_out),
        "catalog_eess_count": int(len(df_cat)),
        "dictionary_vars_count": int(len(df_dic)),
    }

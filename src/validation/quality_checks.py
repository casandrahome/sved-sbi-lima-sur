from pathlib import Path
from typing import Dict, Any, List
import openpyxl
import pandas as pd
import numpy as np
from src.config_loader import get_project_root, load_settings, load_schema_contract


def run_quality_and_formula_audit(
    df_base: pd.DataFrame,
    df_cat: pd.DataFrame,
    excel_path: str | Path | None = None,
) -> Dict[str, Any]:
    """
    Ejecuta la auditoría integral de calidad de datos, dominios, duplicados longitudinales,
    consistencia de catálogo (llave primaria id_eess) y verificación cruzada de fórmulas activas de Excel.
    """
    settings = load_settings()
    contract = load_schema_contract()
    root = get_project_root()
    path = Path(excel_path) if excel_path else (root / settings["paths"]["raw_excel"])

    issues: List[Dict[str, Any]] = []

    # 1. Estructura y nulos
    expected_cols = [c["name"] for c in contract["columns"]]
    actual_cols = list(df_base.columns)
    schema_exact = expected_cols == actual_cols
    null_counts = df_base.isnull().sum()
    cols_with_nulls = null_counts[null_counts > 0].to_dict()

    # 2. Llaves primarias y longitudinales
    dup_registro = int(df_base.duplicated(subset=["id_registro"]).sum())
    dup_paciente_anio = int(df_base.duplicated(subset=["id_paciente_anon", "anio_atencion"]).sum())
    unique_patients = int(df_base["id_paciente_anon"].nunique())

    if unique_patients == len(df_base):
        issues.append({
            "code": "DISC-01",
            "severity": "info",
            "description": (
                "Cada fila posee un id_paciente_anon distinto (45 000 únicos en 45 000 filas). "
                "La longitudinalidad intra-sujeto reside en el par (ceod_t0, ceod_t1) dentro de cada registro anual."
            ),
        })

    # 3. Validación de dominios por columna
    domain_violations: Dict[str, int] = {}
    for col_spec in contract["columns"]:
        cname = col_spec["name"]
        if cname not in df_base.columns:
            continue
        series = df_base[cname]
        if "min" in col_spec:
            v_min = int((series < col_spec["min"]).sum())
            if v_min > 0:
                domain_violations[f"{cname}<{col_spec['min']}"] = v_min
        if "max" in col_spec:
            v_max = int((series > col_spec["max"]).sum())
            if v_max > 0:
                domain_violations[f"{cname}>{col_spec['max']}"] = v_max
        if "allowed" in col_spec:
            invalid_mask = ~series.isin(col_spec["allowed"])
            v_all = int(invalid_mask.sum())
            if v_all > 0:
                domain_violations[f"{cname}_not_in_{col_spec['allowed']}"] = v_all
                issues.append({
                    "code": "DISC-02",
                    "severity": "warning",
                    "description": f"Columna '{cname}' tiene {v_all} registros fuera de {col_spec['allowed']}: {series[invalid_mask].value_counts().to_dict()}",
                })

    # 4. Auditoría del catálogo de 107 EESS (llave primaria única id_eess)
    dup_id_eess = int(df_cat.duplicated(subset=["ID EESS"]).sum())
    dup_renipress = df_cat[df_cat.duplicated(subset=["Código RENIPRESS"], keep=False)]
    if len(dup_renipress) > 0:
        issues.append({
            "code": "DISC-03",
            "severity": "warning",
            "resolution": "Se adopta id_eess como llave primaria única; para EESS_017 se consigna en bitácora el código provisional desambiguado 6006-B (entero provisional 99017): «Código provisional asignado para desambiguación relacional de EESS_017 (P.S. Santa Teresa de Chorrillos) respecto a EESS_011 (P.S. Los Incas, RENIPRESS 6006), sujeto a actualización con el código IPRESS vigente de SUSALUD en el despliegue con datos reales».",
            "description": (
                f"Código RENIPRESS 6006 compartido en Catalogo_107_EESS entre EESS_011 (P.S. Los Incas) y "
                f"EESS_017 (P.S. Santa Teresa de Chorrillos): "
                f"{dup_renipress[['ID EESS', 'Código RENIPRESS', 'Establecimiento de Salud']].to_dict(orient='records')}"
            ),
        })

    # Diferencia entre Estrato Basal de Referencia (53/54) y Semáforo Operativo Simulado (52/55)
    cov2_by_eess = df_base.groupby("id_eess")["dosis_fluor_barniz_D1206"].apply(lambda s: float((s >= 2).mean()))
    cat_check = df_cat.copy()
    cat_check["cov2_calc"] = cat_check["ID EESS"].map(cov2_by_eess)
    cat_check["sem_calc"] = np.where(cat_check["cov2_calc"] >= 0.50, "VERDE (>=50%)", "ROJO (<50%)")
    cat_check["ref_green"] = cat_check["Estrato Referencia"] == "Alta (>=50%)"
    cat_check["calc_green"] = cat_check["sem_calc"] == "VERDE (>=50%)"
    mismatched_eess = cat_check[cat_check["ref_green"] != cat_check["calc_green"]]
    if len(mismatched_eess) > 0:
        issues.append({
            "code": "DISC-04",
            "severity": "warning",
            "resolution": "Se mantiene intacto estrato_cobertura_eess en los 45 000 registros para preservar el modelo ML y se diferencia en el tablero entre Estrato Basal (53 Alta / 54 Baja) y Semáforo Operativo Simulado (52 Verde / 55 Rojo; EESS_075 = 48.28% en rojo).",
            "description": (
                f"{len(mismatched_eess)} EESS difiere entre Estrato Basal (53/54) y Semáforo Operativo Simulado (52/55): "
                f"{mismatched_eess[['ID EESS', 'Establecimiento de Salud', 'Estrato Referencia', 'cov2_calc']].to_dict(orient='records')}"
            ),
        })

    # 5. Colinealidades normativas/clínicas en base simulada
    k02_eq_ceod = bool(((df_base["cie10_caries_K02"] == 1) == (df_base["ceod_t1"] > 0)).all())
    f10_eq_dosis2 = bool(((df_base["cumplimiento_ficha10"] == "CUMPLE") == (df_base["dosis_fluor_barniz_D1206"] >= 2)).all())
    g2_no_sealant = int(((df_base["edad_meses"] >= 24) & (df_base["cumplimiento_ficha10"] == "CUMPLE") & (df_base["sellantes_D1351"] == 0)).sum())

    if k02_eq_ceod:
        issues.append({
            "code": "DISC-05",
            "severity": "info",
            "description": "En la base simulada actual, cie10_caries_K02 == 1 coincide 100% con ceod_t1 > 0. En el código analítico se mantienen como indicadores separados.",
        })
    if f10_eq_dosis2:
        issues.append({
            "code": "DISC-06",
            "severity": "warning",
            "resolution": "Se reportan en paralelo ambos indicadores: regla base de 4 procedimientos universales como principal y desagregado con sellantes D1351 >= 1 en Grupo 02.",
            "description": (
                f"En la base simulada, cumplimiento_ficha10 == 'CUMPLE' coincide 100% con dosis_fluor_barniz_D1206 >= 2 "
                f"({g2_no_sealant} niños del Grupo 02 figuran como CUMPLE con sellantes_D1351 = 0)."
            ),
        })

    # 6. Verificación independiente de fórmulas cacheadas en Resumen_Gerencial
    excel_verification = {}
    if path.exists():
        wb_v = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws_v = wb_v[settings["paths"]["sheets"]["summary"]]
        cached_kpis = {
            "total_registros": ws_v["A5"].value,
            "total_eess": ws_v["C5"].value,
            "cumplimiento_ficha10": ws_v["E5"].value,
            "prevalencia_k02": ws_v["G5"].value,
            "ceod_t1_promedio": ws_v["I5"].value,
        }
        wb_v.close()

        py_kpis = {
            "total_registros": int(len(df_base)),
            "total_eess": int(df_base["id_eess"].nunique()),
            "cumplimiento_ficha10": float((df_base["cumplimiento_ficha10"] == "CUMPLE").mean()),
            "prevalencia_k02": float(df_base["cie10_caries_K02"].mean()),
            "ceod_t1_promedio": float(df_base["ceod_t1"].mean()),
        }
        max_abs_diff = max(abs(float(cached_kpis[k]) - float(py_kpis[k])) for k in py_kpis)
        excel_verification = {
            "excel_cached_kpis": cached_kpis,
            "python_recalculated_kpis": py_kpis,
            "max_absolute_difference": round(max_abs_diff, 10),
            "verified_exact": max_abs_diff < 1e-9,
        }

    return {
        "row_count": int(len(df_base)),
        "column_count": int(df_base.shape[1]),
        "schema_exact_match": schema_exact,
        "columns_with_nulls": cols_with_nulls,
        "duplicate_id_registro": dup_registro,
        "duplicate_id_eess_catalog": dup_id_eess,
        "duplicate_paciente_anio": dup_paciente_anio,
        "unique_patients": unique_patients,
        "domain_violations": domain_violations,
        "excel_formula_verification": excel_verification,
        "discrepancies_logged": issues,
    }

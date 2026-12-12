import json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingClassifier

from src.risk_scoring.cariogenic_score import compute_cariogenic_risk

st.set_page_config(
    page_title="SVED-SBI · DIRIS Lima Sur",
    page_icon="🦷",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data" / "processed"


@st.cache_data(show_spinner="Cargando cohorte SVED-SBI (45 000 registros)...")
def load_all_artifacts():
    gz_path = DATA_DIR / "sved_sbi_45000_cloud.csv.gz"
    csv_v3_path = DATA_DIR / "Base_Datos_Sinteticos_SVED_SBI_45000_v3_enriquecida.csv"
    if gz_path.exists():
        df = pd.read_csv(gz_path, compression="gzip")
    elif csv_v3_path.exists():
        df = pd.read_csv(csv_v3_path)
    else:
        raise FileNotFoundError("No se encontró el archivo procesado en data/processed/.")

    with open(DATA_DIR / "resultados_epidemiologia.json", "r", encoding="utf-8") as f:
        epi = json.load(f)
    with open(DATA_DIR / "resultados_ml_metricas.json", "r", encoding="utf-8") as f:
        ml_metrics = json.load(f)
    with open(DATA_DIR / "reporte_auditoria_calidad.json", "r", encoding="utf-8") as f:
        audit = json.load(f)

    f10_eess = pd.read_csv(DATA_DIR / "resultados_ficha10_eess.csv")
    ml_comp = pd.read_csv(DATA_DIR / "resultados_ml_comparacion_s_riesgo.csv")
    return df, epi, ml_metrics, audit, f10_eess, ml_comp


@st.cache_resource(show_spinner="Inicializando modelos predictivos de referencia...")
def fit_reference_simulators(df: pd.DataFrame):
    y = df["progresion_caries"].values

    num_a = ["ceod_t0", "edad_meses"]
    cat_a = ["sexo", "ris", "categoria_eess_norm", "estrato_cobertura_eess"]
    pre_a = ColumnTransformer([
        ("num", StandardScaler(), num_a),
        ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), cat_a),
    ])
    pipe_a = Pipeline([
        ("prep", pre_a),
        ("clf", GradientBoostingClassifier(n_estimators=120, max_depth=4, learning_rate=0.05, random_state=2026)),
    ])
    pipe_a.fit(df[num_a + cat_a], y)

    num_b = [
        "ceod_t0", "edad_meses", "dosis_fluor_barniz_D1206",
        "higiene_oral_D1330", "asesoria_nut_D1310", "profilaxis_D1110", "sellantes_D1351",
    ]
    cat_b = ["sexo", "ris", "categoria_eess_norm", "estrato_cobertura_eess"]
    pre_b = ColumnTransformer([
        ("num", StandardScaler(), num_b),
        ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), cat_b),
    ])
    pipe_b = Pipeline([
        ("prep", pre_b),
        ("clf", GradientBoostingClassifier(n_estimators=120, max_depth=4, learning_rate=0.05, random_state=2026)),
    ])
    pipe_b.fit(df[num_b + cat_b], y)
    return pipe_a, pipe_b


df_all, epi_json, ml_json, audit_json, f10_eess_global, ml_comp_df = load_all_artifacts()

# --- SIDEBAR: FILTROS TERRITORIALES Y NORMATIVOS ---
st.sidebar.title("🦷 Filtros SVED-SBI")
st.sidebar.caption("DIRIS Lima Sur · Cohorte SIS (2022–2026)")

anios = ["Todos"] + sorted(df_all["anio_atencion"].unique().tolist())
sel_anio = st.sidebar.selectbox("Año de atención", anios, index=0)

ris_list = ["Todas"] + sorted(df_all["ris"].unique().tolist())
sel_ris = st.sidebar.selectbox("Red Integrada de Salud (RIS)", ris_list, index=0)

df_step1 = df_all.copy()
if sel_anio != "Todos":
    df_step1 = df_step1[df_step1["anio_atencion"] == sel_anio]
if sel_ris != "Todas":
    df_step1 = df_step1[df_step1["ris"] == sel_ris]

distritos = ["Todos"] + sorted(df_step1["distrito"].unique().tolist())
sel_distrito = st.sidebar.selectbox("Distrito", distritos, index=0)
if sel_distrito != "Todos":
    df_step1 = df_step1[df_step1["distrito"] == sel_distrito]

cats_eess = ["Todas"] + sorted(df_step1["categoria_eess_norm"].unique().tolist())
sel_cat = st.sidebar.selectbox("Categoría EESS", cats_eess, index=0)
if sel_cat != "Todas":
    df_step1 = df_step1[df_step1["categoria_eess_norm"] == sel_cat]

grupos_f10 = ["Todos"] + sorted(df_step1["grupo_etario_f10"].unique().tolist())
sel_grupo = st.sidebar.selectbox("Grupo Etario (Ficha 10)", grupos_f10, index=0)
if sel_grupo != "Todos":
    df_step1 = df_step1[df_step1["grupo_etario_f10"] == sel_grupo]

df_filt = df_step1

st.sidebar.markdown("---")
st.sidebar.info(
    "**Nota metodológica:** Base de **45 000 registros sintéticos calibrados** "
    "(100 % población SIS) para validación epidemiológica, normativa (Ficha 10 MINSA 2026) "
    "y modelamiento predictivo."
)

# --- CABECERA PRINCIPAL ---
st.title("SVED-SBI · Sistema de Vigilancia Epidemiológica Digital en Salud Bucal Infantil")
st.markdown(
    "**Ámbito:** 107 Establecimientos de Salud · 6 RIS · 13 Distritos — **DIRIS Lima Sur (2022–2026)** | "
    "**Población objetivo:** Niños de 6 a 83 meses (SIS) · Flúor Barniz 5 % (`CDT D1206`)"
)

if len(df_filt) == 0:
    st.warning("No existen registros para la combinación de filtros seleccionada.")
    st.stop()

col1, col2, col3, col4, col5 = st.columns(5)
n_reg = len(df_filt)
prev_k02 = df_filt["cie10_caries_K02"].mean() * 100.0
ceod_t1_mean = df_filt["ceod_t1"].mean()
cov_ge1 = (df_filt["dosis_fluor_barniz_D1206"] >= 1).mean() * 100.0
cov_ge2 = (df_filt["dosis_fluor_barniz_D1206"] >= 2).mean() * 100.0

col1.metric("Atenciones Evaluadas", f"{n_reg:,}".replace(",", " "))
col2.metric("Prevalencia Caries (K02)", f"{prev_k02:.2f} %")
col3.metric("Índice ceod (t1) Medio", f"{ceod_t1_mean:.2f}")
col4.metric("Cobertura D1206 (≥1 dosis)", f"{cov_ge1:.2f} %")
col5.metric("Esquema Completo (≥2 dosis)", f"{cov_ge2:.2f} %")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 1. Vigilancia y Tendencia (OE3)",
    "🦷 2. Efectividad D1206 y Brecha (OE1–OE2)",
    "📋 3. Ficha Técnica N.º 10 y 107 EESS",
    "🚦 4. Riesgo S_riesgo y Alertas 2.ª Dosis",
    "🤖 5. Machine Learning y Simulador Clínico",
])

# ==============================================================================
# TAB 1: VIGILANCIA Y TENDENCIA LONGITUDINAL (OE3)
# ==============================================================================
with tab1:
    st.subheader("Evolución Longitudinal 2022–2026 (Serie Homogénea SIS)")
    st.caption(
        "Mantiene una serie homogénea 100 % SIS para evitar distorsiones de denominador "
        "ante futuras incorporaciones estratificadas de EsSalud."
    )

    df_ts_base = df_all.copy()
    if sel_ris != "Todas":
        df_ts_base = df_ts_base[df_ts_base["ris"] == sel_ris]
    if sel_distrito != "Todos":
        df_ts_base = df_ts_base[df_ts_base["distrito"] == sel_distrito]
    if sel_cat != "Todas":
        df_ts_base = df_ts_base[df_ts_base["categoria_eess_norm"] == sel_cat]
    if sel_grupo != "Todos":
        df_ts_base = df_ts_base[df_ts_base["grupo_etario_f10"] == sel_grupo]

    ts_rows = []
    for yr in sorted(df_ts_base["anio_atencion"].unique()):
        sub = df_ts_base[df_ts_base["anio_atencion"] == yr]
        ts_rows.append({
            "Año": int(yr),
            "Registros": len(sub),
            "Cobertura ≥1 dosis (%)": round((sub["dosis_fluor_barniz_D1206"] >= 1).mean() * 100, 2),
            "Esquema ≥2 dosis (%)": round((sub["dosis_fluor_barniz_D1206"] >= 2).mean() * 100, 2),
            "Prevalencia K02 (%)": round(sub["cie10_caries_K02"].mean() * 100, 2),
            "ceod t1 medio": round(sub["ceod_t1"].mean(), 2),
            "Riesgo Alto S_riesgo (%)": round((sub["s_riesgo_categoria"] == "Alto").mean() * 100, 2),
        })
    ts_df = pd.DataFrame(ts_rows)

    fig_ts = go.Figure()
    fig_ts.add_trace(go.Scatter(
        x=ts_df["Año"], y=ts_df["Cobertura ≥1 dosis (%)"],
        mode="lines+markers", name="Cobertura Flúor ≥1 dosis (%)",
        line=dict(color="#2A9D8F", width=3),
    ))
    fig_ts.add_trace(go.Scatter(
        x=ts_df["Año"], y=ts_df["Esquema ≥2 dosis (%)"],
        mode="lines+markers", name="Esquema Completo ≥2 dosis (%)",
        line=dict(color="#1B365D", width=3),
    ))
    fig_ts.add_trace(go.Scatter(
        x=ts_df["Año"], y=ts_df["Prevalencia K02 (%)"],
        mode="lines+markers", name="Prevalencia Caries CIE-10 K02 (%)",
        line=dict(color="#E76F51", width=3, dash="dash"),
    ))
    fig_ts.update_layout(
        title="Evolución Anual de Cobertura Preventiva D1206 vs. Prevalencia de Caries (K02)",
        xaxis=dict(tickmode="linear", dtick=1, title="Año de Atención"),
        yaxis=dict(title="Porcentaje (%)", range=[0, 100]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=420,
    )
    st.plotly_chart(fig_ts, use_container_width=True)
    st.dataframe(ts_df, use_container_width=True, hide_index=True)

# ==============================================================================
# TAB 2: EFECTIVIDAD D1206 Y BRECHA INSTITUCIONAL (OE1 & OE2)
# ==============================================================================
with tab2:
    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("OE1 · Severidad de Caries (ceod t1) según Dosis D1206")
        df_plot_oe1 = df_filt.copy()
        df_plot_oe1["Esquema D1206"] = df_plot_oe1["dosis_fluor_barniz_D1206"].map({
            0: "0 dosis (Sin aplicación)",
            1: "1 dosis (Incompleto)",
            2: "≥2 dosis (Completo)",
        })
        fig_box = px.box(
            df_plot_oe1,
            x="Esquema D1206",
            y="ceod_t1",
            color="Esquema D1206",
            color_discrete_sequence=["#E76F51", "#F4A261", "#2A9D8F"],
            category_orders={"Esquema D1206": ["0 dosis (Sin aplicación)", "1 dosis (Incompleto)", "≥2 dosis (Completo)"]},
            labels={"ceod_t1": "Índice ceod final (t1)", "Esquema D1206": ""},
            title="Distribución del Índice ceod (t1) por Adherencia a Flúor Barniz",
        )
        fig_box.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig_box, use_container_width=True)

        nb_2 = epi_json["exploratory_models"]["negative_binomial_clustered_eess"]["2_mas_dosis_vs_0"]
        psm_2 = epi_json["exploratory_models"]["propensity_score_matching_2_vs_0"]
        st.info(
            f"**Modelos Exploratorios (Cohorte Global N = 45 000):**\n"
            f"- **Regresión Binomial Negativa (cluster EESS):** Razón de Medias `RM = {nb_2['ratio_of_means_rm']}` "
            f"(IC 95 %: {nb_2['ci_95_low']}–{nb_2['ci_95_high']}; reducción relativa `{nb_2['relative_reduction_pct']} %`).\n"
            f"- **Propensity Score Matching 1:1 (n = {psm_2['matched_pairs_n']:,} pares):** "
            f"`ATT = {psm_2['att_mean_difference']}` dientes (`RM = {psm_2['att_ratio_of_means']}`).\n"
            f"*Nota: Asociación estadística estimada en datos sintéticos calibrados; no constituye evidencia clínica causal.*"
        )

    with c_right:
        st.subheader("OE2 · Brecha Territorial por Cobertura del EESS")
        gap_df = (
            df_filt.groupby("estrato_cobertura_eess", as_index=False)
            .agg(
                Atenciones=("id_registro", "count"),
                Prevalencia_K02=("cie10_caries_K02", lambda s: round(s.mean() * 100, 2)),
                ceod_t1_medio=("ceod_t1", lambda s: round(s.mean(), 2)),
                Cobertura_ge2=("dosis_fluor_barniz_D1206", lambda s: round((s >= 2).mean() * 100, 2)),
            )
        )
        fig_gap = px.bar(
            gap_df,
            x="estrato_cobertura_eess",
            y="Prevalencia_K02",
            text="Prevalencia_K02",
            color="estrato_cobertura_eess",
            color_discrete_map={"Alta (>=50%)": "#2A9D8F", "Baja (<50%)": "#E76F51"},
            labels={"estrato_cobertura_eess": "Estrato de Cobertura del EESS", "Prevalencia_K02": "Prevalencia Caries K02 (%)"},
            title="Prevalencia de Caries K02 según Nivel de Cobertura del EESS",
        )
        fig_gap.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig_gap.update_layout(showlegend=False, yaxis=dict(range=[0, 100]), height=400)
        st.plotly_chart(fig_gap, use_container_width=True)
        st.dataframe(gap_df, use_container_width=True, hide_index=True)

# ==============================================================================
# TAB 3: FICHA TÉCNICA N.º 10 (MINSA 2026) Y SEMÁFORO 107 EESS
# ==============================================================================
with tab3:
    st.subheader("Indicadores Diferenciados: Ficha Técnica N.º 10 (MINSA 2026) vs. Cobertura D1206")
    st.markdown(
        "Se reportan **por separado** los cuatro indicadores exigidos por la normativa y gestión operativa: "
        "(1) **Avance Ficha 10 (Fórmula 1A)**, (2) **Cumplimiento de Meta Institucional (Fórmula 1B)** según tramos de carga EOC/odontólogo, "
        "(3) **Cobertura D1206 ≥ 1 dosis** y (4) **Esquema Completo D1206 ≥ 2 dosis**."
    )

    f10_view = f10_eess_global.copy()
    if sel_ris != "Todas":
        f10_view = f10_view[f10_view["ris"] == sel_ris]
    if sel_distrito != "Todos":
        f10_view = f10_view[f10_view["distrito"] == sel_distrito]
    if sel_cat != "Todas":
        f10_view = f10_view[f10_view["categoria_eess"] == sel_cat]

    c_sem1, c_sem2, c_sem3 = st.columns(3)
    n_verde = int((f10_view["semaforo_operativo_eess"] == "VERDE (>=50%)").sum())
    n_rojo = int((f10_view["semaforo_operativo_eess"] == "ROJO (<50%)").sum())
    med_1b = float(f10_view["cumplimiento_meta_1b_pct"].median()) if len(f10_view) > 0 else 0.0

    c_sem1.metric("EESS en Semáforo VERDE (≥50 %)", f"{n_verde} EESS")
    c_sem2.metric("EESS en Semáforo ROJO (<50 %)", f"{n_rojo} EESS")
    c_sem3.metric("Mediana Cumplimiento Meta (Fórmula 1B)", f"{med_1b:.2f} %")

    fig_eess = px.bar(
        f10_view.sort_values("cobertura_d1206_ge2_pct", ascending=True).tail(25),
        x="cobertura_d1206_ge2_pct",
        y="establecimiento",
        orientation="h",
        color="semaforo_operativo_eess",
        color_discrete_map={"VERDE (>=50%)": "#2A9D8F", "ROJO (<50%)": "#E76F51"},
        labels={"cobertura_d1206_ge2_pct": "Cobertura Esquema Completo ≥2 dosis (%)", "establecimiento": "Establecimiento de Salud"},
        title="Top 25 Establecimientos por Cobertura de Esquema Completo D1206 (Umbral operativo = 50 %)",
    )
    fig_eess.add_vline(x=50.0, line_dash="dash", line_color="#1B365D", annotation_text="Meta operativa 50 %")
    fig_eess.update_layout(height=540)
    st.plotly_chart(fig_eess, use_container_width=True)

    st.dataframe(
        f10_view[[
            "id_eess", "cod_renipress", "ris", "distrito", "establecimiento", "categoria_eess",
            "denominador_eoc", "avance_ficha10_1a_pct", "logro_esperado_f10_pct",
            "cumplimiento_meta_1b_pct", "cobertura_d1206_ge1_pct", "cobertura_d1206_ge2_pct",
            "semaforo_operativo_eess",
        ]],
        use_container_width=True,
        hide_index=True,
    )

# ==============================================================================
# TAB 4: RIESGO S_RIESGO Y ALERTAS DE 2.ª DOSIS
# ==============================================================================
with tab4:
    c_r1, c_r2 = st.columns(2)

    with c_r1:
        st.subheader("Puntaje Compuesto de Riesgo Cariogénico (S_riesgo)")
        st.latex(r"S_{\text{riesgo}} = 0.55 \cdot \text{ceod}_{t0} + w_{\text{flúor}} + w_{\text{EESS}} + 0.70 \cdot \left(\frac{\text{edad} - 6}{77}\right)")
        fig_hist = px.histogram(
            df_filt,
            x="s_riesgo_puntaje",
            color="s_riesgo_categoria",
            nbins=35,
            color_discrete_map={"Bajo": "#2A9D8F", "Medio": "#F4A261", "Alto": "#E76F51"},
            category_orders={"s_riesgo_categoria": ["Bajo", "Medio", "Alto"]},
            labels={"s_riesgo_puntaje": "Puntaje S_riesgo", "s_riesgo_categoria": "Nivel de Riesgo"},
            title="Distribución Empírica del Índice Determinístico S_riesgo",
        )
        fig_hist.add_vline(x=2.0, line_dash="dot", line_color="#333333", annotation_text="Corte 2.0")
        fig_hist.add_vline(x=4.3, line_dash="dash", line_color="#B00020", annotation_text="Corte 4.3 (Alto)")
        st.plotly_chart(fig_hist, use_container_width=True)

    with c_r2:
        st.subheader("Alertas Operativas de Seguimiento Nominal (2.ª Dosis)")
        alert_counts = df_filt["alerta_2da_dosis"].value_counts().reset_index()
        alert_counts.columns = ["Estado de Seguimiento", "Registros"]
        fig_al = px.pie(
            alert_counts,
            names="Estado de Seguimiento",
            values="Registros",
            hole=0.45,
            color="Estado de Seguimiento",
            color_discrete_map={
                "SIN APLICACION: Captacion urgente": "#E76F51",
                "ALERTA: 2da dosis pendiente": "#F4A261",
                "COMPLETO (2 dosis)": "#2A9D8F",
            },
            title="Bandeja Nominal de Recaptación (Ventana Clínica 1–6 meses)",
        )
        st.plotly_chart(fig_al, use_container_width=True)
        st.caption(
            "Las alertas operativas orientan la recaptación nominal dentro de la ventana clínica (1 a 6 meses, "
            "sujeta a validación odontológica) y son independientes del cierre administrativo anual de la Ficha 10."
        )

# ==============================================================================
# TAB 5: MACHINE LEARNING Y SIMULADOR CLÍNICO INTERACTIVO
# ==============================================================================
with tab5:
    st.subheader("Comparación Predictiva: Índice Determinístico S_riesgo vs. Machine Learning")
    st.warning(
        "**Advertencia Científica:** Los modelos supervisados (`Regresión Logística`, `Random Forest`, `Gradient Boosting`) "
        "predicen la progresión longitudinal neta de caries ($\\Delta\\text{ceod} = \\text{ceod}_{t1} - \\text{ceod}_{t0} > 0$) "
        "en partición estricta por paciente (`80 %` entrenamiento / `20 %` prueba, sin fuga de `ceod_t1` ni `K02`). "
        "Los resultados provienen de datos sintéticos calibrados y **no constituyen validez clínica externa**."
    )

    st.dataframe(ml_comp_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("🧪 Simulador Interactivo: Estratificación S_riesgo vs. Probabilidad ML")
    st.caption("Ajuste el perfil basal del niño (t0) y el esquema preventivo para comparar la regla determinística frente al modelo Gradient Boosting.")

    s_col1, s_col2, s_col3 = st.columns(3)
    with s_col1:
        sim_ceod = st.slider("Índice ceod basal (t0)", min_value=0, max_value=20, value=3)
        sim_edad = st.slider("Edad del niño (meses)", min_value=6, max_value=83, value=36)
        sim_sexo = st.selectbox("Sexo", ["F", "M"])
    with s_col2:
        sim_ris = st.selectbox("RIS de atención", sorted(df_all["ris"].unique().tolist()))
        sim_cat = st.selectbox("Categoría del EESS", ["I-2", "I-3", "I-4"], index=1)
        sim_estrato = st.selectbox("Estrato de cobertura del EESS", ["Alta (>=50%)", "Baja (<50%)"], index=1)
    with s_col3:
        sim_dosis = st.radio("Dosis de Flúor Barniz D1206 aplicadas", [0, 1, 2], index=0, horizontal=True)
        sim_higiene = st.slider("Sesiones Instrucción Higiene Oral (D1330)", 0, 2, sim_dosis)
        sim_prof = st.slider("Sesiones Profilaxis Dental (D1110)", 0, 2, sim_dosis)
        sim_sell = st.slider("Sellantes aplicados (D1351)", 0, 4, 0)

    sample_row = pd.DataFrame([{
        "ceod_t0": sim_ceod,
        "edad_meses": sim_edad,
        "sexo": sim_sexo,
        "ris": sim_ris,
        "categoria_eess_norm": sim_cat,
        "estrato_cobertura_eess": sim_estrato,
        "dosis_fluor_barniz_D1206": sim_dosis,
        "higiene_oral_D1330": sim_higiene,
        "asesoria_nut_D1310": sim_dosis,
        "profilaxis_D1110": sim_prof,
        "sellantes_D1351": sim_sell,
    }])

    det_res = compute_cariogenic_risk(sample_row).iloc[0]
    pipe_a, pipe_b = fit_reference_simulators(df_all)
    prob_a = float(pipe_a.predict_proba(sample_row[["ceod_t0", "edad_meses", "sexo", "ris", "categoria_eess_norm", "estrato_cobertura_eess"]])[:, 1][0])
    prob_b = float(pipe_b.predict_proba(sample_row[[
        "ceod_t0", "edad_meses", "dosis_fluor_barniz_D1206",
        "higiene_oral_D1330", "asesoria_nut_D1310", "profilaxis_D1110", "sellantes_D1351",
        "sexo", "ris", "categoria_eess_norm", "estrato_cobertura_eess",
    ]])[:, 1][0])

    r1, r2, r3 = st.columns(3)
    r1.metric(
        "Puntaje Determinístico S_riesgo",
        f"{det_res['s_riesgo']:.2f} pts ({det_res['categoria']})",
        help="Regla lineal fija con cortes 2.0 y 4.3",
    )
    r2.metric(
        "Riesgo Basal ML (Sin intervención aún)",
        f"{prob_a * 100:.1f} %",
        help="Probabilidad de Δceod > 0 estimada solo con variables al ingreso t0 (Gradient Boosting Escenario A)",
    )
    r3.metric(
        f"Riesgo Post-Esquema ML ({sim_dosis} dosis D1206)",
        f"{prob_b * 100:.1f} %",
        delta=f"{(prob_b - prob_a) * 100:+.1f} pp vs. basal",
        delta_color="inverse",
        help="Probabilidad de Δceod > 0 incorporando la adherencia al paquete preventivo (Gradient Boosting Escenario B)",
    )

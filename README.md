# SVED-SBI — Sistema de Vigilancia Epidemiológica Digital en Salud Bucal Infantil

Prototipo tecnológico modular para la vigilancia epidemiológica de caries dental infantil (6 a 83 meses) y cobertura de aplicación tópica de flúor barniz al 5 % (CDT `D1206`) en los **107 establecimientos de salud (6 RIS, 13 distritos)** de la **DIRIS Lima Sur (2022–2026)**.

## Alcance Ético y Metodológico
- **Base de datos 100 % simulada calibrada:** Los 45 000 registros corresponden exclusivamente a simulación estadística calibrada seudoanonimizada (`id_paciente_anon`). No contiene historias clínicas ni identificadores de pacientes reales.
- **Composición de aseguramiento:** Los 45 000 registros simulados (2022–2026) corresponden íntegramente a población afiliada al **SIS** (`tipo_seguro = "SIS"`), excluyendo población de EsSalud para mantener homogéneos los denominadores de la Ficha Técnica N.º 10.
- **Separación entre asociación, determinismo y predicción:**
  - `S_riesgo` es un índice lineal determinístico de estratificación clínica (`Bajo`, `Medio`, `Alto`).
  - Los modelos de Machine Learning (`Regresión Logística`, `Random Forest`, `Gradient Boosting`) predicen de forma experimental la progresión longitudinal de caries (`Delta_ceod = ceod_t1 - ceod_t0 > 0`) evitando fuga de información de `ceod_t1` y `cie10_caries_K02`.

## Estructura del Proyecto
```text
sved-sbi/
├── config/                  # Parámetros normativos (settings.yaml/json) y contrato de esquema
├── data/
│   ├── raw/                 # Libro Excel maestro original intocable
│   └── processed/           # CSV plano, base v3 enriquecida y reportes JSON/CSV
├── docs/                    # Manual de Usuario, Memoria de Arquitectura y Resultados
├── src/
│   ├── ingestion/           # Carga controlada de Excel y construcción de esquema v3
│   ├── validation/          # Auditoría de calidad, dominios y fórmulas Excel
│   ├── risk_scoring/        # Puntaje Compuesto de Riesgo Cariogénico (S_riesgo)
│   ├── epidemiology/        # Indicadores OE1, OE2, OE3, Binomial Negativa y PSM
│   ├── indicators/          # Ficha Técnica N.° 10 MINSA 2026 (Fórmulas 1A paralelas y 1B)
│   ├── alerts/              # Reglas operativas de seguimiento de 2.ª dosis
│   └── machine_learning/    # Modelos supervisados de progresión y contraste con S_riesgo
├── tests/                   # Pruebas unitarias automatizadas con pytest
└── streamlit_app.py         # Tablero web interactivo con carga trimestral y padrón nominal
```

## Instalación y Ejecución Local (Windows / Visual Studio Code)
```bash
# 1. Crear y activar entorno virtual
python -m venv .venv
.venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar pruebas unitarias
pytest -v

# 4. Ejecutar pipeline analítico completo (ETL -> Validación -> Epidemiología -> Ficha 10 -> ML)
python run_pipeline.py

# 5. Ejecutar tablero web interactivo
streamlit run streamlit_app.py
```

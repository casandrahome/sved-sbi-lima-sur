#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
SCRIPT GENERADOR DE DATOS SINTÉTICOS CALIBRADOS — PROTOTIPO SVED-SBI (V1)
Sistema de Vigilancia Epidemiológica Digital en Salud Bucal Infantil
================================================================================
Contexto metodológico:
  - Ámbito territorial : DIRIS Lima Sur (6 RIS, 13 distritos, K = 107 EESS)
  - Población objetivo : Menores de 7 años (6 meses a 6 años, 11 meses y 29 días)
  - Horizonte temporal : Periodo 2022–2026 (N = 45,000 registros simulados)
  - Normativa clínica  : Ficha 10 MINSA (CDT D0150, D1330, D1310, D1110, D1351,
                         D1206) y clasificación diagnóstica CIE-10 (K02)
  - Reproducibilidad   : Semilla aleatoria fija (SEED = 2026)

Salidas generadas automáticamente:
  1. Base_Datos_Sinteticos_SVED_SBI_45000.csv  (matriz plana para ETL / ML)
  2. Base_Datos_Sinteticos_SVED_SBI_45000.xlsx (libro con 4 hojas analíticas:
     resumen_gerencial, base_datos_45000, catálago_107_EESS, Diccionario_Variables)

Nota ética:
  Este script genera exclusivamente registros sintéticos seudoanonimizados
  calibrados sobre parámetros epidemiológicos agregados, sin utilizar ni
  exponer datos personales de pacientes reales.
================================================================================
"""

import os
import numpy as np
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import CellIsRule
from openpyxl.chart import BarChart, LineChart, Reference

# ------------------------------------------------------------------------------
# 1. PARÁMETROS GLOBALES Y CATÁLOGO DE LOS 107 EESS (DIRIS LIMA SUR)
# ------------------------------------------------------------------------------
SEED = 2026
N_REGISTROS = 45000
MIN_REGISTROS_POR_EESS = 80

# Distribución anual calibrada (N = 45,000)
CONTEO_ANUAL = {
    2022: 8200,
    2023: 8650,
    2024: 9100,
    2025: 9450,
    2026: 9600,
}

# Distribución de adherencia anual al Flúor Barniz al 5% (CDT D1206)
# 0 dosis: 16,200 (36.0%) | 1 dosis: 15,300 (34.0%) | >=2 dosis: 13,500 (30.0%)
N_DOSIS_0 = 16200
N_DOSIS_1 = 15300

# Catálogo maestro de los 107 establecimientos de salud de la DIRIS Lima Sur
CATALOGO_107_EESS = [
    {
        "id_eess": "EESS_001",
        "cod_renipress": 5988,
        "ubigeo": "150104",
        "ris": "BCO-CHO-SCO",
        "distrito": "BARRANCO",
        "establecimiento": "CENTRO DE SALUD ALICIA LASTRES DE LA TORRE",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 338.0
    },
    {
        "id_eess": "EESS_002",
        "cod_renipress": 5989,
        "ubigeo": "150104",
        "ris": "BCO-CHO-SCO",
        "distrito": "BARRANCO",
        "establecimiento": "CENTRO DE SALUD GAUDENCIO BERNASCONI",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 528.0
    },
    {
        "id_eess": "EESS_003",
        "cod_renipress": 5999,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "CENTRO DE SALUD DELICIAS DE VILLA",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 614.0
    },
    {
        "id_eess": "EESS_004",
        "cod_renipress": 5990,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "CENTRO DE SALUD GUSTAVO LANATTA LUJAN",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 846.0
    },
    {
        "id_eess": "EESS_005",
        "cod_renipress": 6003,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "CENTRO DE SALUD TUPAC AMARU DE VILLA",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 714.0
    },
    {
        "id_eess": "EESS_006",
        "cod_renipress": 5998,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "CENTRO MATERNO INFANTIL BUENOS AIRES DE VILLA",
        "categoria": "I-4",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 747.0
    },
    {
        "id_eess": "EESS_007",
        "cod_renipress": 5991,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "CENTRO MATERNO INFANTIL DE SALUD VIRGEN DEL CARMEN",
        "categoria": "I-4",
        "estrato": "Baja (<50%)",
        "peso_eoc": 1116.0
    },
    {
        "id_eess": "EESS_008",
        "cod_renipress": 6000,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "CENTRO MATERNO INFANTIL SAN GENARO DE VILLA",
        "categoria": "I-4",
        "estrato": "Baja (<50%)",
        "peso_eoc": 935.0
    },
    {
        "id_eess": "EESS_009",
        "cod_renipress": 5992,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD ARMATAMBO",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 292.0
    },
    {
        "id_eess": "EESS_010",
        "cod_renipress": 6113,
        "ubigeo": "150133",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD DEFENSORES DE LIMA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 182.0
    },
    {
        "id_eess": "EESS_011",
        "cod_renipress": 6006,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD LOS INCAS",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 250.0
    },
    {
        "id_eess": "EESS_012",
        "cod_renipress": 6005,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD MATEO PUMACAHUA",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 374.0
    },
    {
        "id_eess": "EESS_013",
        "cod_renipress": 6008,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD NUEVA CALEDONIA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 245.0
    },
    {
        "id_eess": "EESS_014",
        "cod_renipress": 6004,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD SAN JUAN DE LA LIBERTAD",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 119.0
    },
    {
        "id_eess": "EESS_015",
        "cod_renipress": 5995,
        "ubigeo": "150140",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD SAN ROQUE",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 464.0
    },
    {
        "id_eess": "EESS_016",
        "cod_renipress": 6002,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD SANTA ISABEL DE VILLA",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 310.0
    },
    {
        "id_eess": "EESS_017",
        "cod_renipress": 6006,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD SANTA TERESA DE CHORRILLOS",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 250.0
    },
    {
        "id_eess": "EESS_018",
        "cod_renipress": 6007,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD VILLA VENTURO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 267.0
    },
    {
        "id_eess": "EESS_019",
        "cod_renipress": 6001,
        "ubigeo": "150108",
        "ris": "BCO-CHO-SCO",
        "distrito": "CHORRILLOS",
        "establecimiento": "PUESTO DE SALUD VISTA ALEGRE DE VILLA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 320.0
    },
    {
        "id_eess": "EESS_020",
        "cod_renipress": 5993,
        "ubigeo": "150140",
        "ris": "BCO-CHO-SCO",
        "distrito": "SANTIAGO DE SURCO",
        "establecimiento": "CENTRO DE SALUD SANTIAGO DE SURCO",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 2275.0
    },
    {
        "id_eess": "EESS_021",
        "cod_renipress": 6952,
        "ubigeo": "150140",
        "ris": "BCO-CHO-SCO",
        "distrito": "SANTIAGO DE SURCO",
        "establecimiento": "PUESTO DE SALUD LAS DUNAS",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 500.0
    },
    {
        "id_eess": "EESS_022",
        "cod_renipress": 6142,
        "ubigeo": "150143",
        "ris": "BCO-CHO-SCO",
        "distrito": "SANTIAGO DE SURCO",
        "establecimiento": "PUESTO DE SALUD LAS FLORES",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 617.0
    },
    {
        "id_eess": "EESS_023",
        "cod_renipress": 5996,
        "ubigeo": "150140",
        "ris": "BCO-CHO-SCO",
        "distrito": "SANTIAGO DE SURCO",
        "establecimiento": "PUESTO DE SALUD LOS VIÑEDOS DE SURCO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 617.0
    },
    {
        "id_eess": "EESS_024",
        "cod_renipress": 6080,
        "ubigeo": "150119",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "LURIN",
        "establecimiento": "CENTRO DE SALUD CLAS JULIO C. TELLO",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 780.0
    },
    {
        "id_eess": "EESS_025",
        "cod_renipress": 6081,
        "ubigeo": "150119",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "LURIN",
        "establecimiento": "CENTRO DE SALUD CLAS NUEVO LURIN",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 407.0
    },
    {
        "id_eess": "EESS_026",
        "cod_renipress": 6093,
        "ubigeo": "150119",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "LURIN",
        "establecimiento": "CENTRO DE SALUD CLAS VILLA LIBERTAD",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 142.0
    },
    {
        "id_eess": "EESS_027",
        "cod_renipress": 6082,
        "ubigeo": "150119",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "LURIN",
        "establecimiento": "CENTRO DE SALUD VILLA ALEJANDRO",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 531.0
    },
    {
        "id_eess": "EESS_028",
        "cod_renipress": 6079,
        "ubigeo": "150119",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "LURIN",
        "establecimiento": "CENTRO MATERNO INFANTIL DE LURIN",
        "categoria": "I-4",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 856.0
    },
    {
        "id_eess": "EESS_029",
        "cod_renipress": 6083,
        "ubigeo": "150119",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "LURIN",
        "establecimiento": "PUESTO DE SALUD BUENA VISTA",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 279.0
    },
    {
        "id_eess": "EESS_030",
        "cod_renipress": 16852,
        "ubigeo": "150119",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "LURIN",
        "establecimiento": "PUESTO DE SALUD MARTHA MILAGROS BAJA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 209.0
    },
    {
        "id_eess": "EESS_031",
        "cod_renipress": 6085,
        "ubigeo": "150124",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "PUCUSANA",
        "establecimiento": "CENTRO DE SALUD BENJAMIN DOIG",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 219.0
    },
    {
        "id_eess": "EESS_032",
        "cod_renipress": 6084,
        "ubigeo": "150124",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "PUCUSANA",
        "establecimiento": "CENTRO MATERNO INFANTIL PUCUSANA",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 311.0
    },
    {
        "id_eess": "EESS_033",
        "cod_renipress": 6086,
        "ubigeo": "150126",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "PUNTA HERMOSA",
        "establecimiento": "PUESTO DE SALUD DE PUNTA HERMOSA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 293.0
    },
    {
        "id_eess": "EESS_034",
        "cod_renipress": 6087,
        "ubigeo": "150127",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "PUNTA NEGRA",
        "establecimiento": "CENTRO DE SALUD PUNTA NEGRA",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 276.0
    },
    {
        "id_eess": "EESS_035",
        "cod_renipress": 6088,
        "ubigeo": "150129",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "SAN BARTOLO",
        "establecimiento": "CENTRO MATERNO INFANTIL SAN BARTOLO",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 453.0
    },
    {
        "id_eess": "EESS_036",
        "cod_renipress": 6089,
        "ubigeo": "150138",
        "ris": "LURIN Y BALNEARIOS",
        "distrito": "SANTA MARIA DEL MAR",
        "establecimiento": "PUESTO DE SALUD VILLA MERCEDES",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 40.0
    },
    {
        "id_eess": "EESS_037",
        "cod_renipress": 15075,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "CENTRO DE SALUD CLAS JUAN PABLO II",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 1096.0
    },
    {
        "id_eess": "EESS_038",
        "cod_renipress": 6092,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "CENTRO DE SALUD PORTADA DE MANCHAY",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 898.0
    },
    {
        "id_eess": "EESS_039",
        "cod_renipress": 6090,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "CENTRO MATERNO INFANTIL PACHACAMAC",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 700.0
    },
    {
        "id_eess": "EESS_040",
        "cod_renipress": 33187,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "PUESTO DE SALUD BELLA ESMERALDA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 90.0
    },
    {
        "id_eess": "EESS_041",
        "cod_renipress": 6101,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "PUESTO DE SALUD COLLANAC",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 942.0
    },
    {
        "id_eess": "EESS_042",
        "cod_renipress": 6102,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "PUESTO DE SALUD HUERTOS DE MANCHAY",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 510.0
    },
    {
        "id_eess": "EESS_043",
        "cod_renipress": 6091,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "PUESTO DE SALUD MANCHAY ALTO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 108.0
    },
    {
        "id_eess": "EESS_044",
        "cod_renipress": 6103,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "PUESTO DE SALUD PARQUES DE MANCHAY",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 143.0
    },
    {
        "id_eess": "EESS_045",
        "cod_renipress": 6097,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "PUESTO DE SALUD PICAPIEDRA",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 112.0
    },
    {
        "id_eess": "EESS_046",
        "cod_renipress": 6095,
        "ubigeo": "150123",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "PUESTO DE SALUD QUEBRADA VERDE",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 68.0
    },
    {
        "id_eess": "EESS_047",
        "cod_renipress": 16630,
        "ubigeo": "150143",
        "ris": "PACHACAMAC",
        "distrito": "PACHACAMAC",
        "establecimiento": "PUESTO DE SALUD TAMBO INGA",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 91.0
    },
    {
        "id_eess": "EESS_048",
        "cod_renipress": 6109,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "CENTRO DE SALUD JESUS PODEROSO",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 438.0
    },
    {
        "id_eess": "EESS_049",
        "cod_renipress": 6105,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "CENTRO DE SALUD LEONOR SAAVEDRA",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 665.0
    },
    {
        "id_eess": "EESS_050",
        "cod_renipress": 6115,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "CENTRO DE SALUD SAN JUAN DE MIRAFLORES",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 1465.0
    },
    {
        "id_eess": "EESS_051",
        "cod_renipress": 6122,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "CENTRO DE SALUD TRÉBOL AZUL",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 592.0
    },
    {
        "id_eess": "EESS_052",
        "cod_renipress": 6106,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "CENTRO DE SALUD VILLA SAN LUIS",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 858.0
    },
    {
        "id_eess": "EESS_053",
        "cod_renipress": 6104,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "CENTRO MATERNO INFANTIL MANUEL BARRETO",
        "categoria": "I-4",
        "estrato": "Baja (<50%)",
        "peso_eoc": 567.0
    },
    {
        "id_eess": "EESS_054",
        "cod_renipress": 6107,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "CENTRO MATERNO INFANTIL OLLANTAY",
        "categoria": "I-4",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 410.0
    },
    {
        "id_eess": "EESS_055",
        "cod_renipress": 6118,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD \"VILLA SOLIDARIDAD\"",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 439.0
    },
    {
        "id_eess": "EESS_056",
        "cod_renipress": 7645,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD 5 DE MAYO",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 191.0
    },
    {
        "id_eess": "EESS_057",
        "cod_renipress": 6114,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD 6 DE JULIO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 95.0
    },
    {
        "id_eess": "EESS_058",
        "cod_renipress": 23635,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD DESIDERIO MOSCOSO CASTILLO",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 119.0
    },
    {
        "id_eess": "EESS_059",
        "cod_renipress": 6010,
        "ubigeo": "150108",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD EL BRILLANTE",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 301.0
    },
    {
        "id_eess": "EESS_060",
        "cod_renipress": 6123,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD HÉROES DEL PACIFICO",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 136.0
    },
    {
        "id_eess": "EESS_061",
        "cod_renipress": 6872,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD JOSE MARIA ARGUEDAS",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 356.0
    },
    {
        "id_eess": "EESS_062",
        "cod_renipress": 6112,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD LA RINCONADA",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 235.0
    },
    {
        "id_eess": "EESS_063",
        "cod_renipress": 7434,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD LADERAS DE VILLA",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 228.0
    },
    {
        "id_eess": "EESS_064",
        "cod_renipress": 6163,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD LEONCIO PRADO",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 290.0
    },
    {
        "id_eess": "EESS_065",
        "cod_renipress": 13486,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD MARIANNE PREUSS DE STARK",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 87.0
    },
    {
        "id_eess": "EESS_066",
        "cod_renipress": 6117,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD PAMPAS DE SAN JUAN",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 239.0
    },
    {
        "id_eess": "EESS_067",
        "cod_renipress": 6120,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD PARAISO",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 192.0
    },
    {
        "id_eess": "EESS_068",
        "cod_renipress": 6119,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD RICARDO PALMA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 139.0
    },
    {
        "id_eess": "EESS_069",
        "cod_renipress": 6110,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD SAN FRANCISCO DE LA CRUZ",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 147.0
    },
    {
        "id_eess": "EESS_070",
        "cod_renipress": 6121,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD SANTA URSULA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 177.0
    },
    {
        "id_eess": "EESS_071",
        "cod_renipress": 6116,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD VALLE SHARON",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 515.0
    },
    {
        "id_eess": "EESS_072",
        "cod_renipress": 6108,
        "ubigeo": "150133",
        "ris": "SAN JUAN DE MIRAFLORES",
        "distrito": "SAN JUAN DE MIRAFLORES",
        "establecimiento": "PUESTO DE SALUD VIRGEN DEL BUEN PASO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 124.0
    },
    {
        "id_eess": "EESS_073",
        "cod_renipress": 6129,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "CENTRO DE SALUD BRISAS DE PACHACAMAC",
        "categoria": "i-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 449.0
    },
    {
        "id_eess": "EESS_074",
        "cod_renipress": 6128,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "CENTRO DE SALUD EDILBERTO RAMOS",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 234.0
    },
    {
        "id_eess": "EESS_075",
        "cod_renipress": 7278,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "CENTRO DE SALUD HEROES DEL CENEPA",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 203.0
    },
    {
        "id_eess": "EESS_076",
        "cod_renipress": 6125,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "CENTRO DE SALUD SAN MARTIN DE PORRES",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 951.0
    },
    {
        "id_eess": "EESS_077",
        "cod_renipress": 6124,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "CENTRO MATERNO INFANTIL CESAR LOPEZ SILVA",
        "categoria": "I-4",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 978.0
    },
    {
        "id_eess": "EESS_078",
        "cod_renipress": 6133,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "CENTRO MATERNO INFANTIL JUAN PABLO II",
        "categoria": "I-4",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 1091.0
    },
    {
        "id_eess": "EESS_079",
        "cod_renipress": 6132,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "CENTRO MATERNO INFANTIL SAN JOSE",
        "categoria": "I-4",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 825.0
    },
    {
        "id_eess": "EESS_080",
        "cod_renipress": 6137,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "PUESTO DE SALUD CRISTO SALVADOR",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 439.0
    },
    {
        "id_eess": "EESS_081",
        "cod_renipress": 6139,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "PUESTO DE SALUD OASIS DE VILLA",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 256.0
    },
    {
        "id_eess": "EESS_082",
        "cod_renipress": 6127,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "PUESTO DE SALUD PACHACAMAC",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 508.0
    },
    {
        "id_eess": "EESS_083",
        "cod_renipress": 6126,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "PUESTO DE SALUD PRINCIPE DE ASTURIAS",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 420.0
    },
    {
        "id_eess": "EESS_084",
        "cod_renipress": 6130,
        "ubigeo": "150142",
        "ris": "VILLA EL SALVADOR",
        "distrito": "VILLA EL SALVADOR",
        "establecimiento": "PUESTO DE SALUD VIRGEN DE LA ASUNCION",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 268.0
    },
    {
        "id_eess": "EESS_085",
        "cod_renipress": 6140,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "CENTRO DE SALUD NUEVA ESPERANZA",
        "categoria": "I-3",
        "estrato": "Baja (<50%)",
        "peso_eoc": 519.0
    },
    {
        "id_eess": "EESS_086",
        "cod_renipress": 5997,
        "ubigeo": "150140",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "CENTRO DE SALUD VIRGEN DE LOURDES",
        "categoria": "I-3",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 258.0
    },
    {
        "id_eess": "EESS_087",
        "cod_renipress": 6153,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "CENTRO MATERNO INFANTIL DANIEL ALCIDES CARRION",
        "categoria": "I-4",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 1137.0
    },
    {
        "id_eess": "EESS_088",
        "cod_renipress": 6152,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "CENTRO MATERNO INFANTIL JOSE CARLOS MARIATEGUI",
        "categoria": "I-4",
        "estrato": "Baja (<50%)",
        "peso_eoc": 989.0
    },
    {
        "id_eess": "EESS_089",
        "cod_renipress": 6141,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "CENTRO MATERNO INFANTIL JOSE GALVEZ",
        "categoria": "I-4",
        "estrato": "Baja (<50%)",
        "peso_eoc": 953.0
    },
    {
        "id_eess": "EESS_090",
        "cod_renipress": 6164,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "CENTRO MATERNO INFANTIL TABLADA DE LURIN",
        "categoria": "I-4",
        "estrato": "Baja (<50%)",
        "peso_eoc": 1062.0
    },
    {
        "id_eess": "EESS_091",
        "cod_renipress": 6151,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "CENTRO MATERNO INFANTIL VILLA MARIA DEL TRIUNFO",
        "categoria": "I-4",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 1611.0
    },
    {
        "id_eess": "EESS_092",
        "cod_renipress": 6098,
        "ubigeo": "150123",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD 12 DE JUNIO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 80.0
    },
    {
        "id_eess": "EESS_093",
        "cod_renipress": 6157,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD BUENOS AIRES",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 388.0
    },
    {
        "id_eess": "EESS_094",
        "cod_renipress": 12847,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD CIUDAD DE GOSEN",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 230.0
    },
    {
        "id_eess": "EESS_095",
        "cod_renipress": 6149,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD DAVID GUERRERO DUARTE",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 197.0
    },
    {
        "id_eess": "EESS_096",
        "cod_renipress": 17440,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD JUAN CARLOS SOBERON",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 148.0
    },
    {
        "id_eess": "EESS_097",
        "cod_renipress": 6160,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD MICAELA BASTIDAS",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 356.0
    },
    {
        "id_eess": "EESS_098",
        "cod_renipress": 6146,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD MODULO I",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 279.0
    },
    {
        "id_eess": "EESS_099",
        "cod_renipress": 6143,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD NUEVA ESPERANZA ALTA",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 278.0
    },
    {
        "id_eess": "EESS_100",
        "cod_renipress": 6145,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD NUEVO PROGRESO",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 197.0
    },
    {
        "id_eess": "EESS_101",
        "cod_renipress": 9565,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD PARAISO ALTO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 234.0
    },
    {
        "id_eess": "EESS_102",
        "cod_renipress": 6154,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD SANTA ROSA DE BELEN",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 193.0
    },
    {
        "id_eess": "EESS_103",
        "cod_renipress": 6150,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD SANTA ROSA LAS CONCHITAS",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 259.0
    },
    {
        "id_eess": "EESS_104",
        "cod_renipress": 6161,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD TORRES DE MELGAR",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 97.0
    },
    {
        "id_eess": "EESS_105",
        "cod_renipress": 6159,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD VALLE ALTO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 528.0
    },
    {
        "id_eess": "EESS_106",
        "cod_renipress": 6156,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD VALLE BAJO",
        "categoria": "I-2",
        "estrato": "Alta (>=50%)",
        "peso_eoc": 251.0
    },
    {
        "id_eess": "EESS_107",
        "cod_renipress": 6158,
        "ubigeo": "150143",
        "ris": "VILLA MARIA DEL TRIUNFO",
        "distrito": "VILLA MARIA DEL TRIUNFO",
        "establecimiento": "PUESTO DE SALUD VILLA LIMATAMBO",
        "categoria": "I-2",
        "estrato": "Baja (<50%)",
        "peso_eoc": 192.0
    }
]


def generar_base_sintetica(seed: int = SEED, n_total: int = N_REGISTROS) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Genera el DataFrame calibrado de 45,000 registros y el catálogo de 107 EESS."""
    np.random.seed(seed)

    eess = pd.DataFrame(CATALOGO_107_EESS)
    k_eess = len(eess)

    # 1. Asignación territorial garantizando cobertura en los 107 EESS
    remanente = n_total - (k_eess * MIN_REGISTROS_POR_EESS)
    pesos = np.sqrt(eess["peso_eoc"].clip(lower=40).values)
    pesos = pesos / pesos.sum()
    conteos_eess = np.full(k_eess, MIN_REGISTROS_POR_EESS) + np.random.multinomial(remanente, pesos)

    idx_eess = np.concatenate([np.full(c, i) for i, c in enumerate(conteos_eess)])
    np.random.shuffle(idx_eess)
    eess_asignado = eess.iloc[idx_eess].reset_index(drop=True)

    # 2. Asignación cronológica (2022–2026) y estacionalidad mensual
    anios = np.concatenate([np.full(cnt, yr) for yr, cnt in CONTEO_ANUAL.items()])
    np.random.shuffle(anios)

    prob_meses = np.array([0.06, 0.06, 0.08, 0.16, 0.15, 0.13, 0.10, 0.07, 0.07, 0.06, 0.04, 0.02])
    prob_meses = prob_meses / prob_meses.sum()
    meses = np.random.choice(np.arange(1, 13), size=n_total, p=prob_meses)

    # 3. Variables demográficas (6 a 83 meses -> Ficha 10 MINSA)
    es_grupo_1 = np.random.rand(n_total) < 0.26
    edad_meses = np.where(
        es_grupo_1,
        np.random.randint(6, 24, size=n_total),
        np.random.randint(24, 84, size=n_total),
    )
    grupo_etario_f10 = np.where(
        edad_meses < 24,
        "GRUPO01: DE 06M A 01A11M29D",
        "GRUPO02: DE 02A A 06A11M29D",
    )
    sexo = np.random.choice(["F", "M"], size=n_total, p=[0.495, 0.505])

    # 4. Adherencia anual al Flúor Barniz al 5% (CDT D1206)
    es_estrato_alto = eess_asignado["estrato"].values == "Alta (>=50%)"
    puntaje_cobertura = (
        (anios - 2024) * 0.72
        + np.where(es_estrato_alto, 1.35, -0.55)
        + np.random.normal(0, 0.75, size=n_total)
    )
    orden = np.argsort(puntaje_cobertura)
    dosis_fluor = np.zeros(n_total, dtype=int)
    dosis_fluor[orden[N_DOSIS_0 : N_DOSIS_0 + N_DOSIS_1]] = 1
    dosis_fluor[orden[N_DOSIS_0 + N_DOSIS_1 :]] = 2

    esquema_adherencia = np.select(
        [dosis_fluor == 0, dosis_fluor == 1, dosis_fluor >= 2],
        [
            "Sin aplicacion (0 dosis)",
            "Esquema parcial (1 dosis)",
            "Esquema completo (>=2 dosis)",
        ],
        default="Sin aplicacion (0 dosis)",
    )

    # 5. Procedimientos estomatológicos complementarios (Ficha 10 MINSA)
    atencion_D0150 = np.ones(n_total, dtype=int)
    higiene_oral = np.where(
        dosis_fluor == 2,
        2,
        np.where(
            dosis_fluor == 1,
            np.random.choice([1, 2], size=n_total, p=[0.75, 0.25]),
            np.random.choice([0, 1], size=n_total, p=[0.65, 0.35]),
        ),
    )
    asesoria_nut = np.where(
        dosis_fluor == 2,
        2,
        np.where(
            dosis_fluor == 1,
            np.random.choice([1, 2], size=n_total, p=[0.78, 0.22]),
            np.random.choice([0, 1], size=n_total, p=[0.68, 0.32]),
        ),
    )
    profilaxis_dental = np.where(
        dosis_fluor == 2,
        2,
        np.where(
            dosis_fluor == 1,
            np.random.choice([1, 2], size=n_total, p=[0.80, 0.20]),
            np.random.choice([0, 1], size=n_total, p=[0.72, 0.28]),
        ),
    )
    sellantes_D1351 = np.where(
        edad_meses < 24,
        0,
        np.where(
            dosis_fluor == 2,
            np.random.choice([0, 1, 2, 3, 4], size=n_total, p=[0.25, 0.15, 0.30, 0.15, 0.15]),
            np.where(dosis_fluor == 1, np.random.choice([0, 1, 2], size=n_total, p=[0.65, 0.20, 0.15]), 0),
        ),
    )

    cumplimiento_ficha10 = np.where(
        (dosis_fluor >= 2) & (higiene_oral >= 2) & (asesoria_nut >= 2) & (profilaxis_dental >= 2),
        "CUMPLE",
        "NO CUMPLE",
    )

    alerta_2da_dosis = np.select(
        [dosis_fluor == 2, dosis_fluor == 1, dosis_fluor == 0],
        [
            "COMPLETO (2 dosis)",
            "ALERTA: 2da dosis pendiente",
            "SIN APLICACION: Captacion urgente",
        ],
        default="SIN APLICACION: Captacion urgente",
    )

    # 6. Severidad clínica (índice ceod t0 -> t1) y diagnóstico CIE-10 K02
    prob_caries = (
        0.70
        + np.where(es_estrato_alto, -0.11, 0.11)
        + (2024 - anios) * 0.042
        + np.where(dosis_fluor == 0, 0.10, np.where(dosis_fluor == 1, 0.01, -0.09))
        + ((edad_meses - 45) / 80.0) * 0.07
    )
    prob_caries = np.clip(prob_caries, 0.20, 0.96)
    cie10_caries_K02 = (np.random.rand(n_total) < prob_caries).astype(int)

    ceod_t1 = np.zeros(n_total, dtype=int)
    medias_objetivo = {0: 5.25, 1: 4.21, 2: 3.30}
    medianas_objetivo = {0: 5, 1: 4, 2: 3}

    for d_val in [0, 1, 2]:
        mask_d = dosis_fluor == d_val
        mask_pos = mask_d & (cie10_caries_K02 == 1)
        n_d = mask_d.sum()
        n_pos = mask_pos.sum()

        media_pos_req = (medias_objetivo[d_val] * n_d) / max(n_pos, 1)
        mu_nb = max(media_pos_req - 1.0, 0.5)
        shape_r = 4.5 if d_val == 0 else (5.0 if d_val == 1 else 6.0)
        tasa_gamma = np.random.gamma(shape=shape_r, scale=mu_nb / shape_r, size=n_pos)
        ceod_t1[mask_pos] = np.clip(1 + np.random.poisson(tasa_gamma), 1, 18)

        grp_vals = ceod_t1[mask_d]
        for _ in range(20):
            cur_med = np.median(grp_vals)
            cur_mean = grp_vals.mean()
            if cur_med < medianas_objetivo[d_val]:
                cand = np.where((grp_vals > 0) & (grp_vals <= medianas_objetivo[d_val]))[0]
                if len(cand) > 0:
                    pick = np.random.choice(cand, size=min(len(cand), max(50, int(0.05 * n_d))), replace=False)
                    grp_vals[pick] += 1
            elif cur_med > medianas_objetivo[d_val]:
                cand = np.where(grp_vals >= medianas_objetivo[d_val])[0]
                if len(cand) > 0:
                    pick = np.random.choice(cand, size=min(len(cand), max(50, int(0.05 * n_d))), replace=False)
                    grp_vals[pick] = np.maximum(grp_vals[pick] - 1, 1)

            if abs(cur_mean - medias_objetivo[d_val]) > 0.02:
                if cur_mean < medias_objetivo[d_val]:
                    cand = np.where((grp_vals > 0) & (grp_vals < 16))[0]
                    pick = np.random.choice(
                        cand, size=min(len(cand), int(abs(medias_objetivo[d_val] - cur_mean) * n_d * 0.6)), replace=False
                    )
                    grp_vals[pick] += 1
                else:
                    cand = np.where(grp_vals > 1)[0]
                    pick = np.random.choice(
                        cand, size=min(len(cand), int(abs(medias_objetivo[d_val] - cur_mean) * n_d * 0.6)), replace=False
                    )
                    grp_vals[pick] -= 1
        ceod_t1[mask_d] = grp_vals

    incremento = np.where(
        (dosis_fluor == 0) & (ceod_t1 > 0),
        np.random.choice([0, 1, 2], size=n_total, p=[0.30, 0.50, 0.20]),
        np.where((dosis_fluor == 1) & (ceod_t1 > 0), np.random.choice([0, 1], size=n_total, p=[0.60, 0.40]), 0),
    )
    ceod_t0 = np.clip(ceod_t1 - incremento, 0, 18)

    # 7. Estratificación predictiva de referencia (Machine Learning)
    puntaje_riesgo = (
        ceod_t0 * 0.55
        + np.where(dosis_fluor == 0, 2.0, np.where(dosis_fluor == 1, 0.9, -0.7))
        + np.where(es_estrato_alto, -0.4, 0.8)
        + ((edad_meses - 6) / 77.0) * 0.7
    )
    riesgo_cariogenico_ml = np.select(
        [puntaje_riesgo < 2.0, (puntaje_riesgo >= 2.0) & (puntaje_riesgo < 4.3), puntaje_riesgo >= 4.3],
        ["Bajo", "Medio", "Alto"],
        default="Medio",
    )

    df = pd.DataFrame(
        {
            "id_registro": [f"REG_{i+1:05d}" for i in range(n_total)],
            "id_paciente_anon": [f"PAC_{i+1:05d}" for i in range(n_total)],
            "anio_atencion": anios,
            "mes_atencion": meses,
            "diris": "LIMA SUR",
            "ris": eess_asignado["ris"].values,
            "ubigeo": eess_asignado["ubigeo"].values,
            "distrito": eess_asignado["distrito"].values,
            "id_eess": eess_asignado["id_eess"].values,
            "cod_renipress": eess_asignado["cod_renipress"].values,
            "establecimiento": eess_asignado["establecimiento"].values,
            "categoria_eess": eess_asignado["categoria"].values,
            "estrato_cobertura_eess": eess_asignado["estrato"].values,
            "edad_meses": edad_meses,
            "grupo_etario_f10": grupo_etario_f10,
            "sexo": sexo,
            "atencion_D0150": atencion_D0150,
            "higiene_oral_D1330": higiene_oral,
            "asesoria_nut_D1310": asesoria_nut,
            "profilaxis_D1110": profilaxis_dental,
            "sellantes_D1351": sellantes_D1351,
            "dosis_fluor_barniz_D1206": dosis_fluor,
            "esquema_adherencia": esquema_adherencia,
            "cumplimiento_ficha10": cumplimiento_ficha10,
            "alerta_2da_dosis": alerta_2da_dosis,
            "cie10_caries_K02": cie10_caries_K02,
            "ceod_t0": ceod_t0,
            "ceod_t1": ceod_t1,
            "riesgo_cariogenico_ml": riesgo_cariogenico_ml,
        }
    )

    df = df.sort_values(by=["anio_atencion", "mes_atencion", "ris", "id_eess"]).reset_index(drop=True)
    df["id_registro"] = [f"REG_{i+1:05d}" for i in range(n_total)]
    return df, eess


def exportar_excel_estilizado(df: pd.DataFrame, eess: pd.DataFrame, ruta_salida: str) -> None:
    """Exporta el libro Excel con 4 hojas: resumen_gerencial, base_datos_45000, catálago_107_EESS y Diccionario_Variables."""
    wb = openpyxl.Workbook()
    n_rows = len(df)

    NAVY_HEADER = "1B365D"
    TEAL_SUB = "2C5E7A"
    ZEBRA_FILL = "F4F7FA"
    KPI_BG = "EDF3F8"
    BORDER_COLOR = "D0D7DE"

    GREEN_FILL = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    GREEN_FONT = Font(name="Calibri", size=10, bold=True, color="166534")
    AMBER_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    AMBER_FONT = Font(name="Calibri", size=10, bold=True, color="92400E")
    RED_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
    RED_FONT = Font(name="Calibri", size=10, bold=True, color="991B1B")

    header_fill = PatternFill(start_color=NAVY_HEADER, end_color=NAVY_HEADER, fill_type="solid")
    sub_fill = PatternFill(start_color=TEAL_SUB, end_color=TEAL_SUB, fill_type="solid")
    zebra = PatternFill(start_color=ZEBRA_FILL, end_color=ZEBRA_FILL, fill_type="solid")
    kpi_fill = PatternFill(start_color=KPI_BG, end_color=KPI_BG, fill_type="solid")

    font_title = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
    font_subtitle = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
    font_sec = Font(name="Calibri", size=11, bold=True, color=NAVY_HEADER)
    font_hdr = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_data = Font(name="Calibri", size=10, color="1E293B")
    font_bold = Font(name="Calibri", size=10, bold=True, color="1E293B")
    font_kpi_lbl = Font(name="Calibri", size=9, bold=True, color="475569")
    font_kpi_val = Font(name="Calibri", size=16, bold=True, color=NAVY_HEADER)

    thin_side = Side(style="thin", color=BORDER_COLOR)
    med_navy = Side(style="medium", color=NAVY_HEADER)
    border_cell = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    border_total = Border(top=thin_side, bottom=med_navy, left=thin_side, right=thin_side)

    # --------------------------------------------------------------------------
    # HOJA 1: resumen_gerencial
    # --------------------------------------------------------------------------
    ws_res = wb.active
    ws_res.title = "resumen_gerencial"
    ws_res.views.sheetView[0].showGridLines = True

    ws_res.merge_cells("A1:K1")
    ws_res["A1"] = "SISTEMA DE VIGILANCIA EPIDEMIOLÓGICA DIGITAL EN SALUD BUCAL INFANTIL (SVED-SBI) — DIRIS LIMA SUR"
    ws_res["A1"].font = font_title
    ws_res["A1"].fill = header_fill
    ws_res["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_res.row_dimensions[1].height = 30

    ws_res.merge_cells("A2:K2")
    ws_res["A2"] = f"Base de Datos Sintéticos Calibrada (N = {n_rows:,} registros | K = 107 EESS | Periodo 2022–2026 | Ficha 10 MINSA & CIE-10 K02)"
    ws_res["A2"].font = font_subtitle
    ws_res["A2"].fill = sub_fill
    ws_res["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_res.row_dimensions[2].height = 20

    kpis = [
        ("A", "B", "TOTAL REGISTROS SIMULADOS", f"=COUNTA(base_datos_45000!A2:A{n_rows+1})", "#,##0"),
        ("C", "D", "ESTABLECIMIENTOS (EESS)", "=COUNTA('catálago_107_EESS'!A5:A111)", "#,##0"),
        ("E", "F", "CUMPLIMIENTO FICHA 10 (%)", f'=COUNTIF(base_datos_45000!X2:X{n_rows+1},"CUMPLE")/COUNTA(base_datos_45000!A2:A{n_rows+1})', "0.0%"),
        ("G", "H", "PREVALENCIA CARIES K02 (%)", f"=AVERAGE(base_datos_45000!Z2:Z{n_rows+1})", "0.0%"),
        ("I", "J", "ÍNDICE ceod PROMEDIO (t1)", f"=AVERAGE(base_datos_45000!AB2:AB{n_rows+1})", "0.00"),
    ]
    ws_res.row_dimensions[4].height = 18
    ws_res.row_dimensions[5].height = 26
    for c1, c2, lbl, formula, num_fmt in kpis:
        ws_res.merge_cells(f"{c1}4:{c2}4")
        ws_res.merge_cells(f"{c1}5:{c2}5")
        ws_res[f"{c1}4"] = lbl
        ws_res[f"{c1}4"].font = font_kpi_lbl
        ws_res[f"{c1}4"].fill = kpi_fill
        ws_res[f"{c1}4"].alignment = Alignment(horizontal="center", vertical="center")
        ws_res[f"{c1}5"] = formula
        ws_res[f"{c1}5"].font = font_kpi_val
        ws_res[f"{c1}5"].fill = kpi_fill
        ws_res[f"{c1}5"].number_format = num_fmt
        ws_res[f"{c1}5"].alignment = Alignment(horizontal="center", vertical="center")
        for r in [4, 5]:
            for col_let in [c1, c2]:
                ws_res[f"{col_let}{r}"].border = border_cell

    # Tabla 1: Distribución por RIS
    ws_res["A7"] = "1. DISTRIBUCIÓN TERRITORIAL POR RED INTEGRADA DE SALUD (RIS — DIRIS LIMA SUR)"
    ws_res["A7"].font = font_sec

    headers_ris = ["RIS (DIRIS Lima Sur)", "Registros (n)", "% Participación", "Esquema ≥2 Dosis (%)", "Cumple Ficha 10 (%)", "Prevalencia Caries (%)", "ceod Medio (t1)"]
    ws_res.row_dimensions[8].height = 24
    for idx, h in enumerate(headers_ris, start=1):
        cell = ws_res.cell(row=8, column=idx, value=h)
        cell.font = font_hdr
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center" if idx > 1 else "left", vertical="center", wrap_text=True)
        cell.border = border_cell

    ris_list = ["BCO-CHO-SCO", "VILLA MARIA DEL TRIUNFO", "SAN JUAN DE MIRAFLORES", "VILLA EL SALVADOR", "LURIN Y BALNEARIOS", "PACHACAMAC"]
    for i, ris_name in enumerate(ris_list):
        r = 9 + i
        ws_res.row_dimensions[r].height = 20
        ws_res.cell(row=r, column=1, value=ris_name).alignment = Alignment(horizontal="left", vertical="center")
        ws_res.cell(row=r, column=2, value=f'=COUNTIF(base_datos_45000!$F$2:$F${n_rows+1}, A{r})').number_format = "#,##0"
        ws_res.cell(row=r, column=3, value=f"=B{r}/$B$15").number_format = "0.0%"
        ws_res.cell(row=r, column=4, value=f'=COUNTIFS(base_datos_45000!$F$2:$F${n_rows+1}, A{r}, base_datos_45000!$V$2:$V${n_rows+1}, ">=2")/B{r}').number_format = "0.0%"
        ws_res.cell(row=r, column=5, value=f'=COUNTIFS(base_datos_45000!$F$2:$F${n_rows+1}, A{r}, base_datos_45000!$X$2:$X${n_rows+1}, "CUMPLE")/B{r}').number_format = "0.0%"
        ws_res.cell(row=r, column=6, value=f"=AVERAGEIF(base_datos_45000!$F$2:$F${n_rows+1}, A{r}, base_datos_45000!$Z$2:$Z${n_rows+1})").number_format = "0.0%"
        ws_res.cell(row=r, column=7, value=f"=AVERAGEIF(base_datos_45000!$F$2:$F${n_rows+1}, A{r}, base_datos_45000!$AB$2:$AB${n_rows+1})").number_format = "0.00"
        for c in range(1, 8):
            cell = ws_res.cell(row=r, column=c)
            cell.font = font_data
            cell.border = border_cell
            if c > 1:
                cell.alignment = Alignment(horizontal="right", vertical="center")
            if i % 2 == 1:
                cell.fill = zebra

    ws_res.row_dimensions[15].height = 22
    ws_res.cell(row=15, column=1, value="TOTAL DIRIS LIMA SUR")
    ws_res.cell(row=15, column=2, value="=SUM(B9:B14)").number_format = "#,##0"
    ws_res.cell(row=15, column=3, value="=SUM(C9:C14)").number_format = "0.0%"
    ws_res.cell(row=15, column=4, value=f'=COUNTIF(base_datos_45000!$V$2:$V${n_rows+1}, ">=2")/B15').number_format = "0.0%"
    ws_res.cell(row=15, column=5, value=f'=COUNTIF(base_datos_45000!$X$2:$X${n_rows+1}, "CUMPLE")/B15').number_format = "0.0%"
    ws_res.cell(row=15, column=6, value=f"=AVERAGE(base_datos_45000!$Z$2:$Z${n_rows+1})").number_format = "0.0%"
    ws_res.cell(row=15, column=7, value=f"=AVERAGE(base_datos_45000!$AB$2:$AB${n_rows+1})").number_format = "0.00"
    for c in range(1, 8):
        cell = ws_res.cell(row=15, column=c)
        cell.font = font_bold
        cell.fill = kpi_fill
        cell.border = border_total
        if c > 1:
            cell.alignment = Alignment(horizontal="right", vertical="center")

    # Tabla 2: Adherencia al Flúor Barniz 5% (OE1)
    ws_res["A17"] = "2. SEVERIDAD CLÍNICA (ceod) POR ESQUEMA DE ADHERENCIA AL FLÚOR BARNIZ 5% (OE1)"
    ws_res["A17"].font = font_sec

    headers_adh = ["Esquema Anual (CDT D1206)", "Registros (n)", "% Muestra", "ceod Basal (t0)", "ceod Desenlace (t1)", "Prevalencia Caries (%)", "Estado de Alerta Operativa"]
    ws_res.row_dimensions[18].height = 24
    for idx, h in enumerate(headers_adh, start=1):
        cell = ws_res.cell(row=18, column=idx, value=h)
        cell.font = font_hdr
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center" if idx > 1 else "left", vertical="center", wrap_text=True)
        cell.border = border_cell

    adh_rows = [
        ("Sin aplicacion (0 dosis)", "SIN APLICACION: Captacion urgente"),
        ("Esquema parcial (1 dosis)", "ALERTA: 2da dosis pendiente"),
        ("Esquema completo (>=2 dosis)", "COMPLETO (2 dosis)"),
    ]
    for i, (esq, alerta_lbl) in enumerate(adh_rows):
        r = 19 + i
        ws_res.row_dimensions[r].height = 20
        ws_res.cell(row=r, column=1, value=esq)
        ws_res.cell(row=r, column=2, value=f'=COUNTIF(base_datos_45000!$W$2:$W${n_rows+1}, A{r})').number_format = "#,##0"
        ws_res.cell(row=r, column=3, value=f"=B{r}/$B$22").number_format = "0.0%"
        ws_res.cell(row=r, column=4, value=f"=AVERAGEIF(base_datos_45000!$W$2:$W${n_rows+1}, A{r}, base_datos_45000!$AA$2:$AA${n_rows+1})").number_format = "0.00"
        ws_res.cell(row=r, column=5, value=f"=AVERAGEIF(base_datos_45000!$W$2:$W${n_rows+1}, A{r}, base_datos_45000!$AB$2:$AB${n_rows+1})").number_format = "0.00"
        ws_res.cell(row=r, column=6, value=f"=AVERAGEIF(base_datos_45000!$W$2:$W${n_rows+1}, A{r}, base_datos_45000!$Z$2:$Z${n_rows+1})").number_format = "0.0%"
        ws_res.cell(row=r, column=7, value=alerta_lbl).alignment = Alignment(horizontal="center", vertical="center")
        for c in range(1, 8):
            cell = ws_res.cell(row=r, column=c)
            cell.font = font_data
            cell.border = border_cell
            if 2 <= c <= 6:
                cell.alignment = Alignment(horizontal="right", vertical="center")

    ws_res.row_dimensions[22].height = 22
    ws_res.cell(row=22, column=1, value="TOTAL COHORTE")
    ws_res.cell(row=22, column=2, value="=SUM(B19:B21)").number_format = "#,##0"
    ws_res.cell(row=22, column=3, value="=SUM(C19:C21)").number_format = "0.0%"
    ws_res.cell(row=22, column=4, value=f"=AVERAGE(base_datos_45000!$AA$2:$AA${n_rows+1})").number_format = "0.00"
    ws_res.cell(row=22, column=5, value=f"=AVERAGE(base_datos_45000!$AB$2:$AB${n_rows+1})").number_format = "0.00"
    ws_res.cell(row=22, column=6, value=f"=AVERAGE(base_datos_45000!$Z$2:$Z${n_rows+1})").number_format = "0.0%"
    ws_res.cell(row=22, column=7, value="3 niveles operativos").alignment = Alignment(horizontal="center", vertical="center")
    for c in range(1, 8):
        cell = ws_res.cell(row=22, column=c)
        cell.font = font_bold
        cell.fill = kpi_fill
        cell.border = border_total
        if 2 <= c <= 6:
            cell.alignment = Alignment(horizontal="right", vertical="center")

    # Tabla 3: Evolución Longitudinal 2022–2026 (OE3)
    ws_res["A24"] = "3. EVOLUCIÓN LONGITUDINAL QUINQUENAL DE COBERTURA Y CARIES INFANTIL (2022–2026 — OE3)"
    ws_res["A24"].font = font_sec

    headers_yr = ["Año", "Atenciones (n)", "≥1 Dosis Flúor (%)", "Esquema ≥2 Dosis (%)", "Prevalencia Caries (%)", "ceod Medio (t1)", "Riesgo Alto ML (%)"]
    ws_res.row_dimensions[25].height = 24
    for idx, h in enumerate(headers_yr, start=1):
        cell = ws_res.cell(row=25, column=idx, value=h)
        cell.font = font_hdr
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_cell

    for i, yr in enumerate([2022, 2023, 2024, 2025, 2026]):
        r = 26 + i
        ws_res.row_dimensions[r].height = 20
        ws_res.cell(row=r, column=1, value=yr).alignment = Alignment(horizontal="center", vertical="center")
        ws_res.cell(row=r, column=2, value=f"=COUNTIF(base_datos_45000!$C$2:$C${n_rows+1}, A{r})").number_format = "#,##0"
        ws_res.cell(row=r, column=3, value=f'=COUNTIFS(base_datos_45000!$C$2:$C${n_rows+1}, A{r}, base_datos_45000!$V$2:$V${n_rows+1}, ">=1")/B{r}').number_format = "0.0%"
        ws_res.cell(row=r, column=4, value=f'=COUNTIFS(base_datos_45000!$C$2:$C${n_rows+1}, A{r}, base_datos_45000!$V$2:$V${n_rows+1}, ">=2")/B{r}').number_format = "0.0%"
        ws_res.cell(row=r, column=5, value=f"=AVERAGEIF(base_datos_45000!$C$2:$C${n_rows+1}, A{r}, base_datos_45000!$Z$2:$Z${n_rows+1})").number_format = "0.0%"
        ws_res.cell(row=r, column=6, value=f"=AVERAGEIF(base_datos_45000!$C$2:$C${n_rows+1}, A{r}, base_datos_45000!$AB$2:$AB${n_rows+1})").number_format = "0.00"
        ws_res.cell(row=r, column=7, value=f'=COUNTIFS(base_datos_45000!$C$2:$C${n_rows+1}, A{r}, base_datos_45000!$AC$2:$AC${n_rows+1}, "Alto")/B{r}').number_format = "0.0%"
        for c in range(1, 8):
            cell = ws_res.cell(row=r, column=c)
            cell.font = font_data
            cell.border = border_cell
            if c > 1:
                cell.alignment = Alignment(horizontal="right", vertical="center")
            if i % 2 == 1:
                cell.fill = zebra

    chart1 = BarChart()
    chart1.type = "col"
    chart1.style = 10
    chart1.title = "Atenciones Simuladas por RIS (DIRIS Lima Sur)"
    chart1.y_axis.title = "Registros (n)"
    chart1.x_axis.title = "RIS"
    data1 = Reference(ws_res, min_col=2, min_row=8, max_row=14)
    cats1 = Reference(ws_res, min_col=1, min_row=9, max_row=14)
    chart1.add_data(data1, titles_from_data=True)
    chart1.set_categories(cats1)
    chart1.legend = None
    chart1.width = 14
    chart1.height = 8
    ws_res.add_chart(chart1, "I7")

    chart2 = LineChart()
    chart2.style = 10
    chart2.title = "Tendencia Longitudinal: Cobertura ≥2 Dosis vs. Caries (2022–2026)"
    chart2.y_axis.title = "Porcentaje (%)"
    chart2.x_axis.title = "Año"
    data2 = Reference(ws_res, min_col=4, max_col=5, min_row=25, max_row=30)
    cats2 = Reference(ws_res, min_col=1, min_row=26, max_row=30)
    chart2.add_data(data2, titles_from_data=True)
    chart2.set_categories(cats2)
    chart2.width = 14
    chart2.height = 8
    ws_res.add_chart(chart2, "I20")

    res_widths = {1: 28, 2: 14, 3: 15, 4: 18, 5: 18, 6: 19, 7: 26, 8: 3, 9: 16, 10: 16, 11: 16}
    for col_i, w in res_widths.items():
        ws_res.column_dimensions[get_column_letter(col_i)].width = w

    # --------------------------------------------------------------------------
    # HOJA 2: base_datos_45000
    # --------------------------------------------------------------------------
    ws_db = wb.create_sheet(title="base_datos_45000")
    ws_db.views.sheetView[0].showGridLines = True

    cols = list(df.columns)
    ws_db.row_dimensions[1].height = 28
    for c_idx, col_name in enumerate(cols, start=1):
        cell = ws_db.cell(row=1, column=c_idx, value=col_name)
        cell.font = font_hdr
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_cell

    for row_vals in df.itertuples(index=False, name=None):
        ws_db.append(list(row_vals))

    ws_db.freeze_panes = "A2"
    ws_db.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{n_rows+1}"

    ws_db.conditional_formatting.add(f"X2:X{n_rows+1}", CellIsRule(operator="equal", formula=['"CUMPLE"'], fill=GREEN_FILL, font=GREEN_FONT))
    ws_db.conditional_formatting.add(f"X2:X{n_rows+1}", CellIsRule(operator="equal", formula=['"NO CUMPLE"'], fill=RED_FILL, font=RED_FONT))
    ws_db.conditional_formatting.add(f"Y2:Y{n_rows+1}", CellIsRule(operator="equal", formula=['"COMPLETO (2 dosis)"'], fill=GREEN_FILL, font=GREEN_FONT))
    ws_db.conditional_formatting.add(f"Y2:Y{n_rows+1}", CellIsRule(operator="equal", formula=['"ALERTA: 2da dosis pendiente"'], fill=AMBER_FILL, font=AMBER_FONT))
    ws_db.conditional_formatting.add(f"Y2:Y{n_rows+1}", CellIsRule(operator="equal", formula=['"SIN APLICACION: Captacion urgente"'], fill=RED_FILL, font=RED_FONT))
    ws_db.conditional_formatting.add(f"AC2:AC{n_rows+1}", CellIsRule(operator="equal", formula=['"Bajo"'], fill=GREEN_FILL, font=GREEN_FONT))
    ws_db.conditional_formatting.add(f"AC2:AC{n_rows+1}", CellIsRule(operator="equal", formula=['"Medio"'], fill=AMBER_FILL, font=AMBER_FONT))
    ws_db.conditional_formatting.add(f"AC2:AC{n_rows+1}", CellIsRule(operator="equal", formula=['"Alto"'], fill=RED_FILL, font=RED_FONT))

    db_widths = {
        1: 13, 2: 14, 3: 12, 4: 11, 5: 10, 6: 22, 7: 10, 8: 22, 9: 11, 10: 13,
        11: 38, 12: 12, 13: 20, 14: 11, 15: 27, 16: 8, 17: 13, 18: 15, 19: 15,
        20: 14, 21: 13, 22: 18, 23: 26, 24: 18, 25: 30, 26: 14, 27: 10, 28: 10, 29: 18,
    }
    for col_i, w in db_widths.items():
        ws_db.column_dimensions[get_column_letter(col_i)].width = w

    # --------------------------------------------------------------------------
    # HOJA 3: catálago_107_EESS
    # --------------------------------------------------------------------------
    ws_cat = wb.create_sheet(title="catálago_107_EESS")
    ws_cat.views.sheetView[0].showGridLines = True

    ws_cat.merge_cells("A1:L1")
    ws_cat["A1"] = "CATÁLOGO MAESTRO DE LOS 107 ESTABLECIMIENTOS DE SALUD (DIRIS LIMA SUR) Y SEMÁFORO OPERATIVO"
    ws_cat["A1"].font = font_title
    ws_cat["A1"].fill = header_fill
    ws_cat["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_cat.row_dimensions[1].height = 28

    ws_cat.merge_cells("A2:L2")
    ws_cat["A2"] = "Indicadores dinámicos vinculados a la hoja base_datos_45000 (umbral de cobertura preventiva: Verde ≥50% vs. Rojo <50%)"
    ws_cat["A2"].font = font_subtitle
    ws_cat["A2"].fill = sub_fill
    ws_cat["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_cat.row_dimensions[2].height = 19

    cat_headers = [
        "ID EESS", "Código RENIPRESS", "UBIGEO", "RIS", "Distrito", "Establecimiento de Salud",
        "Categoría", "Estrato Referencia", "Registros (n)", "Cobertura ≥2 Dosis (%)",
        "Prevalencia Caries (%)", "Semáforo Territorial",
    ]
    ws_cat.row_dimensions[4].height = 24
    for idx, h in enumerate(cat_headers, start=1):
        cell = ws_cat.cell(row=4, column=idx, value=h)
        cell.font = font_hdr
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border_cell

    for i, row in eess.iterrows():
        r = 5 + i
        ws_cat.row_dimensions[r].height = 19
        ws_cat.cell(row=r, column=1, value=row["id_eess"]).alignment = Alignment(horizontal="center")
        ws_cat.cell(row=r, column=2, value=int(row["cod_renipress"])).alignment = Alignment(horizontal="center")
        ws_cat.cell(row=r, column=3, value=row["ubigeo"]).alignment = Alignment(horizontal="center")
        ws_cat.cell(row=r, column=4, value=row["ris"])
        ws_cat.cell(row=r, column=5, value=row["distrito"])
        ws_cat.cell(row=r, column=6, value=row["establecimiento"])
        ws_cat.cell(row=r, column=7, value=row["categoria"]).alignment = Alignment(horizontal="center")
        ws_cat.cell(row=r, column=8, value=row["estrato"]).alignment = Alignment(horizontal="center")
        ws_cat.cell(row=r, column=9, value=f"=COUNTIF(base_datos_45000!$I$2:$I${n_rows+1}, A{r})").number_format = "#,##0"
        ws_cat.cell(row=r, column=10, value=f'=COUNTIFS(base_datos_45000!$I$2:$I${n_rows+1}, A{r}, base_datos_45000!$V$2:$V${n_rows+1}, ">=2")/I{r}').number_format = "0.0%"
        ws_cat.cell(row=r, column=11, value=f"=AVERAGEIF(base_datos_45000!$I$2:$I${n_rows+1}, A{r}, base_datos_45000!$Z$2:$Z${n_rows+1})").number_format = "0.0%"
        ws_cat.cell(row=r, column=12, value=f'=IF(J{r}>=0.5,"VERDE (>=50%)","ROJO (<50%)")').alignment = Alignment(horizontal="center")
        for c in range(1, 13):
            cell = ws_cat.cell(row=r, column=c)
            cell.font = font_data
            cell.border = border_cell
            if i % 2 == 1:
                cell.fill = zebra

    ws_cat.conditional_formatting.add("L5:L111", CellIsRule(operator="equal", formula=['"VERDE (>=50%)"'], fill=GREEN_FILL, font=GREEN_FONT))
    ws_cat.conditional_formatting.add("L5:L111", CellIsRule(operator="equal", formula=['"ROJO (<50%)"'], fill=RED_FILL, font=RED_FONT))
    ws_cat.freeze_panes = "A5"

    cat_widths = {1: 11, 2: 16, 3: 10, 4: 22, 5: 22, 6: 40, 7: 11, 8: 18, 9: 14, 10: 19, 11: 19, 12: 18}
    for col_i, w in cat_widths.items():
        ws_cat.column_dimensions[get_column_letter(col_i)].width = w

    # --------------------------------------------------------------------------
    # HOJA 4: Diccionario_Variables
    # --------------------------------------------------------------------------
    ws_dic = wb.create_sheet(title="Diccionario_Variables")
    ws_dic.views.sheetView[0].showGridLines = True

    ws_dic.merge_cells("A1:E1")
    ws_dic["A1"] = "DICCIONARIO DE DATOS Y ESPECIFICACIONES TÉCNICAS — SVED-SBI (HIS-MINSA / FICHA 10)"
    ws_dic["A1"].font = font_title
    ws_dic["A1"].fill = header_fill
    ws_dic["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_dic.row_dimensions[1].height = 28

    dic_headers = ["#", "Nombre de Variable", "Tipo de Dato", "Valores / Dominio", "Definición Clínica, Normativa (Ficha 10 MINSA) y Operativa"]
    ws_dic.row_dimensions[3].height = 24
    for idx, h in enumerate(dic_headers, start=1):
        cell = ws_dic.cell(row=3, column=idx, value=h)
        cell.font = font_hdr
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center" if idx <= 3 else "left", vertical="center")
        cell.border = border_cell

    dic_entries = [
        ("id_registro", "String", "REG_00001 – REG_45000", "Identificador único secuencial del registro clínico en la matriz."),
        ("id_paciente_anon", "String", "PAC_00001 – PAC_45000", "Código seudoanonimizado del menor atendido (protección de datos personales)."),
        ("anio_atencion", "Entero", "2022 – 2026", "Año calendario de atención estomatológica registrada en HIS-MINSA."),
        ("mes_atencion", "Entero", "1 – 12", "Mes de registro de la evaluación y procedimientos preventivos."),
        ("diris", "String", "LIMA SUR", "Dirección de Redes Integradas de Salud Lima Sur (MINSA)."),
        ("ris", "Categórica", "6 RIS", "Red Integrada de Salud (BCO-CHO-SCO, VMT, SJM, VES, Lurín y Balnearios, Pachacámac)."),
        ("ubigeo", "String", "6 dígitos INEI", "Código de ubicación geográfica distrital oficial de los 13 distritos."),
        ("distrito", "Categórica", "13 distritos", "Distrito jurisdiccional del establecimiento de salud."),
        ("id_eess", "String", "EESS_001 – EESS_107", "Identificador interno único de los 107 establecimientos con servicio odontológico."),
        ("cod_renipress", "Entero", "Código IPRESS", "Código oficial del Registro Nacional de Instituciones Prestadoras de Servicios de Salud."),
        ("establecimiento", "String", "Nombre oficial EESS", "Denominación oficial del Centro o Puesto de Salud de la DIRIS Lima Sur."),
        ("categoria_eess", "Categórica", "I-2, I-3, I-4", "Categoría resolutiva del establecimiento del primer nivel de atención."),
        ("estrato_cobertura_eess", "Binaria", "Alta (>=50%) / Baja (<50%)", "Clasificación institucional según umbral de cumplimiento preventivo de la Ficha 10."),
        ("edad_meses", "Entero", "6 – 83 meses", "Edad cumplida en meses (población objetivo: 6 meses a 6 años, 11 meses y 29 días)."),
        ("grupo_etario_f10", "Categórica", "GRUPO01 / GRUPO02", "Estratificación normativa Ficha 10: Grupo 01 (6m–1a11m29d) y Grupo 02 (2a–6a11m29d)."),
        ("sexo", "Binaria", "F / M", "Sexo biológico registrado en la historia clínica."),
        ("atencion_D0150", "Binaria", "1", "Evaluación Oral Completa (código CDT D0150), condición del denominador Ficha 10."),
        ("higiene_oral_D1330", "Entero", "0 – 2", "Número de sesiones de Instrucción de Higiene Oral (CDT D1330; meta anual: ≥2)."),
        ("asesoria_nut_D1310", "Entero", "0 – 2", "Número de sesiones de Asesoría Nutricional para control de caries (CDT D1310; meta: ≥2)."),
        ("profilaxis_D1110", "Entero", "0 – 2", "Número de sesiones de Profilaxis Dental (CDT D1110; meta anual: ≥2)."),
        ("sellantes_D1351", "Entero", "0 – 4 piezas", "Aplicación de sellantes en fosas y fisuras (CDT D1351; Grupo 02 según necesidad clínica)."),
        ("dosis_fluor_barniz_D1206", "Ordinal", "0, 1, 2", "Frecuencia anual de aplicación tópica de Flúor Barniz al 5% (CDT D1206; meta: ≥2 dosis)."),
        ("esquema_adherencia", "Categórica", "0 / 1 / ≥2 dosis", "Categorización operativa de adherencia al esquema preventivo anual de flúor barniz."),
        ("cumplimiento_ficha10", "Binaria", "CUMPLE / NO CUMPLE", "Indicador compuesto Ficha 10 (exige ≥2 entregas simultáneas de D1330, D1310, D1206 y D1110)."),
        ("alerta_2da_dosis", "Categórica", "3 estados de alerta", "Salida operativa del tablero SVED-SBI para recaptación nominal de menores."),
        ("cie10_caries_K02", "Binaria", "0 (Sano) / 1 (K02)", "Presencia de caries dental diagnosticada bajo código CIE-10 K02 (ceod_t1 > 0)."),
        ("ceod_t0", "Entero", "0 – 20 dientes", "Índice basal de dientes deciduos cariados, extraídos por caries u obturados al ingreso."),
        ("ceod_t1", "Entero", "0 – 20 dientes", "Índice de desenlace ceod en control longitudinal (≥3 meses después de t0)."),
        ("riesgo_cariogenico_ml", "Categórica", "Bajo / Medio / Alto", "Estratificación predictiva generada por el módulo de Machine Learning del SVED-SBI."),
    ]

    for idx, (var_name, dtype, dom, desc) in enumerate(dic_entries, start=1):
        r = 3 + idx
        ws_dic.row_dimensions[r].height = 21
        ws_dic.cell(row=r, column=1, value=idx).alignment = Alignment(horizontal="center")
        ws_dic.cell(row=r, column=2, value=var_name).font = font_bold
        ws_dic.cell(row=r, column=3, value=dtype).alignment = Alignment(horizontal="center")
        ws_dic.cell(row=r, column=4, value=dom)
        ws_dic.cell(row=r, column=5, value=desc)
        for c in range(1, 6):
            cell = ws_dic.cell(row=r, column=c)
            if c != 2:
                cell.font = font_data
            cell.border = border_cell
            if idx % 2 == 0:
                cell.fill = zebra

    ws_dic.merge_cells("A34:E34")
    ws_dic["A34"] = (
        "NOTA METODOLÓGICA Y ÉTICA: Base de datos sintéticos generada mediante simulación estadística calibrada "
        "sobre parámetros epidemiológicos y operativos de la DIRIS Lima Sur (periodo 2022–2026) con fines de "
        "desarrollo, validación funcional y reproducibilidad metodológica del prototipo SVED-SBI."
    )
    ws_dic["A34"].font = Font(name="Calibri", size=9, italic=True, color="334155")
    ws_dic["A34"].fill = kpi_fill
    ws_dic["A34"].alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws_dic.row_dimensions[34].height = 30

    dic_widths = {1: 6, 2: 26, 3: 15, 4: 26, 5: 76}
    for col_i, w in dic_widths.items():
        ws_dic.column_dimensions[get_column_letter(col_i)].width = w

    wb.save(ruta_salida)


if __name__ == "__main__":
    print("Iniciando generación de base de datos sintéticos SVED-SBI (N = 45,000)...")
    df_sintetico, df_eess = generar_base_sintetica(seed=SEED, n_total=N_REGISTROS)

    archivo_csv = "Base_Datos_Sinteticos_SVED_SBI_45000.csv"
    archivo_xlsx = "Base_Datos_Sinteticos_SVED_SBI_45000.xlsx"

    df_sintetico.to_csv(archivo_csv, index=False, encoding="utf-8-sig")
    print(f"[OK] Archivo CSV generado  : {archivo_csv} ({len(df_sintetico):,} filas x {df_sintetico.shape[1]} columnas)")

    exportar_excel_estilizado(df_sintetico, df_eess, archivo_xlsx)
    print(f"[OK] Archivo Excel generado: {archivo_xlsx} (hojas: resumen_gerencial, base_datos_45000, catálago_107_EESS, Diccionario_Variables)")
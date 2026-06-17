from __future__ import annotations

import pandas as pd

from config.catalogos_baterias import FASES, TIPOS_BATERIA, TIPOS_ENSAYO
from battery_dashboard.data.lectura_baterias import STANDARD_RAW_COLUMNS

REQUIRED_COLUMNS = [
    "fecha_hora",
    "bateria_id",
    "modelo",
    "tipo_bateria",
    "capacidad_nominal_ah",
    "voltaje_nominal_v",
    "tipo_ensayo",
    "fase",
]


def validar_columnas_csv(df: pd.DataFrame) -> dict:
    errores = [f"Falta la columna obligatoria: {col}" for col in REQUIRED_COLUMNS if col not in df.columns]
    advertencias = [f"Columna recomendada ausente: {col}" for col in STANDARD_RAW_COLUMNS if col not in df.columns]
    return {"ok": not errores, "errores": errores, "advertencias": advertencias}


def validar_catalogos(df: pd.DataFrame) -> dict:
    errores: list[str] = []
    advertencias: list[str] = []
    if "tipo_ensayo" in df.columns:
        invalidos = sorted(set(df["tipo_ensayo"].dropna()) - set(TIPOS_ENSAYO))
        if invalidos:
            errores.append(f"tipo_ensayo fuera de catálogo: {', '.join(map(str, invalidos))}")
    if "fase" in df.columns:
        invalidos = sorted(set(df["fase"].dropna()) - set(FASES))
        if invalidos:
            errores.append(f"fase fuera de catálogo: {', '.join(map(str, invalidos))}")
    if "tipo_bateria" in df.columns:
        invalidos = sorted(set(df["tipo_bateria"].dropna()) - set(TIPOS_BATERIA))
        if invalidos:
            advertencias.append(f"tipo_bateria fuera de catálogo sugerido: {', '.join(map(str, invalidos))}")
    return {"ok": not errores, "errores": errores, "advertencias": advertencias}


def validar_rangos_tecnicos(df: pd.DataFrame) -> dict:
    errores: list[str] = []
    advertencias: list[str] = []

    def _check(condicion: pd.Series, mensaje: str, bucket: list[str]) -> None:
        if condicion.fillna(False).any():
            bucket.append(mensaje)

    def _outside_range(serie: pd.Series, minimo: float, maximo: float) -> pd.Series:
        if serie is None:
            return pd.Series(dtype=bool)
        numeric = pd.to_numeric(serie, errors="coerce")
        return numeric.notna() & ~numeric.between(minimo, maximo)

    if "voltaje_v" in df.columns:
        voltaje = pd.to_numeric(df["voltaje_v"], errors="coerce")
        _check(voltaje.notna() & (voltaje <= 0), "Hay voltajes menores o iguales a 0 en filas donde aplica.", advertencias)
    _check(pd.to_numeric(df.get("capacidad_nominal_ah"), errors="coerce") <= 0, "capacidad_nominal_ah debe ser mayor que 0.", errores)
    _check(_outside_range(df.get("soc_pct"), 0, 100), "soc_pct debe estar entre 0 y 100.", advertencias)
    _check(_outside_range(df.get("dod_pct"), 0, 100), "dod_pct debe estar entre 0 y 100.", advertencias)
    _check(_outside_range(df.get("capacidad_pct"), 0, 120), "capacidad_pct debe estar entre 0 y 120.", advertencias)
    _check(_outside_range(df.get("temperatura_bateria_c"), -30, 70), "temperatura_bateria_c fuera de rango razonable (-30 a 70).", advertencias)
    _check(_outside_range(df.get("temperatura_ambiente_c"), -30, 70), "temperatura_ambiente_c fuera de rango razonable (-30 a 70).", advertencias)
    tiempo = pd.to_numeric(df.get("tiempo_h"), errors="coerce")
    _check(tiempo.notna() & (tiempo < 0), "tiempo_h debe ser mayor o igual a 0.", errores)
    return {"ok": not errores, "errores": errores, "advertencias": advertencias}


def validar_dataframe_captura(df: pd.DataFrame) -> dict:
    resultados = [
        validar_columnas_csv(df),
        validar_catalogos(df),
        validar_rangos_tecnicos(df),
    ]
    errores = [item for resultado in resultados for item in resultado["errores"]]
    advertencias = [item for resultado in resultados for item in resultado["advertencias"]]
    return {"ok": not errores, "errores": errores, "advertencias": advertencias}

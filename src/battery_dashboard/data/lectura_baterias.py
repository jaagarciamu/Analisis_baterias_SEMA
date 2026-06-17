from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from config.catalogos_baterias import MODOS_INGRESO

STANDARD_RAW_COLUMNS = [
    "fecha_hora",
    "bateria_id",
    "serial_bateria",
    "marca",
    "modelo",
    "tipo_bateria",
    "capacidad_nominal_ah",
    "voltaje_nominal_v",
    "tipo_ensayo",
    "fase",
    "tiempo_h",
    "voltaje_v",
    "corriente_a",
    "corriente_ca",
    "temperatura_bateria_c",
    "temperatura_ambiente_c",
    "soc_pct",
    "dod_pct",
    "capacidad_pct",
    "ciclos_acumulados",
    "mes_almacenamiento",
    "observacion",
    "modo_ingreso",
    "fuente_datos",
    "archivo_origen",
    "operario",
    "gabinete_id",
    "interseccion_id",
]

DEFAULT_VALUES = {
    "fecha_hora": pd.NaT,
    "bateria_id": "",
    "serial_bateria": "",
    "marca": "",
    "modelo": "",
    "tipo_bateria": "VRLA sellada",
    "capacidad_nominal_ah": pd.NA,
    "voltaje_nominal_v": pd.NA,
    "tipo_ensayo": "",
    "fase": "",
    "tiempo_h": pd.NA,
    "voltaje_v": pd.NA,
    "corriente_a": pd.NA,
    "corriente_ca": pd.NA,
    "temperatura_bateria_c": pd.NA,
    "temperatura_ambiente_c": pd.NA,
    "soc_pct": pd.NA,
    "dod_pct": pd.NA,
    "capacidad_pct": pd.NA,
    "ciclos_acumulados": pd.NA,
    "mes_almacenamiento": pd.NA,
    "observacion": "",
    "modo_ingreso": "",
    "fuente_datos": "",
    "archivo_origen": "",
    "operario": "",
    "gabinete_id": "",
    "interseccion_id": "",
}

NUMERIC_COLUMNS = [
    "capacidad_nominal_ah",
    "voltaje_nominal_v",
    "tiempo_h",
    "voltaje_v",
    "corriente_a",
    "corriente_ca",
    "temperatura_bateria_c",
    "temperatura_ambiente_c",
    "soc_pct",
    "dod_pct",
    "capacidad_pct",
    "ciclos_acumulados",
    "mes_almacenamiento",
]


def leer_datos_bateria_raw(
    origen: Any,
    modo_ingreso: str,
    metadata: dict[str, Any] | None = None,
    mapeo_columnas: dict[str, str] | None = None,
) -> pd.DataFrame:
    if modo_ingreso not in MODOS_INGRESO:
        raise ValueError(f"Modo de ingreso no soportado: {modo_ingreso}")
    metadata = metadata or {}
    if modo_ingreso == "automatico":
        return transformar_automatico_a_raw(origen, metadata=metadata, mapeo_columnas=mapeo_columnas)
    if modo_ingreso == "csv_compacto":
        return transformar_csv_compacto_a_raw(origen, metadata=metadata, mapeo_columnas=mapeo_columnas)
    return transformar_json_manual_a_raw(origen, metadata=metadata)


def transformar_automatico_a_raw(
    origen: Any,
    metadata: dict[str, Any] | None = None,
    mapeo_columnas: dict[str, str] | None = None,
) -> pd.DataFrame:
    df = _coerce_to_dataframe(origen)
    if mapeo_columnas:
        df = df.rename(columns=mapeo_columnas)
    df = _normalize_dataframe(df, modo_ingreso="automatico", metadata=metadata)
    return df


def transformar_csv_compacto_a_raw(
    origen: Any,
    metadata: dict[str, Any] | None = None,
    mapeo_columnas: dict[str, str] | None = None,
) -> pd.DataFrame:
    df = _coerce_to_dataframe(origen)
    if mapeo_columnas:
        df = df.rename(columns=mapeo_columnas)
    df = _normalize_dataframe(df, modo_ingreso="csv_compacto", metadata=metadata)
    return df


def transformar_json_manual_a_raw(
    origen: Any,
    metadata: dict[str, Any] | None = None,
) -> pd.DataFrame:
    if isinstance(origen, dict):
        df = pd.DataFrame([origen])
    else:
        df = pd.DataFrame(origen)
    df = _normalize_dataframe(df, modo_ingreso="manual_app", metadata=metadata)
    return df


def _coerce_to_dataframe(origen: Any) -> pd.DataFrame:
    if isinstance(origen, pd.DataFrame):
        return origen.copy()
    if hasattr(origen, "read"):
        name = getattr(origen, "name", "")
        if str(name).lower().endswith((".xlsx", ".xls")):
            return pd.read_excel(origen)
        return pd.read_csv(origen)
    path = Path(origen)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    return pd.read_csv(path)


def _normalize_dataframe(
    df: pd.DataFrame,
    modo_ingreso: str,
    metadata: dict[str, Any] | None = None,
) -> pd.DataFrame:
    metadata = metadata or {}
    normalized = df.copy()
    normalized.columns = [str(col).strip() for col in normalized.columns]

    if "fecha_hora" not in normalized.columns:
        normalized["fecha_hora"] = pd.date_range("2026-01-01 08:00:00", periods=len(normalized), freq="min")
    if "temperatura_c" in normalized.columns:
        normalized["temperatura_bateria_c"] = normalized.get("temperatura_bateria_c", normalized["temperatura_c"])
        normalized["temperatura_ambiente_c"] = normalized.get("temperatura_ambiente_c", normalized["temperatura_c"])
    if "capacidad_nominal_ah" in normalized.columns:
        normalized["capacidad_nominal_ah"] = pd.to_numeric(normalized["capacidad_nominal_ah"], errors="coerce")
    if "voltaje_nominal_v" not in normalized.columns:
        normalized["voltaje_nominal_v"] = 12
    if "tipo_bateria" not in normalized.columns:
        normalized["tipo_bateria"] = "VRLA sellada"
    if "modelo" in normalized.columns and "serial_bateria" not in normalized.columns:
        normalized["serial_bateria"] = ""
    if "corriente_a" in normalized.columns and "corriente_ca" not in normalized.columns and "capacidad_nominal_ah" in normalized.columns:
        capacidad = pd.to_numeric(normalized["capacidad_nominal_ah"], errors="coerce")
        corriente = pd.to_numeric(normalized["corriente_a"], errors="coerce")
        normalized["corriente_ca"] = corriente.div(capacidad.where(capacidad != 0))
    if "bateria_id" not in normalized.columns:
        normalized["bateria_id"] = "BAT_IMPORT_001"
    if "marca" not in normalized.columns:
        normalized["marca"] = "SEMA"
    if "fuente_datos" not in normalized.columns:
        normalized["fuente_datos"] = metadata.get("fuente_datos", "carga_externa")

    for col in STANDARD_RAW_COLUMNS:
        if col not in normalized.columns:
            normalized[col] = DEFAULT_VALUES[col]

    for key, value in metadata.items():
        if key in normalized.columns:
            normalized[key] = normalized[key].replace("", pd.NA).fillna(value)

    normalized["modo_ingreso"] = modo_ingreso
    if "archivo_origen" in metadata:
        normalized["archivo_origen"] = metadata["archivo_origen"]
    if "fuente_datos" in metadata:
        normalized["fuente_datos"] = metadata["fuente_datos"]

    normalized["fecha_hora"] = pd.to_datetime(normalized["fecha_hora"], errors="coerce")
    for col in NUMERIC_COLUMNS:
        normalized[col] = pd.to_numeric(normalized[col], errors="coerce")

    extra_columns = [col for col in normalized.columns if col not in STANDARD_RAW_COLUMNS]
    return normalized[STANDARD_RAW_COLUMNS + extra_columns]

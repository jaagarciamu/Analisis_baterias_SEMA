from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from battery_dashboard.config import BATTERY_DEFAULT
from battery_dashboard.data.lectura_baterias import STANDARD_RAW_COLUMNS


GRAPH_COLUMNS = [
    "grafica",
    "serie",
    "x",
    "y",
    "x_original",
    "y_original",
    "y_sup",
    "y_inf",
    "unidad_x",
    "unidad_y",
    "tipo_trazo",
    "bateria_id",
    "serial_bateria",
    "modelo",
    "tipo_ensayo",
    "fase",
    "modo_generacion",
]


@dataclass
class BatterySpec:
    modelo: str = BATTERY_DEFAULT["modelo"]
    voltaje_nominal: float = BATTERY_DEFAULT["voltaje_nominal"]
    capacidad_ah: float = BATTERY_DEFAULT["capacidad_ah"]
    voltaje_carga_objetivo: float = BATTERY_DEFAULT["voltaje_carga_objetivo"]
    voltaje_flotacion: float = BATTERY_DEFAULT["voltaje_flotacion"]
    corriente_carga_recomendada: float = BATTERY_DEFAULT["corriente_carga_recomendada"]


def generar_df_baterias(
    modo: int,
    df_raw: pd.DataFrame | None = None,
    battery: dict | None = None,
    n_baterias: int = 3,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    spec = BatterySpec(**(battery or {}))
    if modo == 1:
        raw = _build_master_raw(spec)
        return raw, _raw_to_graph_df(raw, "curvas_maestras")
    if modo == 2:
        raw_master = _build_master_raw(spec)
        raw = _simulate_batteries(raw_master, n_baterias=n_baterias, seed=seed)
        return raw, _raw_to_graph_df(raw, "datos_simulados")
    if modo == 3:
        if df_raw is None:
            raise ValueError("modo=3 requiere df_raw")
        raw = df_raw.copy()
        return raw, _raw_to_graph_df(raw, "datos_cargados")
    raise ValueError(f"Modo no soportado: {modo}")


def _build_master_raw(spec: BatterySpec) -> pd.DataFrame:
    filas: list[dict] = []
    battery_id = "BAT_MASTER_001"
    serial = "MASTER-FL12-55GS"
    tiempo_h_descarga = np.logspace(np.log10(1 / 60), np.log10(20), 220)
    tasas_c = {
        "2C": {"c": 2.0, "duracion_h": 0.25, "v_inicial": 12.15, "v_final": 9.35},
        "1C": {"c": 1.0, "duracion_h": 0.65, "v_inicial": 12.25, "v_final": 9.40},
        "0.6C": {"c": 0.6, "duracion_h": 1.05, "v_inicial": 12.35, "v_final": 9.65},
        "0.4C": {"c": 0.4, "duracion_h": 1.70, "v_inicial": 12.42, "v_final": 9.80},
        "0.2C": {"c": 0.2, "duracion_h": 3.80, "v_inicial": 12.50, "v_final": 10.15},
        "0.1C": {"c": 0.1, "duracion_h": 9.20, "v_inicial": 12.55, "v_final": 10.45},
        "0.05C": {"c": 0.05, "duracion_h": 18.50, "v_inicial": 12.65, "v_final": 10.55},
    }

    for tasa, params in tasas_c.items():
        corriente_a = spec.capacidad_ah * params["c"]
        for t in tiempo_h_descarga:
            progreso = t / params["duracion_h"]
            if progreso > 1:
                continue
            voltaje = (
                params["v_inicial"]
                - 0.35 * progreso**0.45
                - 0.45 * progreso**2.2
                - (params["v_inicial"] - params["v_final"] - 0.80) * progreso**8
            )
            filas.append(
                _raw_record(
                    battery_id=battery_id,
                    serial_bateria=serial,
                    modelo=spec.modelo,
                    capacidad_nominal_ah=spec.capacidad_ah,
                    voltaje_nominal_v=spec.voltaje_nominal,
                    tipo_ensayo="descarga",
                    fase="descarga",
                    tiempo_h=t,
                    voltaje_v=voltaje,
                    corriente_a=-corriente_a,
                    corriente_ca=-params["c"],
                    soc_pct=max(0, 100 * (1 - progreso)),
                    dod_pct=min(100, 100 * progreso),
                    tasa_c=tasa,
                    observacion="Curva maestra de descarga",
                )
            )

    t_carga = np.linspace(0, 24, 600)
    voltaje_carga = 10.4 + (spec.voltaje_carga_objetivo - 10.4) * (1 - np.exp(-t_carga / 3.15))
    voltaje_carga = np.minimum(voltaje_carga, spec.voltaje_carga_objetivo)
    voltaje_carga = np.where(t_carga > 10, spec.voltaje_carga_objetivo - 0.10 * np.exp(-(t_carga - 10) / 5), voltaje_carga)
    capacidad_carga = 100 * (1 - np.exp(-t_carga / 6.0))
    capacidad_carga = np.clip(capacidad_carga - 3.0 * np.exp(-((t_carga - 14) / 7) ** 2), 0, 100)
    corriente_ca = np.piecewise(
        t_carga,
        [t_carga <= 6.4, t_carga > 6.4],
        [0.10, lambda x: 0.10 * np.exp(-((x - 6.4) / 3.0))],
    )
    corriente_ca = np.where(t_carga > 16, corriente_ca * np.exp(-(t_carga - 16) / 2.8), corriente_ca)
    dod_100 = np.where(t_carga <= 4.1, 10.0 + (spec.voltaje_carga_objetivo - 10.0) * (t_carga / 4.1) ** 0.78, spec.voltaje_carga_objetivo)
    dod_50 = np.where(t_carga <= 5.5, 12.0 + (spec.voltaje_carga_objetivo - 12.0) * (t_carga / 5.5) ** 0.82, spec.voltaje_carga_objetivo)

    for t, v, cap, i_ca, v100, v50 in zip(t_carga, voltaje_carga, capacidad_carga, corriente_ca, dod_100, dod_50):
        base = _raw_record(
            battery_id=battery_id,
            serial_bateria=serial,
            modelo=spec.modelo,
            capacidad_nominal_ah=spec.capacidad_ah,
            voltaje_nominal_v=spec.voltaje_nominal,
            tipo_ensayo="carga",
            fase="carga",
            tiempo_h=t,
            voltaje_v=v,
            corriente_a=i_ca * spec.capacidad_ah,
            corriente_ca=i_ca,
            soc_pct=cap,
            dod_pct=100 - cap,
            capacidad_pct=cap,
            tasa_c="0.1C",
            observacion="Curva maestra de carga",
        )
        filas.append(base)
        filas.append({**base, "fase": "referencia", "voltaje_v": v100, "observacion": "Referencia DOD 100%", "serie_aux": "DOD 100%"})
        filas.append({**base, "fase": "referencia", "voltaje_v": v50, "observacion": "Referencia DOD 50%", "serie_aux": "DOD 50%"})

    for temp, cap in zip([-20, -10, 0, 10, 20, 30, 40, 50], [60, 72, 83, 92, 98, 102, 105, 105]):
        filas.append(
            _raw_record(
                battery_id=battery_id,
                serial_bateria=serial,
                modelo=spec.modelo,
                capacidad_nominal_ah=spec.capacidad_ah,
                voltaje_nominal_v=spec.voltaje_nominal,
                tipo_ensayo="temperatura_capacidad",
                fase="referencia",
                capacidad_pct=cap,
                temperatura_bateria_c=temp,
                temperatura_ambiente_c=temp,
                observacion="Capacidad por temperatura",
            )
        )

    for dod_label, dod_valor, ciclo_max, forma in [("100%DOD", 100.0, 270, 3.0), ("50%DOD", 50.0, 720, 3.0), ("30%DOD", 30.0, 1250, 3.1)]:
        ciclos = np.linspace(0, ciclo_max, 300)
        progreso = ciclos / ciclo_max
        soh = 100 - 40 * progreso**forma
        espesor = 2.5 + 13.0 * progreso**1.8
        y_sup = np.minimum(soh + espesor * 0.42, 103)
        y_inf = np.maximum(soh - espesor * 0.58, 56)
        for c, s, sup, inf in zip(ciclos, soh, y_sup, y_inf):
            filas.append(
                {
                    **_raw_record(
                        battery_id=battery_id,
                        serial_bateria=serial,
                        modelo=spec.modelo,
                        capacidad_nominal_ah=spec.capacidad_ah,
                        voltaje_nominal_v=spec.voltaje_nominal,
                        tipo_ensayo="ciclo_vida",
                        fase="degradacion",
                        capacidad_pct=s,
                        soh_pct=s,
                        ciclos_acumulados=c,
                        dod_pct=dod_valor,
                        observacion=f"Vida en ciclos para {dod_label}",
                    ),
                    "vida_sup_anios": sup,
                    "vida_inf_anios": inf,
                }
            )

    curvas_auto = {
        0: {"k": 0.0125, "mes_final": 18},
        10: {"k": 0.0185, "mes_final": 18},
        20: {"k": 0.0275, "mes_final": 12},
        30: {"k": 0.0520, "mes_final": 8},
        40: {"k": 0.1250, "mes_final": 4},
    }
    meses = np.linspace(0, 18, 300)
    for temp, params in curvas_auto.items():
        meses_temp = meses[meses <= params["mes_final"]]
        capacidad = 100 * np.exp(-params["k"] * meses_temp)
        for mes, cap in zip(meses_temp, capacidad):
            filas.append(
                _raw_record(
                    battery_id=battery_id,
                    serial_bateria=serial,
                    modelo=spec.modelo,
                    capacidad_nominal_ah=spec.capacidad_ah,
                    voltaje_nominal_v=spec.voltaje_nominal,
                    tipo_ensayo="autodescarga",
                    fase="almacenamiento",
                    mes_almacenamiento=mes,
                    capacidad_pct=cap,
                    soc_pct=cap,
                    temperatura_bateria_c=temp,
                    temperatura_ambiente_c=temp,
                    observacion=f"Autodescarga a {temp}°C",
                )
            )

    temperatura_float = np.linspace(20, 50, 300)
    vida_centro = 11.2 - (temperatura_float - 20) * (8.8 / 30)
    vida_centro = vida_centro + 0.35 * np.exp(-((temperatura_float - 25) / 7) ** 2)
    ancho_banda = 2.2
    vida_sup = vida_centro + ancho_banda / 2
    vida_inf = vida_centro - ancho_banda / 2
    for temp, vida_m, vida_s, vida_i in zip(temperatura_float, vida_centro, vida_sup, vida_inf):
        filas.append(
            {
                **_raw_record(
                    battery_id=battery_id,
                    serial_bateria=serial,
                    modelo=spec.modelo,
                    capacidad_nominal_ah=spec.capacidad_ah,
                    voltaje_nominal_v=spec.voltaje_nominal,
                    tipo_ensayo="vida_flotacion",
                    fase="flotacion",
                    temperatura_bateria_c=temp,
                    temperatura_ambiente_c=temp,
                    observacion="Vida útil estimada en flotación",
                ),
                "vida_media_anios": vida_m,
                "vida_sup_anios": vida_s,
                "vida_inf_anios": vida_i,
            }
        )

    raw = pd.DataFrame(filas)
    for col in STANDARD_RAW_COLUMNS:
        if col not in raw.columns:
            raw[col] = pd.NA
    return raw


def _simulate_batteries(raw_master: pd.DataFrame, n_baterias: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    batches: list[pd.DataFrame] = []
    for idx in range(n_baterias):
        battery_id = f"BAT_SIM_{idx + 1:03d}"
        serial = f"SIM-{seed}-{idx + 1:03d}"
        factor_salud = float(rng.uniform(0.92, 1.03))
        temp_offset = float(rng.normal(0, 1.8))
        df = raw_master.copy()
        df["bateria_id"] = battery_id
        df["serial_bateria"] = serial
        df["modelo"] = df["modelo"].fillna("FL12-55GS")
        df["voltaje_v"] = pd.to_numeric(df.get("voltaje_v"), errors="coerce") + rng.normal(0, 0.02, len(df))
        df["corriente_a"] = pd.to_numeric(df.get("corriente_a"), errors="coerce") * rng.uniform(0.96, 1.04)
        df["corriente_ca"] = pd.to_numeric(df.get("corriente_ca"), errors="coerce") * rng.uniform(0.96, 1.04)
        df["temperatura_bateria_c"] = pd.to_numeric(df.get("temperatura_bateria_c"), errors="coerce").fillna(25) + temp_offset
        df["temperatura_ambiente_c"] = pd.to_numeric(df.get("temperatura_ambiente_c"), errors="coerce").fillna(25) + rng.normal(0, 1.0, len(df))
        for col in ["soc_pct", "dod_pct", "capacidad_pct", "soh_pct", "vida_media_anios", "vida_sup_anios", "vida_inf_anios"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce") * factor_salud
        df.loc[df["tipo_ensayo"] == "vida_flotacion", "vida_inf_anios"] = pd.to_numeric(df.loc[df["tipo_ensayo"] == "vida_flotacion", "vida_inf_anios"], errors="coerce") * factor_salud
        df.loc[df["tipo_ensayo"] == "vida_flotacion", "vida_sup_anios"] = pd.to_numeric(df.loc[df["tipo_ensayo"] == "vida_flotacion", "vida_sup_anios"], errors="coerce") * factor_salud
        batches.append(df)
    return pd.concat(batches, ignore_index=True)


def _raw_to_graph_df(df_raw: pd.DataFrame, modo_generacion: str) -> pd.DataFrame:
    rows: list[dict] = []
    df = df_raw.copy()

    def add_row(**kwargs) -> None:
        rows.append({col: kwargs.get(col, pd.NA) for col in GRAPH_COLUMNS})

    for _, row in df[df["tipo_ensayo"] == "descarga"].dropna(subset=["tiempo_h", "voltaje_v"]).iterrows():
        add_row(
            grafica="descarga",
            serie=row.get("tasa_c") or row.get("bateria_id"),
            x=row["tiempo_h"],
            y=row["voltaje_v"],
            x_original=row["tiempo_h"],
            y_original=row["voltaje_v"],
            unidad_x="h",
            unidad_y="V",
            tipo_trazo="line",
            bateria_id=row.get("bateria_id"),
            serial_bateria=row.get("serial_bateria"),
            modelo=row.get("modelo"),
            tipo_ensayo=row.get("tipo_ensayo"),
            fase=row.get("fase"),
            modo_generacion=modo_generacion,
        )

    carga = df[df["tipo_ensayo"] == "carga"].copy()
    for _, row in carga.dropna(subset=["tiempo_h"]).iterrows():
        fase = row.get("fase")
        serie_base = row.get("serie_aux")
        if fase == "referencia":
            add_row(
                grafica="carga",
                serie=serie_base or "Referencia",
                x=row["tiempo_h"],
                y=row.get("voltaje_v"),
                x_original=row["tiempo_h"],
                y_original=row.get("voltaje_v"),
                unidad_x="h",
                unidad_y="V",
                tipo_trazo="dash",
                bateria_id=row.get("bateria_id"),
                serial_bateria=row.get("serial_bateria"),
                modelo=row.get("modelo"),
                tipo_ensayo=row.get("tipo_ensayo"),
                fase=fase,
                modo_generacion=modo_generacion,
            )
            continue
        add_row(
            grafica="carga",
            serie="Voltaje de carga",
            x=row["tiempo_h"],
            y=row.get("voltaje_v"),
            x_original=row["tiempo_h"],
            y_original=row.get("voltaje_v"),
            unidad_x="h",
            unidad_y="V",
            tipo_trazo="line",
            bateria_id=row.get("bateria_id"),
            serial_bateria=row.get("serial_bateria"),
            modelo=row.get("modelo"),
            tipo_ensayo=row.get("tipo_ensayo"),
            fase=fase,
            modo_generacion=modo_generacion,
        )
        add_row(
            grafica="carga",
            serie="Capacidad de carga",
            x=row["tiempo_h"],
            y=row.get("capacidad_pct"),
            x_original=row["tiempo_h"],
            y_original=row.get("capacidad_pct"),
            unidad_x="h",
            unidad_y="%",
            tipo_trazo="line",
            bateria_id=row.get("bateria_id"),
            serial_bateria=row.get("serial_bateria"),
            modelo=row.get("modelo"),
            tipo_ensayo=row.get("tipo_ensayo"),
            fase=fase,
            modo_generacion=modo_generacion,
        )
        add_row(
            grafica="carga",
            serie="Corriente de carga",
            x=row["tiempo_h"],
            y=(row.get("corriente_ca") * 100 if pd.notna(row.get("corriente_ca")) else pd.NA),
            x_original=row["tiempo_h"],
            y_original=row.get("corriente_ca"),
            unidad_x="h",
            unidad_y="%CA",
            tipo_trazo="line",
            bateria_id=row.get("bateria_id"),
            serial_bateria=row.get("serial_bateria"),
            modelo=row.get("modelo"),
            tipo_ensayo=row.get("tipo_ensayo"),
            fase=fase,
            modo_generacion=modo_generacion,
        )

    for _, row in df[df["tipo_ensayo"] == "temperatura_capacidad"].dropna(subset=["temperatura_bateria_c", "capacidad_pct"]).iterrows():
        add_row(
            grafica="temp_capacidad",
            serie="Capacidad",
            x=row["temperatura_bateria_c"],
            y=row["capacidad_pct"],
            x_original=row["temperatura_bateria_c"],
            y_original=row["capacidad_pct"],
            unidad_x="°C",
            unidad_y="%",
            tipo_trazo="line",
            bateria_id=row.get("bateria_id"),
            serial_bateria=row.get("serial_bateria"),
            modelo=row.get("modelo"),
            tipo_ensayo=row.get("tipo_ensayo"),
            fase=row.get("fase"),
            modo_generacion=modo_generacion,
        )

    for _, row in df[df["tipo_ensayo"] == "ciclo_vida"].dropna(subset=["ciclos_acumulados", "soh_pct"]).iterrows():
        add_row(
            grafica="ciclo_vida",
            serie=f"{int(row.get('dod_pct', 0))}%DOD",
            x=row["ciclos_acumulados"],
            y=row["soh_pct"],
            x_original=row["ciclos_acumulados"],
            y_original=row["soh_pct"],
            y_sup=row.get("vida_sup_anios"),
            y_inf=row.get("vida_inf_anios"),
            unidad_x="ciclos",
            unidad_y="%",
            tipo_trazo="band",
            bateria_id=row.get("bateria_id"),
            serial_bateria=row.get("serial_bateria"),
            modelo=row.get("modelo"),
            tipo_ensayo=row.get("tipo_ensayo"),
            fase=row.get("fase"),
            modo_generacion=modo_generacion,
        )

    for _, row in df[df["tipo_ensayo"] == "autodescarga"].dropna(subset=["mes_almacenamiento", "capacidad_pct"]).iterrows():
        add_row(
            grafica="autodescarga",
            serie=f"{int(row.get('temperatura_bateria_c', 0))}°C",
            x=row["mes_almacenamiento"],
            y=row["capacidad_pct"],
            x_original=row["mes_almacenamiento"],
            y_original=row["capacidad_pct"],
            unidad_x="meses",
            unidad_y="%",
            tipo_trazo="line",
            bateria_id=row.get("bateria_id"),
            serial_bateria=row.get("serial_bateria"),
            modelo=row.get("modelo"),
            tipo_ensayo=row.get("tipo_ensayo"),
            fase=row.get("fase"),
            modo_generacion=modo_generacion,
        )

    for _, row in df[df["tipo_ensayo"] == "vida_flotacion"].dropna(subset=["temperatura_bateria_c", "vida_media_anios"]).iterrows():
        add_row(
            grafica="vida_flotacion",
            serie="Vida útil",
            x=row["temperatura_bateria_c"],
            y=row["vida_media_anios"],
            x_original=row["temperatura_bateria_c"],
            y_original=row["vida_media_anios"],
            y_sup=row.get("vida_sup_anios"),
            y_inf=row.get("vida_inf_anios"),
            unidad_x="°C",
            unidad_y="años",
            tipo_trazo="band",
            bateria_id=row.get("bateria_id"),
            serial_bateria=row.get("serial_bateria"),
            modelo=row.get("modelo"),
            tipo_ensayo=row.get("tipo_ensayo"),
            fase=row.get("fase"),
            modo_generacion=modo_generacion,
        )

    return pd.DataFrame(rows, columns=GRAPH_COLUMNS)


def _raw_record(**kwargs) -> dict:
    base = {col: pd.NA for col in STANDARD_RAW_COLUMNS}
    base.update(
        {
            "fecha_hora": kwargs.get("fecha_hora", pd.Timestamp("2026-01-01 08:00:00")),
            "bateria_id": kwargs.get("battery_id", ""),
            "serial_bateria": kwargs.get("serial_bateria", ""),
            "marca": kwargs.get("marca", "SEMA"),
            "modelo": kwargs.get("modelo", ""),
            "tipo_bateria": kwargs.get("tipo_bateria", "VRLA sellada"),
            "capacidad_nominal_ah": kwargs.get("capacidad_nominal_ah"),
            "voltaje_nominal_v": kwargs.get("voltaje_nominal_v"),
            "tipo_ensayo": kwargs.get("tipo_ensayo", ""),
            "fase": kwargs.get("fase", ""),
            "tiempo_h": kwargs.get("tiempo_h"),
            "voltaje_v": kwargs.get("voltaje_v"),
            "corriente_a": kwargs.get("corriente_a"),
            "corriente_ca": kwargs.get("corriente_ca"),
            "temperatura_bateria_c": kwargs.get("temperatura_bateria_c", 25),
            "temperatura_ambiente_c": kwargs.get("temperatura_ambiente_c", 25),
            "soc_pct": kwargs.get("soc_pct"),
            "dod_pct": kwargs.get("dod_pct"),
            "capacidad_pct": kwargs.get("capacidad_pct"),
            "ciclos_acumulados": kwargs.get("ciclos_acumulados"),
            "mes_almacenamiento": kwargs.get("mes_almacenamiento"),
            "observacion": kwargs.get("observacion", ""),
            "modo_ingreso": kwargs.get("modo_ingreso", "automatico"),
            "fuente_datos": kwargs.get("fuente_datos", "modelo_tecnico"),
            "archivo_origen": kwargs.get("archivo_origen", ""),
            "operario": kwargs.get("operario", "sistema"),
            "gabinete_id": kwargs.get("gabinete_id", ""),
            "interseccion_id": kwargs.get("interseccion_id", ""),
            "tasa_c": kwargs.get("tasa_c"),
            "soh_pct": kwargs.get("soh_pct"),
        }
    )
    return base

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.catalogos_baterias import FASES, TIPOS_BATERIA, TIPOS_ENSAYO
from battery_dashboard.charts.graficas_baterias import graficar_mosaico_baterias
from battery_dashboard.data.generacion_baterias import generar_df_baterias
from battery_dashboard.data.lectura_baterias import leer_datos_bateria_raw
from battery_dashboard.data.validacion_baterias import validar_dataframe_captura


def render_content_panel() -> None:
    panel = st.container(key="battery_content_panel")
    with panel:
        page = st.session_state.active_page
        if page == "Inicio":
            _render_inicio()
        elif page == "Curvas maestras":
            _render_curvas_maestras()
        elif page == "Datos simulados":
            _render_datos_simulados()
        elif page == "Cargar CSV":
            _render_cargar_csv()
        elif page == "Formulario manual":
            _render_formulario_manual()
        elif page == "Validación":
            _render_validacion()
        elif page == "Base de datos":
            _render_base_datos()
        elif page == "Mosaico de gráficas":
            _render_mosaico()
        else:
            _render_acerca()


def _render_inicio() -> None:
    st.markdown('<div class="section-title">Sistema de análisis</div>', unsafe_allow_html=True)
    top_cols = st.columns([1.35, 0.95], gap="large")
    with top_cols[0]:
        st.write(
            "La aplicación centraliza la captura, organización y lectura de información sobre baterías VRLA "
            "para convertir datos dispersos en un diagnóstico visual, entendible y útil para la toma de decisiones."
        )
        st.write(
            "Su objetivo es ayudar a identificar el estado general del activo, revisar el comportamiento de los "
            "ensayos principales y presentar resultados en una vista ejecutiva que pueda ser entendida tanto por "
            "equipos técnicos como por responsables operativos y gerenciales."
        )

        cards = st.columns(3, gap="small")
        resumenes = [
            ("Captura guiada", "CSV, formulario y generación asistida"),
            ("Análisis integrado", "6 ensayos leídos en una sola vista"),
            ("Salida ejecutiva", "KPIs, mosaico y base de datos fuente"),
        ]
        for col, (titulo, detalle) in zip(cards, resumenes):
            with col:
                st.markdown(
                    f'<div class="metric-card"><div class="map-title">{titulo}</div><div class="small-muted">{detalle}</div></div>',
                    unsafe_allow_html=True,
                )

    with top_cols[1]:
        st.plotly_chart(_fig_inicio_resumen(), use_container_width=True)

    flujo_cols = st.columns(3, gap="small")
    textos = ["Ingreso", "Análisis", "Decisión"]
    detalles = [
        "Captura o carga de información",
        "Transformación a indicadores y gráficos",
        "Lectura ejecutiva de resultados",
    ]
    for col, label, detail in zip(flujo_cols, textos, detalles):
        with col:
            st.markdown(
                f'<div class="metric-card"><div class="map-title">{label}</div><div class="small-muted">{detail}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-title">Modo de uso</div>', unsafe_allow_html=True)
    guide_cols = st.columns(2, gap="large")
    with guide_cols[0]:
        st.markdown("**Ingreso de información**")
        st.markdown(
            """
            - Use `Curvas maestras` para cargar una referencia base del comportamiento esperado.
            - Use `Cargar CSV` cuando ya tenga una plantilla diligenciada o un archivo externo compatible.
            - Use `Formulario manual` para registrar lecturas individuales de manera controlada.
            - Si necesita pruebas o demostraciones, use la generación de datos de calibración.
            """
        )
    with guide_cols[1]:
        st.markdown("**Análisis de resultados**")
        st.markdown(
            """
            - Revise `Análisis` para obtener un resumen ejecutivo con KPIs y señales por ensayo.
            - Use `Base de datos` para consultar exclusivamente la información fuente del resultado.
            - Abra `Mosaico de gráficas` cuando necesite una lectura técnica comparativa de los 6 ensayos.
            - Descargue datos, gráfica o ficha de análisis desde la barra derecha cuando el resultado esté listo.
            """
        )


def _render_curvas_maestras() -> None:
    if st.button("Generar curvas maestras", key="main_master"):
        df_raw, df_graficas = generar_df_baterias(modo=1)
        st.session_state.df_raw_master = df_raw
        st.session_state.df_graficas_master = df_graficas
        st.session_state.df_bateria_raw = df_raw
        st.session_state.df_graficas = df_graficas
        st.session_state.last_figure = graficar_mosaico_baterias(df_graficas, titulo="Curvas maestras VRLA")
    if st.session_state.df_graficas_master is not None:
        resumen = (
            st.session_state.df_graficas_master.groupby("grafica")
            .size()
            .reset_index(name="filas")
            .sort_values("grafica")
        )
        st.dataframe(resumen, use_container_width=True)
        fig = graficar_mosaico_baterias(st.session_state.df_graficas_master, titulo="Curvas maestras VRLA")
        st.session_state.last_figure = fig
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Genera las curvas maestras para cargar el mosaico base.")


def _render_datos_simulados() -> None:
    cols = st.columns(2)
    with cols[0]:
        n_baterias = st.number_input("n_baterias", min_value=1, max_value=25, value=3, step=1)
    with cols[1]:
        seed = st.number_input("seed", min_value=0, max_value=99999, value=42, step=1)
    if st.button("Generar datos simulados", key="main_sim"):
        df_raw, df_graficas = generar_df_baterias(modo=2, n_baterias=int(n_baterias), seed=int(seed))
        st.session_state.df_raw_simulado = df_raw
        st.session_state.df_graficas_simulado = df_graficas
        st.session_state.df_bateria_raw = df_raw
        st.session_state.df_graficas = df_graficas
        st.session_state.last_figure = graficar_mosaico_baterias(df_graficas, titulo="Datos simulados VRLA")
    if st.session_state.df_raw_simulado is not None:
        st.dataframe(st.session_state.df_raw_simulado.head(20), use_container_width=True)
        fig = graficar_mosaico_baterias(st.session_state.df_graficas_simulado, titulo="Datos simulados VRLA")
        st.session_state.last_figure = fig
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Configura el volumen y la semilla para generar datos de ejemplo.")


def _render_cargar_csv() -> None:
    template_path = Path(__file__).resolve().parents[3] / "templates" / "plantilla_cargue_baterias.csv"
    if template_path.exists():
        st.download_button(
            "Descargar plantilla CSV",
            data=template_path.read_bytes(),
            file_name=template_path.name,
            mime="text/csv",
        )
    uploaded = st.file_uploader("Cargar CSV o Excel", type=["csv", "xlsx", "xls"])
    if uploaded is not None:
        metadata = {"archivo_origen": uploaded.name, "fuente_datos": "carga_usuario"}
        df_raw = leer_datos_bateria_raw(uploaded, modo_ingreso="csv_compacto", metadata=metadata)
        st.session_state.df_bateria_raw = df_raw
        validacion = validar_dataframe_captura(df_raw)
        st.session_state.last_validation = validacion
        if validacion["errores"]:
            for error in validacion["errores"]:
                st.error(error)
        if validacion["advertencias"]:
            for advertencia in validacion["advertencias"]:
                st.warning(advertencia)
        st.dataframe(df_raw.head(20), use_container_width=True)
        if validacion["ok"]:
            _, df_graficas = generar_df_baterias(modo=3, df_raw=df_raw)
            st.session_state.df_graficas = df_graficas
            fig = graficar_mosaico_baterias(df_graficas, titulo="Datos cargados por archivo")
            st.session_state.last_figure = fig
            st.plotly_chart(fig, use_container_width=True)


def _render_formulario_manual() -> None:
    schema_path = Path(__file__).resolve().parents[3] / "schemas" / "formulario_baterias_schema.json"
    with st.expander("Ver esquema del formulario"):
        if schema_path.exists():
            st.code(schema_path.read_text(encoding="utf-8"), language="json")
    with st.form("manual_battery_form"):
        cols = st.columns(3)
        with cols[0]:
            fecha_hora = st.datetime_input("fecha_hora")
            operario = st.text_input("operario", value="Operario SEMA")
            bateria_id = st.text_input("bateria_id", value="BAT_MAN_001")
            serial_bateria = st.text_input("serial_bateria", value="SERIAL-001")
            marca = st.text_input("marca", value="SEMA")
            modelo = st.text_input("modelo", value="FL12-55GS")
            tipo_bateria = st.selectbox("tipo_bateria", TIPOS_BATERIA)
        with cols[1]:
            capacidad_nominal_ah = st.number_input("capacidad_nominal_ah", min_value=1.0, value=55.0)
            voltaje_nominal_v = st.number_input("voltaje_nominal_v", min_value=1.0, value=12.0)
            tipo_ensayo = st.selectbox("tipo_ensayo", TIPOS_ENSAYO)
            fase_default = _fase_default(tipo_ensayo)
            fase = st.selectbox("fase", FASES, index=FASES.index(fase_default))
            tiempo_h = st.number_input("tiempo_h", min_value=0.0, value=0.0, step=0.1)
            voltaje_v = st.number_input("voltaje_v", value=12.0, step=0.01)
            corriente_a = st.number_input("corriente_a", value=0.0, step=0.01)
        with cols[2]:
            temperatura_bateria_c = st.number_input("temperatura_bateria_c", value=25.0, step=0.1)
            temperatura_ambiente_c = st.number_input("temperatura_ambiente_c", value=25.0, step=0.1)
            soc_pct = st.number_input("soc_pct", min_value=0.0, max_value=100.0, value=100.0, step=1.0)
            dod_pct = st.number_input("dod_pct", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
            capacidad_pct = st.number_input("capacidad_pct", min_value=0.0, max_value=120.0, value=100.0, step=1.0)
            ciclos_acumulados = st.number_input("ciclos_acumulados", min_value=0.0, value=0.0, step=1.0)
            mes_almacenamiento = st.number_input("mes_almacenamiento", min_value=0.0, value=0.0, step=0.1)
        if tipo_ensayo == "autodescarga":
            st.caption("Para autodescarga, el campo crítico es `mes_almacenamiento` junto con `capacidad_pct`.")
        elif tipo_ensayo == "ciclo_vida":
            st.caption("Para ciclo de vida, usa `ciclos_acumulados`, `dod_pct` y `capacidad_pct`.")
        elif tipo_ensayo == "vida_flotacion":
            st.caption("Para vida en flotación, la app usará `temperatura_bateria_c` como eje principal.")
        observacion = st.text_area("observacion", value="")
        submitted = st.form_submit_button("Agregar lectura")

    if submitted:
        record = {
            "fecha_hora": fecha_hora,
            "bateria_id": bateria_id,
            "serial_bateria": serial_bateria,
            "marca": marca,
            "modelo": modelo,
            "tipo_bateria": tipo_bateria,
            "capacidad_nominal_ah": capacidad_nominal_ah,
            "voltaje_nominal_v": voltaje_nominal_v,
            "tipo_ensayo": tipo_ensayo,
            "fase": fase,
            "tiempo_h": tiempo_h,
            "voltaje_v": voltaje_v,
            "corriente_a": corriente_a,
            "corriente_ca": corriente_a / capacidad_nominal_ah if capacidad_nominal_ah else None,
            "temperatura_bateria_c": temperatura_bateria_c,
            "temperatura_ambiente_c": temperatura_ambiente_c,
            "soc_pct": soc_pct,
            "dod_pct": dod_pct,
            "capacidad_pct": capacidad_pct,
            "ciclos_acumulados": ciclos_acumulados,
            "mes_almacenamiento": mes_almacenamiento,
            "observacion": observacion,
            "operario": operario,
            "modo_ingreso": "manual_app",
            "fuente_datos": "formulario_manual",
            "archivo_origen": "",
            "gabinete_id": "",
            "interseccion_id": "",
        }
        df_new = leer_datos_bateria_raw(record, modo_ingreso="manual_app")
        if st.session_state.df_bateria_raw is None:
            st.session_state.df_bateria_raw = df_new
        else:
            st.session_state.df_bateria_raw = pd.concat([st.session_state.df_bateria_raw, df_new], ignore_index=True)
        validacion = validar_dataframe_captura(st.session_state.df_bateria_raw)
        st.session_state.last_validation = validacion
        if validacion["ok"]:
            _, df_graficas = generar_df_baterias(modo=3, df_raw=st.session_state.df_bateria_raw)
            st.session_state.df_graficas = df_graficas
    if st.session_state.df_bateria_raw is not None:
        st.dataframe(st.session_state.df_bateria_raw, use_container_width=True)
    if st.session_state.df_graficas is not None:
        fig = graficar_mosaico_baterias(st.session_state.df_graficas, titulo="Lecturas manuales")
        st.session_state.last_figure = fig
        st.plotly_chart(fig, use_container_width=True)


def _render_validacion() -> None:
    df = st.session_state.df_bateria_raw
    if df is None:
        st.info("Aún no hay datos cargados o capturados. Usa CSV o formulario manual.")
        return

    resultado = validar_dataframe_captura(df)
    st.session_state.last_validation = resultado

    st.markdown('<div class="section-title">Resumen ejecutivo</div>', unsafe_allow_html=True)
    fechas = pd.to_datetime(df["fecha_hora"], errors="coerce")
    rango = "N/A"
    if fechas.notna().any():
        rango = f"{fechas.min().date()} a {fechas.max().date()}"
    ensayos_presentes = df["tipo_ensayo"].dropna().nunique() if "tipo_ensayo" in df.columns else 0
    cobertura_ensayos = round((ensayos_presentes / 6) * 100, 1)
    integridad = 100.0 if resultado["ok"] else max(0.0, 100.0 - (len(resultado["errores"]) * 12) - (len(resultado["advertencias"]) * 4))
    indice_global = _calcular_indice_global(df, resultado)

    metric_cols = st.columns(5)
    metric_cols[0].metric("Baterías", df["bateria_id"].nunique() if "bateria_id" in df.columns else 0)
    metric_cols[1].metric("Ensayos cubiertos", f"{ensayos_presentes}/6")
    metric_cols[2].metric("Cobertura", f"{cobertura_ensayos:.1f}%")
    metric_cols[3].metric("Integridad captura", f"{integridad:.1f}%")
    metric_cols[4].metric("Índice técnico", f"{indice_global:.1f}/100")

    st.caption(f"Rango de fechas del análisis: {rango}")

    st.markdown('<div class="section-title">KPIs por ensayo</div>', unsafe_allow_html=True)
    resumen_ensayos = _build_assay_summary(df)
    assay_cols = st.columns(3, gap="small")
    for idx, (_, row) in enumerate(resumen_ensayos.iterrows()):
        with assay_cols[idx % 3]:
            delta = f"{row['score']:.1f}/100"
            st.metric(row["nombre"], row["kpi_principal"], delta=delta)
            st.caption(row["detalle"])

    chart_cols = st.columns(2, gap="medium")
    with chart_cols[0]:
        st.plotly_chart(_fig_cobertura_ensayos(df), use_container_width=True)
        st.plotly_chart(_fig_estado_kpi(resumen_ensayos), use_container_width=True)
    with chart_cols[1]:
        st.plotly_chart(_fig_distribucion_principal(df), use_container_width=True)
        st.plotly_chart(_fig_resumen_temperatura_vida(df), use_container_width=True)

    st.markdown('<div class="section-title">Calidad del análisis</div>', unsafe_allow_html=True)
    quality_cols = st.columns(2, gap="medium")
    with quality_cols[0]:
        if resultado["errores"]:
            for item in resultado["errores"]:
                st.error(item)
        else:
            st.success("Sin errores bloqueantes en la captura analizada.")
    with quality_cols[1]:
        if resultado["advertencias"]:
            for item in resultado["advertencias"]:
                st.warning(item)
        else:
            st.info("Sin advertencias relevantes para el análisis actual.")


def _render_mosaico() -> None:
    fuentes = {
        "Curvas maestras": st.session_state.df_graficas_master,
        "Datos simulados": st.session_state.df_graficas_simulado,
        "Datos cargados/manuales": st.session_state.df_graficas,
    }
    disponible = {k: v for k, v in fuentes.items() if v is not None}
    if not disponible:
        st.info("No hay fuentes disponibles todavía. Genera o carga datos primero.")
        return
    fuente = st.selectbox("Fuente de datos", list(disponible.keys()))
    fig = graficar_mosaico_baterias(disponible[fuente], titulo=f"Mosaico: {fuente}")
    st.session_state.last_figure = fig
    st.plotly_chart(fig, use_container_width=True)
    st.download_button(
        "Descargar HTML del mosaico",
        data=fig.to_html(include_plotlyjs="cdn").encode("utf-8"),
        file_name=f"mosaico_{fuente.lower().replace(' ', '_')}.html",
        mime="text/html",
    )


def _render_base_datos() -> None:
    df = st.session_state.df_bateria_raw
    if df is None or df.empty:
        st.info("Aún no existe una base de datos disponible. Genera, carga o captura datos para visualizar `df_bateria_raw`.")
        return

    st.markdown('<div class="section-title">Base de datos fuente</div>', unsafe_allow_html=True)
    st.write("Esta vista muestra exclusivamente `df_bateria_raw`, la base de datos con la cual se generan los resultados del análisis.")

    metric_cols = st.columns(4)
    metric_cols[0].metric("Filas", len(df))
    metric_cols[1].metric("Columnas", len(df.columns))
    metric_cols[2].metric("Baterías", df["bateria_id"].nunique() if "bateria_id" in df.columns else 0)
    metric_cols[3].metric("Tipos de ensayo", df["tipo_ensayo"].nunique() if "tipo_ensayo" in df.columns else 0)

    st.dataframe(df, use_container_width=True, hide_index=True)


def _render_acerca() -> None:
    st.write("La app analiza baterías VRLA para respaldo operativo y seguimiento técnico.")
    st.write("Las curvas maestras son aproximaciones visuales basadas en ficha técnica y en el notebook del proyecto.")
    st.write("La aplicación soporta ingreso automático normalizado, CSV compacto y formulario manual.")
    st.write("Las curvas simuladas son útiles para exploración y demos, pero no reemplazan mediciones de laboratorio.")


def _fase_default(tipo_ensayo: str) -> str:
    mapping = {
        "carga": "carga",
        "descarga": "descarga",
        "autodescarga": "almacenamiento",
        "temperatura_capacidad": "referencia",
        "ciclo_vida": "degradacion",
        "vida_flotacion": "flotacion",
        "inspeccion_general": "reposo",
    }
    return mapping.get(tipo_ensayo, "referencia")


def _build_assay_summary(df: pd.DataFrame) -> pd.DataFrame:
    summaries = [
        _summary_descarga(df),
        _summary_carga(df),
        _summary_temp_capacidad(df),
        _summary_ciclo_vida(df),
        _summary_autodescarga(df),
        _summary_vida_flotacion(df),
    ]
    return pd.DataFrame(summaries)


def _summary_descarga(df: pd.DataFrame) -> dict:
    data = df[df["tipo_ensayo"] == "descarga"].copy()
    if data.empty:
        return _empty_summary("Descarga")
    volt_min = pd.to_numeric(data["voltaje_v"], errors="coerce").min()
    soc_med = pd.to_numeric(data["soc_pct"], errors="coerce").median()
    score = np.clip(((volt_min - 9.3) / (12.6 - 9.3)) * 100, 0, 100)
    return {
        "nombre": "Descarga",
        "kpi_principal": f"{volt_min:.2f} V mín",
        "detalle": f"SOC mediano {soc_med:.1f}% durante el ensayo",
        "score": score,
    }


def _summary_carga(df: pd.DataFrame) -> dict:
    data = df[df["tipo_ensayo"] == "carga"].copy()
    if data.empty:
        return _empty_summary("Carga")
    cap_max = pd.to_numeric(data["capacidad_pct"], errors="coerce").max()
    volt_max = pd.to_numeric(data["voltaje_v"], errors="coerce").max()
    score = np.clip(cap_max, 0, 100)
    return {
        "nombre": "Carga",
        "kpi_principal": f"{cap_max:.1f}% cap máx",
        "detalle": f"Voltaje máximo de carga {volt_max:.2f} V",
        "score": score,
    }


def _summary_temp_capacidad(df: pd.DataFrame) -> dict:
    data = df[df["tipo_ensayo"] == "temperatura_capacidad"].copy()
    if data.empty:
        return _empty_summary("Temp-capacidad")
    cap_mean = pd.to_numeric(data["capacidad_pct"], errors="coerce").mean()
    spread = pd.to_numeric(data["capacidad_pct"], errors="coerce").max() - pd.to_numeric(data["capacidad_pct"], errors="coerce").min()
    score = np.clip(cap_mean, 0, 100)
    return {
        "nombre": "Temp-capacidad",
        "kpi_principal": f"{cap_mean:.1f}% media",
        "detalle": f"Brecha térmica de capacidad {spread:.1f} pp",
        "score": score,
    }


def _summary_ciclo_vida(df: pd.DataFrame) -> dict:
    data = df[df["tipo_ensayo"] == "ciclo_vida"].copy()
    if data.empty:
        return _empty_summary("Ciclo de vida")
    ciclos_80 = _estimate_cycles_at_threshold(data, threshold=80)
    score = np.clip((ciclos_80 / 1200) * 100, 0, 100)
    return {
        "nombre": "Ciclo de vida",
        "kpi_principal": f"{ciclos_80:.0f} ciclos @80%",
        "detalle": "Capacidad proyectada antes de 80% de salud",
        "score": score,
    }


def _summary_autodescarga(df: pd.DataFrame) -> dict:
    data = df[df["tipo_ensayo"] == "autodescarga"].copy()
    if data.empty:
        return _empty_summary("Autodescarga")
    retencion_min = pd.to_numeric(data["capacidad_pct"], errors="coerce").min()
    retencion_mean = pd.to_numeric(data["capacidad_pct"], errors="coerce").mean()
    score = np.clip(retencion_mean, 0, 100)
    return {
        "nombre": "Autodescarga",
        "kpi_principal": f"{retencion_min:.1f}% mín",
        "detalle": f"Retención media de energía {retencion_mean:.1f}%",
        "score": score,
    }


def _summary_vida_flotacion(df: pd.DataFrame) -> dict:
    data = df[df["tipo_ensayo"] == "vida_flotacion"].copy()
    if data.empty:
        return _empty_summary("Vida flotación")
    vida_media = pd.to_numeric(data["vida_media_anios"], errors="coerce").mean()
    vida_min = pd.to_numeric(data["vida_media_anios"], errors="coerce").min()
    score = np.clip((vida_media / 12) * 100, 0, 100)
    return {
        "nombre": "Vida flotación",
        "kpi_principal": f"{vida_media:.1f} años",
        "detalle": f"Vida útil mínima esperada {vida_min:.1f} años",
        "score": score,
    }


def _empty_summary(nombre: str) -> dict:
    return {
        "nombre": nombre,
        "kpi_principal": "Sin datos",
        "detalle": "No hay información suficiente para este ensayo",
        "score": 0.0,
    }


def _estimate_cycles_at_threshold(data: pd.DataFrame, threshold: float) -> float:
    values = []
    if "serie" in data.columns:
        groups = data.groupby("serie")
    else:
        groups = [("global", data)]
    for _, chunk in groups:
        chunk = chunk.sort_values("ciclos_acumulados")
        y = pd.to_numeric(chunk["soh_pct"], errors="coerce")
        x = pd.to_numeric(chunk["ciclos_acumulados"], errors="coerce")
        valid = ~(x.isna() | y.isna())
        x = x[valid].to_numpy()
        y = y[valid].to_numpy()
        if len(x) < 2:
            continue
        below = np.where(y <= threshold)[0]
        if len(below) == 0:
            values.append(float(x[-1]))
        else:
            values.append(float(x[below[0]]))
    return float(np.mean(values)) if values else 0.0


def _calcular_indice_global(df: pd.DataFrame, resultado: dict) -> float:
    resumen = _build_assay_summary(df)
    base = resumen["score"].mean() if not resumen.empty else 0.0
    penalty = (len(resultado.get("errores", [])) * 8) + (len(resultado.get("advertencias", [])) * 2)
    return float(np.clip(base - penalty, 0, 100))


def _fig_cobertura_ensayos(df: pd.DataFrame) -> go.Figure:
    counts = df["tipo_ensayo"].value_counts().reindex(
        ["descarga", "carga", "temperatura_capacidad", "ciclo_vida", "autodescarga", "vida_flotacion"],
        fill_value=0,
    )
    fig = go.Figure(
        go.Bar(
            x=[_pretty_ensayo(x) for x in counts.index],
            y=counts.values,
            marker_color=["#ff595e", "#ff924c", "#ffca3a", "#8ac926", "#1982c4", "#6a4c93"],
            text=counts.values,
            textposition="outside",
        )
    )
    fig.update_layout(
        title="Cobertura de registros por ensayo",
        template="plotly_white",
        height=300,
        margin=dict(l=20, r=20, t=50, b=20),
        yaxis_title="Registros",
        xaxis_title="Ensayo",
        showlegend=False,
    )
    return fig


def _fig_estado_kpi(resumen: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=resumen["score"],
            y=resumen["nombre"],
            orientation="h",
            marker_color=["#00d084" if x >= 75 else "#ffb000" if x >= 50 else "#ef476f" for x in resumen["score"]],
            text=[f"{x:.0f}" for x in resumen["score"]],
            textposition="inside",
        )
    )
    fig.update_layout(
        title="Madurez técnica por ensayo",
        template="plotly_white",
        height=320,
        margin=dict(l=20, r=20, t=50, b=20),
        xaxis_title="Índice / 100",
        yaxis_title="",
        showlegend=False,
    )
    fig.update_xaxes(range=[0, 100])
    return fig


def _fig_distribucion_principal(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    carga = df[df["tipo_ensayo"] == "carga"]
    descarga = df[df["tipo_ensayo"] == "descarga"]
    auto = df[df["tipo_ensayo"] == "autodescarga"]
    if not carga.empty:
        fig.add_trace(go.Box(y=pd.to_numeric(carga["capacidad_pct"], errors="coerce"), name="Capacidad carga", marker_color="#00A6FF"))
    if not descarga.empty:
        fig.add_trace(go.Box(y=pd.to_numeric(descarga["voltaje_v"], errors="coerce"), name="Voltaje descarga", marker_color="#FF1F3D"))
    if not auto.empty:
        fig.add_trace(go.Box(y=pd.to_numeric(auto["capacidad_pct"], errors="coerce"), name="Retención autodescarga", marker_color="#8ac926"))
    fig.update_layout(
        title="Distribuciones críticas del desempeño",
        template="plotly_white",
        height=300,
        margin=dict(l=20, r=20, t=50, b=20),
        yaxis_title="Valor medido",
        showlegend=False,
    )
    return fig


def _fig_resumen_temperatura_vida(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    temp = df[df["tipo_ensayo"] == "temperatura_capacidad"].sort_values("temperatura_bateria_c")
    vida = df[df["tipo_ensayo"] == "vida_flotacion"].sort_values("temperatura_bateria_c")
    if not temp.empty:
        fig.add_trace(
            go.Scatter(
                x=pd.to_numeric(temp["temperatura_bateria_c"], errors="coerce"),
                y=pd.to_numeric(temp["capacidad_pct"], errors="coerce"),
                mode="lines+markers",
                name="Capacidad vs temperatura",
                line=dict(color="#ff7b00", width=3),
            )
        )
    if not vida.empty:
        fig.add_trace(
            go.Scatter(
                x=pd.to_numeric(vida["temperatura_bateria_c"], errors="coerce"),
                y=pd.to_numeric(vida["vida_media_anios"], errors="coerce"),
                mode="lines",
                name="Vida en flotación",
                line=dict(color="#1982c4", width=3, dash="dash"),
                yaxis="y2",
            )
        )
    fig.update_layout(
        title="Sensibilidad térmica del activo",
        template="plotly_white",
        height=300,
        margin=dict(l=20, r=20, t=50, b=20),
        xaxis_title="Temperatura (°C)",
        yaxis=dict(title="Capacidad (%)"),
        yaxis2=dict(title="Vida (años)", overlaying="y", side="right"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0.5, xanchor="center"),
    )
    return fig


def _fig_inicio_resumen() -> go.Figure:
    labels = ["Ingreso", "Análisis", "Decisión"]
    colors = ["#00d084", "#00A6FF", "#ffb000"]
    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=[1, 1, 1],
            hole=0.62,
            sort=False,
            direction="clockwise",
            marker=dict(
                colors=colors,
                line=dict(color="rgba(8,21,35,0.95)", width=6),
            ),
            textinfo="label",
            textfont=dict(size=15, color="#ecf4ff"),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_annotation(
        text="Ciclo de<br>uso",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=18, color="#ecf4ff"),
    )
    fig.update_layout(
        title="Ruta de valor del sistema",
        template="plotly_dark",
        height=320,
        margin=dict(l=20, r=20, t=55, b=20),
        paper_bgcolor="rgba(8,21,35,0.0)",
        plot_bgcolor="rgba(8,21,35,0.0)",
        showlegend=False,
    )
    return fig


def _pretty_ensayo(value: str) -> str:
    mapping = {
        "descarga": "Descarga",
        "carga": "Carga",
        "temperatura_capacidad": "Temp-capacidad",
        "ciclo_vida": "Ciclo vida",
        "autodescarga": "Autodescarga",
        "vida_flotacion": "Vida flotación",
    }
    return mapping.get(value, value)

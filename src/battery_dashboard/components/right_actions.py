from __future__ import annotations

from datetime import datetime
from io import BytesIO

import pandas as pd
import streamlit as st

from battery_dashboard.charts.graficas_baterias import graficar_mosaico_baterias
from battery_dashboard.data.generacion_baterias import generar_df_baterias


def render_right_actions() -> None:
    panel = st.container(key="battery_action_panel")
    with panel:
        top = st.container(key="action_region_top")
        bottom = st.container(key="action_region_bottom")

        with top:
            _render_action_section()

        with bottom:
            _render_clear_section()


def _render_action_section() -> None:
    group = st.container(key="action_group_acciones")
    with group:
        st.markdown("**ACCIONES**")
        _render_action_button("Generar curvas maestras", "quick_master", _generate_master)
        _render_action_button("Generar datos de calibración", "quick_sim", _generate_simulated)

        if _has_analysis_payload():
            raw_df = st.session_state.get("df_bateria_raw")
            if raw_df is not None:
                st.download_button(
                    "Descargar datos raw",
                    data=raw_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="analisis_baterias_raw.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            graphic_download = _build_graph_download()
            st.download_button(
                graphic_download["label"],
                data=graphic_download["data"],
                file_name=graphic_download["file_name"],
                mime=graphic_download["mime"],
                use_container_width=True,
            )

            pdf_bytes = _build_analysis_pdf()
            st.download_button(
                "Descargar análisis",
                data=pdf_bytes,
                file_name="ficha_analisis_baterias.pdf",
                mime="application/pdf",
                use_container_width=True,
            )


def _render_clear_section() -> None:
    group = st.container(key="action_group_limpiar")
    with group:
        st.markdown("**LIMPIAR**")
        _render_action_button("Limpiar datos", "quick_clear", _clear_data)


def _render_action_button(label: str, key: str, handler) -> None:
    if st.button(label, key=key, use_container_width=True):
        handler()
        st.rerun()


def _generate_master() -> None:
    df_raw, df_graficas = generar_df_baterias(modo=1)
    st.session_state.df_raw_master = df_raw
    st.session_state.df_graficas_master = df_graficas
    st.session_state.df_bateria_raw = df_raw
    st.session_state.df_graficas = df_graficas
    st.session_state.last_figure = graficar_mosaico_baterias(df_graficas, titulo="Curvas maestras VRLA")
    st.session_state.active_page = "Validación"


def _generate_simulated() -> None:
    df_raw, df_graficas = generar_df_baterias(modo=2, n_baterias=3, seed=42)
    st.session_state.df_raw_simulado = df_raw
    st.session_state.df_graficas_simulado = df_graficas
    st.session_state.df_bateria_raw = df_raw
    st.session_state.df_graficas = df_graficas
    st.session_state.last_figure = graficar_mosaico_baterias(df_graficas, titulo="Datos simulados VRLA")
    st.session_state.active_page = "Validación"


def _clear_data() -> None:
    for key in [
        "df_bateria_raw",
        "df_graficas",
        "df_raw_master",
        "df_graficas_master",
        "df_raw_simulado",
        "df_graficas_simulado",
        "last_validation",
        "last_figure",
    ]:
        st.session_state[key] = None
    st.session_state.active_page = "Inicio"
    st.session_state.selected_mode = "Curvas maestras"


def _has_analysis_payload() -> bool:
    return any(
        st.session_state.get(key) is not None
        for key in ["df_bateria_raw", "df_graficas", "last_validation", "last_figure"]
    )


def _build_graph_download() -> dict[str, bytes | str]:
    figure = st.session_state.get("last_figure")
    if figure is None:
        return {
            "label": "Descargar gráfica HTML",
            "data": b"",
            "file_name": "mosaico_baterias.html",
            "mime": "text/html",
        }

    try:
        image_bytes = figure.to_image(format="png")
        return {
            "label": "Descargar gráfica PNG",
            "data": image_bytes,
            "file_name": "mosaico_baterias.png",
            "mime": "image/png",
        }
    except Exception:
        html_bytes = figure.to_html(include_plotlyjs="cdn").encode("utf-8")
        return {
            "label": "Descargar gráfica HTML",
            "data": html_bytes,
            "file_name": "mosaico_baterias.html",
            "mime": "text/html",
        }


def _build_analysis_pdf() -> bytes:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen import canvas
    except Exception:
        return _build_fallback_pdf_bytes()

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    x_margin = 46
    y = height - 46

    pdf.setTitle("Ficha de análisis de baterías")
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(x_margin, y, "Ficha de análisis de baterías VRLA")
    y -= 22

    pdf.setFont("Helvetica", 10)
    pdf.drawString(x_margin, y, f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    y -= 18
    pdf.drawString(x_margin, y, f"Fuente activa: {_detect_active_source()}")
    y -= 22

    for line in _build_analysis_lines():
        if y < 110:
            pdf.showPage()
            y = height - 46
            pdf.setFont("Helvetica", 10)
        pdf.drawString(x_margin, y, line[:110])
        y -= 15

    figure = st.session_state.get("last_figure")
    if figure is not None:
        try:
            image_bytes = figure.to_image(format="png")
            image = ImageReader(BytesIO(image_bytes))
            img_width = width - (2 * x_margin)
            img_height = img_width * 0.82
            if y - img_height < 40:
                pdf.showPage()
                y = height - 46
            pdf.drawImage(image, x_margin, max(36, y - img_height), width=img_width, height=img_height, preserveAspectRatio=True, mask="auto")
        except Exception:
            pass

    pdf.save()
    return buffer.getvalue()


def _build_fallback_pdf_bytes() -> bytes:
    lines = _build_analysis_lines()
    text = "\n".join(lines)
    safe_text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 10 Tf 40 780 Td 14 TL ({safe_text.replace(chr(10), ') Tj T* (')}) Tj ET"
    objects = [
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
        "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj",
        f"4 0 obj << /Length {len(stream)} >> stream\n{stream}\nendstream endobj",
        "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj",
    ]
    pdf = "%PDF-1.4\n"
    offsets = []
    for obj in objects:
        offsets.append(len(pdf.encode("utf-8")))
        pdf += obj + "\n"
    xref_start = len(pdf.encode("utf-8"))
    pdf += f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n"
    for offset in offsets:
        pdf += f"{offset:010d} 00000 n \n"
    pdf += f"trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF"
    return pdf.encode("utf-8")


def _build_analysis_lines() -> list[str]:
    raw_df = st.session_state.get("df_bateria_raw")
    validation = st.session_state.get("last_validation") or {}
    lines = [
        f"Fuente activa: {_detect_active_source()}",
        f"Filas capturadas: {len(raw_df) if isinstance(raw_df, pd.DataFrame) else 0}",
        f"Baterias unicas: {raw_df['bateria_id'].nunique() if isinstance(raw_df, pd.DataFrame) and 'bateria_id' in raw_df.columns else 0}",
        f"Tipos de ensayo: {raw_df['tipo_ensayo'].nunique() if isinstance(raw_df, pd.DataFrame) and 'tipo_ensayo' in raw_df.columns else 0}",
        f"Validacion OK: {validation.get('ok', False)}",
    ]
    errores = validation.get("errores", [])
    advertencias = validation.get("advertencias", [])
    if errores:
        lines.append("Errores:")
        lines.extend([f"- {item}" for item in errores[:8]])
    if advertencias:
        lines.append("Advertencias:")
        lines.extend([f"- {item}" for item in advertencias[:8]])
    if not errores and not advertencias:
        lines.append("Sin errores ni advertencias registradas.")
    return lines


def _detect_active_source() -> str:
    raw = st.session_state.get("df_bateria_raw")
    if raw is None:
        return "Sin fuente activa"
    if raw is st.session_state.get("df_raw_master"):
        return "Curvas maestras"
    if raw is st.session_state.get("df_raw_simulado"):
        return "Datos simulados"
    modos = []
    if isinstance(raw, pd.DataFrame) and "modo_ingreso" in raw.columns:
        modos = [str(item) for item in raw["modo_ingreso"].dropna().unique().tolist()]
    if "manual_app" in modos:
        return "Formulario manual"
    if "csv_compacto" in modos:
        return "Cargue CSV"
    if "automatico" in modos:
        return "Automático"
    return "Datos cargados"

from pathlib import Path

import streamlit as st


def render_logo_panel() -> None:
    logo_path = Path(__file__).resolve().parents[3] / "app_assets" / "logos" / "Prudencia_SEMA-fin.png"
    panel = st.container(key="logo_panel")
    with panel:
        if logo_path.exists():
            st.image(str(logo_path), use_container_width=True)
        else:
            st.markdown(
                """
                <div class="logo-fallback">
                  <div class="panel-title">SEMA</div>
                  <div class="map-title">Análisis de Baterías</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

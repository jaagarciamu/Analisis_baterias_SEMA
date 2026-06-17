import streamlit as st


def render_top_bar() -> None:
    panel = st.container(key="top_title_panel")
    with panel:
        st.markdown('<div class="hero-title">Centro de análisis</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="section-hero-title">{st.session_state.active_page}</div>', unsafe_allow_html=True)
        st.caption("Evaluación técnica de baterías VRLA para respaldo operativo")

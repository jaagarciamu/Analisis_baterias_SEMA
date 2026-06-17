from pathlib import Path

import streamlit as st


def load_global_theme(css_path: Path) -> None:
    css = css_path.read_text(encoding="utf-8") if css_path.exists() else ""
    font_imports = """
    @import url('https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600;700&display=swap');
    @import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined');
    """
    st.markdown(f"<style>{font_imports}\n{css}</style>", unsafe_allow_html=True)

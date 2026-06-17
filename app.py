from pathlib import Path
import sys

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from battery_dashboard.state import initialize_state
from battery_dashboard.ui.theme import load_global_theme
from battery_dashboard.ui.layout import render_app


def main() -> None:
    st.set_page_config(
        page_title="Análisis de Baterías SEMA",
        page_icon="🔋",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    initialize_state()
    load_global_theme(ROOT_DIR / "app_assets" / "styles" / "control_center.css")
    render_app()


if __name__ == "__main__":
    main()

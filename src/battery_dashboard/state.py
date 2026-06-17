import streamlit as st


DEFAULT_STATE = {
    "active_page": "Inicio",
    "df_bateria_raw": None,
    "df_graficas": None,
    "df_raw_master": None,
    "df_graficas_master": None,
    "df_raw_simulado": None,
    "df_graficas_simulado": None,
    "last_validation": None,
    "selected_mode": "Curvas maestras",
    "last_figure": None,
}


def initialize_state() -> None:
    for key, value in DEFAULT_STATE.items():
        if key not in st.session_state:
            st.session_state[key] = value

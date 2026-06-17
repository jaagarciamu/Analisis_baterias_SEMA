import streamlit as st

MENU_GROUPS = [
    ("Principal", ["Inicio"]),
    ("Ingreso de datos", ["Curvas maestras", "Cargar CSV", "Formulario manual"]),
    ("Resultados", ["Análisis", "Base de datos", "Mosaico de gráficas", "Acerca del proyecto"]),
]

PAGE_TARGETS = {
    "Inicio": "Inicio",
    "Curvas maestras": "Curvas maestras",
    "Cargar CSV": "Cargar CSV",
    "Formulario manual": "Formulario manual",
    "Análisis": "Validación",
    "Base de datos": "Base de datos",
    "Mosaico de gráficas": "Mosaico de gráficas",
    "Acerca del proyecto": "Acerca del proyecto",
}


def render_left_menu() -> None:
    panel = st.container(key="battery_menu_panel")
    with panel:
        top = st.container(key="menu_region_top")
        middle = st.container(key="menu_region_middle")
        bottom = st.container(key="menu_region_bottom")

        with top:
            _render_menu_section("Principal", ["Inicio"])

        with middle:
            _render_menu_section("Ingreso de datos", ["Curvas maestras", "Cargar CSV", "Formulario manual"])

        with bottom:
            _render_menu_section("Resultados", ["Análisis", "Base de datos", "Mosaico de gráficas", "Acerca del proyecto"])


def _render_menu_section(title: str, pages: list[str]) -> None:
    group_key = title.lower().replace(" ", "_")
    group = st.container(key=f"menu_group_{group_key}")
    with group:
        st.markdown(f"**{title.upper()}**")
        for page in pages:
            _render_menu_button(page)


def _render_menu_button(page: str) -> None:
    target_page = PAGE_TARGETS[page]
    is_active = st.session_state.active_page == target_page
    label = f"● {page}" if is_active else page
    if st.button(label, key=f"menu_{target_page}", use_container_width=True):
        st.session_state.active_page = target_page
        st.rerun()

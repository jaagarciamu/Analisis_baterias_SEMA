import streamlit as st

from battery_dashboard.components.base import render_shell
from battery_dashboard.components.content_panel import render_content_panel
from battery_dashboard.components.left_links import render_left_links
from battery_dashboard.components.left_menu import render_left_menu
from battery_dashboard.components.logo_panel import render_logo_panel
from battery_dashboard.components.right_actions import render_right_actions
from battery_dashboard.components.top_bar import render_top_bar


def render_app() -> None:
    render_shell()
    logo_col, menu_col, center_col, right_col = st.columns(
        [0.60, 1.05, 8.4, 1.05],
        gap="small",
    )

    with logo_col:
        render_logo_panel()
        render_left_links()

    with menu_col:
        render_left_menu()

    with center_col:
        render_top_bar()
        render_content_panel()

    with right_col:
        render_right_actions()

from pathlib import Path

import streamlit as st

from battery_dashboard.config import EXTERNAL_LINKS


def render_left_links() -> None:
    links_dir = Path(__file__).resolve().parents[3] / "app_assets" / "logos" / "links"
    panel = st.container(key="left_links_panel")
    with panel:
        st.caption("Enlaces")
        for key, item in EXTERNAL_LINKS.items():
            logo_path = links_dir / item["logo"]
            link_card = st.container(key=f"link_card_{key.lower().replace(' ', '_')}")
            with link_card:
                if logo_path.exists():
                    st.image(str(logo_path), use_container_width=True)
                st.link_button(item["label"], item["url"], use_container_width=True)

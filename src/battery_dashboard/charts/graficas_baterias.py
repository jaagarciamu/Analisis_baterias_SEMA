from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


ROJOS_DESCARGA = {
    "2C": "#7f0000",
    "1C": "#a50f15",
    "0.6C": "#cb181d",
    "0.4C": "#ef3b2c",
    "0.2C": "#fb6a4a",
    "0.1C": "#fc9272",
    "0.05C": "#fcbba1",
}

ROJOS_AUTO = {
    "0°C": "#ff4d4d",
    "10°C": "#ff3333",
    "20°C": "#ff1f1f",
    "30°C": "#e60000",
    "40°C": "#cc0000",
}

COLORES_CARGA = {
    "Capacidad de carga": "#00A6FF",
    "Corriente de carga": "#0092E6",
    "Voltaje de carga": "#FF1F3D",
    "100% DOD": "#FF1F3D",
    "50% DOD": "#FF6B6B",
    "DOD 100%": "#FF1F3D",
    "DOD 50%": "#FF6B6B",
}

GRISES_BANDAS = {
    "100%DOD": "rgba(130,130,130,0.72)",
    "50%DOD": "rgba(165,165,165,0.78)",
    "30%DOD": "rgba(190,190,190,0.82)",
}


def graficar_mosaico_baterias(
    df_graficas: pd.DataFrame,
    titulo: str = "Curvas técnicas simuladas - Batería VRLA 12V",
    subtitulo: str = "Modelo de referencia FL12-55GS | Datos consolidados en un único DataFrame",
    width: int = 816,
    height: int = 1248,
    mostrar_leyendas: bool = False,
) -> go.Figure:
    fig = make_subplots(
        rows=3,
        cols=2,
        subplot_titles=[
            "Característica de descarga",
            "Característica de carga",
            "Temperatura vs capacidad",
            "Profundidad de descarga vs ciclo de vida",
            "Curvas de autodescarga",
            "Temperatura vs vida útil en flotación",
        ],
        horizontal_spacing=0.12,
        vertical_spacing=0.13,
        row_heights=[1.0, 1.0, 1.0],
        column_widths=[1.0, 1.0],
    )

    _plot_descarga(fig, df_graficas, mostrar_leyendas)
    _plot_carga(fig, df_graficas, mostrar_leyendas)
    _plot_temp_capacidad(fig, df_graficas, mostrar_leyendas)
    _plot_ciclo_vida(fig, df_graficas, mostrar_leyendas)
    _plot_autodescarga(fig, df_graficas, mostrar_leyendas)
    _plot_vida_flotacion(fig, df_graficas, mostrar_leyendas)
    _apply_axes(fig)
    _apply_layout(fig, titulo=titulo, subtitulo=subtitulo, width=width, height=height, mostrar_leyendas=mostrar_leyendas)
    return fig


def _plot_descarga(fig: go.Figure, df_graficas: pd.DataFrame, mostrar_leyendas: bool) -> None:
    df_g1 = df_graficas[df_graficas["grafica"] == "descarga"].copy()
    orden = ["2C", "1C", "0.6C", "0.4C", "0.2C", "0.1C", "0.05C"]

    for serie in orden:
        df_s = df_g1[df_g1["serie"] == serie].sort_values("x")
        if df_s.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=df_s["x"],
                y=df_s["y"],
                mode="lines",
                name=serie,
                legendgroup="descarga",
                showlegend=mostrar_leyendas,
                line=dict(color=ROJOS_DESCARGA[serie], width=1.5),
                hovertemplate=(
                    f"<b>{serie}</b><br>"
                    "Tiempo: %{x:.3f} h<br>"
                    "Voltaje: %{y:.2f} V"
                    "<extra></extra>"
                ),
            ),
            row=1,
            col=1,
        )


def _plot_carga(fig: go.Figure, df_graficas: pd.DataFrame, mostrar_leyendas: bool) -> None:
    df_g2 = df_graficas[df_graficas["grafica"] == "carga"].copy()
    orden = [
        "Capacidad de carga",
        "Corriente de carga",
        "Voltaje de carga",
        "DOD 100%",
        "DOD 50%",
        "100% DOD",
        "50% DOD",
    ]

    for serie in orden:
        df_s = df_g2[df_g2["serie"] == serie].sort_values("x")
        if df_s.empty:
            continue
        y_panel, y_real, unidad = _serie_carga_a_escala_visual(df_s, serie)
        dash_style = "dash" if serie in ["100% DOD", "50% DOD", "DOD 100%", "DOD 50%"] else "solid"
        customdata = np.stack([y_real, np.array([unidad] * len(df_s), dtype=object)], axis=-1)

        fig.add_trace(
            go.Scatter(
                x=df_s["x"],
                y=y_panel,
                mode="lines",
                name=serie,
                legendgroup="carga",
                showlegend=mostrar_leyendas,
                line=dict(color=COLORES_CARGA[serie], width=1.5, dash=dash_style),
                customdata=customdata,
                hovertemplate=(
                    f"<b>{serie}</b><br>"
                    "Tiempo: %{x:.1f} h<br>"
                    "Valor real: %{customdata[0]:.2f} %{customdata[1]}"
                    "<extra></extra>"
                ),
            ),
            row=1,
            col=2,
        )


def _plot_temp_capacidad(fig: go.Figure, df_graficas: pd.DataFrame, mostrar_leyendas: bool) -> None:
    df_g3 = df_graficas[df_graficas["grafica"] == "temp_capacidad"].copy().sort_values("x")
    if df_g3.empty:
        return

    x = pd.to_numeric(df_g3["x"], errors="coerce").to_numpy()
    y = pd.to_numeric(df_g3["y"], errors="coerce").to_numpy()
    mask = ~(np.isnan(x) | np.isnan(y))
    x = x[mask]
    y = y[mask]
    if len(x) == 0:
        return

    if len(x) >= 2:
        x_suave = np.linspace(float(np.min(x)), float(np.max(x)), 300)
        y_suave = np.interp(x_suave, x, y)
    else:
        x_suave = x
        y_suave = y

    fig.add_trace(
        go.Scatter(
            x=x_suave,
            y=y_suave,
            mode="lines",
            name="Temperatura vs capacidad",
            showlegend=mostrar_leyendas,
            line=dict(color="#FF2B2B", width=1.8),
            hovertemplate=(
                "Temperatura: %{x:.1f} °C<br>"
                "Capacidad: %{y:.1f}%"
                "<extra></extra>"
            ),
        ),
        row=2,
        col=1,
    )


def _plot_ciclo_vida(fig: go.Figure, df_graficas: pd.DataFrame, mostrar_leyendas: bool) -> None:
    df_g4 = df_graficas[df_graficas["grafica"] == "ciclo_vida"].copy()

    for serie in ["100%DOD", "50%DOD", "30%DOD"]:
        df_s = df_g4[df_g4["serie"] == serie].sort_values("x")
        if df_s.empty:
            continue

            # unreachable
        fig.add_trace(
            go.Scatter(
                x=df_s["x"],
                y=df_s["y_sup"],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            ),
            row=2,
            col=2,
        )

        fig.add_trace(
            go.Scatter(
                x=df_s["x"],
                y=df_s["y_inf"],
                mode="lines",
                fill="tonexty",
                fillcolor=GRISES_BANDAS.get(serie, "rgba(170,170,170,0.75)"),
                line=dict(width=0),
                name=serie,
                showlegend=mostrar_leyendas,
                hovertemplate=(
                    f"<b>{serie}</b><br>"
                    "Ciclos: %{x:.0f}<br>"
                    "Capacidad aprox.: %{y:.1f}%"
                    "<extra></extra>"
                ),
            ),
            row=2,
            col=2,
        )


def _plot_autodescarga(fig: go.Figure, df_graficas: pd.DataFrame, mostrar_leyendas: bool) -> None:
    df_g5 = df_graficas[df_graficas["grafica"] == "autodescarga"].copy()

    for serie in ["0°C", "10°C", "20°C", "30°C", "40°C"]:
        df_s = df_g5[df_g5["serie"] == serie].sort_values("x")
        if df_s.empty:
            continue

        fig.add_trace(
            go.Scatter(
                x=df_s["x"],
                y=df_s["y"],
                mode="lines",
                name=serie,
                showlegend=mostrar_leyendas,
                line=dict(color=ROJOS_AUTO[serie], width=1.4),
                hovertemplate=(
                    f"<b>{serie}</b><br>"
                    "Mes: %{x:.1f}<br>"
                    "Capacidad: %{y:.1f}%"
                    "<extra></extra>"
                ),
            ),
            row=3,
            col=1,
        )

        ultimo = df_s.iloc[-1]
        fig.add_annotation(
            x=float(ultimo["x"]) + 0.15,
            y=float(ultimo["y"]),
            text=serie,
            showarrow=False,
            font=dict(size=8, color="rgba(60,60,60,0.95)"),
            row=3,
            col=1,
        )


def _plot_vida_flotacion(fig: go.Figure, df_graficas: pd.DataFrame, mostrar_leyendas: bool) -> None:
    df_g6 = df_graficas[df_graficas["grafica"] == "vida_flotacion"].copy().sort_values("x")
    if df_g6.empty:
        return

    fig.add_trace(
        go.Scatter(
            x=df_g6["x"],
            y=df_g6["y_sup"],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip",
        ),
        row=3,
        col=2,
    )

    fig.add_trace(
        go.Scatter(
            x=df_g6["x"],
            y=df_g6["y_inf"],
            mode="lines",
            fill="tonexty",
            fillcolor="rgba(170,170,170,0.75)",
            line=dict(width=0),
            name="Rango vida útil",
            showlegend=mostrar_leyendas,
            hovertemplate=(
                "Temperatura: %{x:.1f} °C<br>"
                "Vida aprox.: %{y:.1f} años"
                "<extra></extra>"
            ),
        ),
        row=3,
        col=2,
    )

    fig.add_trace(
        go.Scatter(
            x=df_g6["x"],
            y=df_g6["y_sup"],
            mode="lines",
            line=dict(color="rgba(70,70,70,0.85)", width=0.8),
            showlegend=False,
            hoverinfo="skip",
        ),
        row=3,
        col=2,
    )

    fig.add_trace(
        go.Scatter(
            x=df_g6["x"],
            y=df_g6["y_inf"],
            mode="lines",
            line=dict(color="rgba(70,70,70,0.85)", width=0.8),
            showlegend=False,
            hoverinfo="skip",
        ),
        row=3,
        col=2,
    )


def _apply_axes(fig: go.Figure) -> None:
    fig.update_xaxes(
        type="log",
        range=[np.log10(1 / 60), np.log10(20)],
        tickvals=[1 / 60, 2 / 60, 4 / 60, 6 / 60, 8 / 60, 10 / 60, 20 / 60, 40 / 60, 1, 2, 4, 6, 8, 10, 20],
        ticktext=["1", "2", "4", "6", "8", "10", "20", "40", "1", "2", "4", "6", "8", "10", "20"],
        title_text="Tiempo de descarga",
        row=1,
        col=1,
    )
    fig.update_yaxes(range=[7, 13], dtick=1, title_text="Voltaje (V)", row=1, col=1)

    fig.update_xaxes(
        range=[0, 24],
        tickvals=[0, 4, 8, 12, 16, 20, 24],
        title_text="Tiempo (hora)",
        row=1,
        col=2,
    )
    fig.update_yaxes(
        range=[0, 120],
        tickvals=[0, 20, 40, 60, 80, 100, 120],
        title_text="Escala visual",
        row=1,
        col=2,
    )

    fig.update_xaxes(
        range=[-20, 50],
        tickvals=[-20, -10, 0, 10, 20, 30, 40, 50],
        title_text="Temperatura ambiente (°C)",
        row=2,
        col=1,
    )
    fig.update_yaxes(
        range=[0, 120],
        tickvals=[0, 20, 40, 60, 80, 100, 120],
        title_text="Capacidad (%)",
        row=2,
        col=1,
    )

    fig.update_xaxes(
        range=[0, 1400],
        tickvals=[0, 200, 400, 600, 800, 1000, 1200, 1400],
        title_text="Número de ciclos",
        row=2,
        col=2,
    )
    fig.update_yaxes(
        range=[0, 120],
        tickvals=[0, 20, 40, 60, 80, 100, 120],
        title_text="Capacidad (%)",
        row=2,
        col=2,
    )

    fig.update_xaxes(
        range=[0, 18],
        tickvals=[0, 3, 6, 9, 12, 15, 18],
        title_text="Tiempo de almacenamiento (meses)",
        row=3,
        col=1,
    )
    fig.update_yaxes(
        range=[40, 100],
        tickvals=[40, 50, 60, 70, 80, 90, 100],
        title_text="Capacidad (%)",
        row=3,
        col=1,
    )

    fig.update_xaxes(
        range=[10, 60],
        tickvals=[10, 20, 30, 40, 50, 60],
        title_text="Temperatura ambiente (°C)",
        row=3,
        col=2,
    )
    fig.update_yaxes(
        range=[0, 15],
        tickvals=[0, 3, 6, 9, 12, 15],
        title_text="Vida (año)",
        row=3,
        col=2,
    )


def _apply_layout(
    fig: go.Figure,
    titulo: str,
    subtitulo: str,
    width: int,
    height: int,
    mostrar_leyendas: bool,
) -> None:
    fig.update_layout(
        title=dict(
            text=f"<b>{titulo}</b><br><sup>{subtitulo}</sup>",
            x=0.5,
            xanchor="center",
            font=dict(size=22, color="#2b2b2b"),
        ),
        width=width,
        height=height,
        template="plotly_white",
        margin=dict(l=70, r=35, t=125, b=70),
        paper_bgcolor="white",
        plot_bgcolor="white",
        hovermode="closest",
        showlegend=mostrar_leyendas,
        font=dict(color="#2b2b2b"),
    )

    fig.update_xaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor="rgba(0,0,0,0.45)",
        zeroline=False,
        linecolor="black",
        linewidth=1,
        mirror=True,
        ticks="outside",
        ticklen=4,
        tickfont=dict(size=8, color="#2b2b2b"),
        title=dict(font=dict(size=10, color="#2b2b2b")),
        automargin=True,
    )
    fig.update_yaxes(
        showgrid=True,
        gridwidth=1,
        gridcolor="rgba(0,0,0,0.45)",
        zeroline=False,
        linecolor="black",
        linewidth=1,
        mirror=True,
        ticks="outside",
        ticklen=4,
        tickfont=dict(size=8, color="#2b2b2b"),
        title=dict(font=dict(size=10, color="#2b2b2b")),
        automargin=True,
    )

    for annotation in fig["layout"]["annotations"]:
        annotation["font"] = dict(size=12, color="#2b2b2b")
        if annotation["text"] in {
            "Característica de descarga",
            "Característica de carga",
            "Temperatura vs capacidad",
            "Profundidad de descarga vs ciclo de vida",
            "Curvas de autodescarga",
            "Temperatura vs vida útil en flotación",
        }:
            annotation["yshift"] = -10
            annotation["yanchor"] = "bottom"


def _serie_carga_a_escala_visual(df_s: pd.DataFrame, serie: str) -> tuple[np.ndarray, np.ndarray, str]:
    y_original = pd.to_numeric(df_s["y_original"], errors="coerce").to_numpy()

    if serie == "Capacidad de carga":
        return y_original, y_original, "%"
    if serie == "Corriente de carga":
        return (y_original / 0.12) * 120, y_original, "CA"
    return ((y_original - 10.0) / (14.5 - 10.0)) * 120, y_original, "V"

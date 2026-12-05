from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from analysis.pipeline import DATA_PATH, safe_ratio

STATIC_OUT = BASE_DIR / "outputs" / "static"
ANIM_OUT = BASE_DIR / "outputs" / "animations"
TABLE_OUT = BASE_DIR / "outputs" / "tables"


def _load_prepared() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(DATA_PATH)
    df.columns = [c.strip() for c in df.columns]

    filtered = df[
        df["Soil_Type"].isin(["Loamy", "Clay"])
        & df["pH_Value"].between(5.5, 7.5, inclusive="both")
    ].copy()

    for col in ["Nitrogen", "Phosphorus", "Potassium", "pH_Value", "Temperature", "Humidity", "Rainfall"]:
        filtered[col] = pd.to_numeric(filtered[col], errors="coerce")

    filtered = filtered.dropna(subset=["Nitrogen", "Phosphorus", "Potassium", "Crop"]).copy()
    filtered["N_to_P"] = safe_ratio(filtered["Nitrogen"], filtered["Phosphorus"])
    filtered["N_to_K"] = safe_ratio(filtered["Nitrogen"], filtered["Potassium"])
    filtered["P_to_K"] = safe_ratio(filtered["Phosphorus"], filtered["Potassium"])
    filtered["NPK_sum"] = filtered["Nitrogen"] + filtered["Phosphorus"] + filtered["Potassium"]

    comp = filtered[filtered["Crop"].isin(["Rice", "Maize"])].copy()
    return filtered, comp


def generate_visuals() -> dict:
    STATIC_OUT.mkdir(parents=True, exist_ok=True)
    ANIM_OUT.mkdir(parents=True, exist_ok=True)
    TABLE_OUT.mkdir(parents=True, exist_ok=True)

    filtered, comp = _load_prepared()

    plt.style.use("dark_background")
    bg_color = "#111318"
    panel_color = "#181c24"
    rice_color = "#e11d48"   # crimson
    maize_color = "#38bdf8"  # slate/sky accent

    # 1. Static Chart 1: Mean NPK Synergy Ratios (Rice vs Maize)
    ratios = ["N_to_P", "N_to_K", "P_to_K"]
    labels = ["N : P Ratio", "N : K Ratio", "P : K Ratio"]
    means = comp.groupby("Crop")[ratios].mean()

    x = np.arange(len(labels))
    width = 0.36

    fig, ax = plt.subplots(figsize=(8.5, 4.8), facecolor=bg_color)
    ax.set_facecolor(panel_color)

    rice_vals = [means.loc["Rice", r] for r in ratios]
    maize_vals = [means.loc["Maize", r] for r in ratios]

    ax.bar(x - width / 2, rice_vals, width, label="Rice", color=rice_color, edgecolor="none")
    ax.bar(x + width / 2, maize_vals, width, label="Maize", color=maize_color, edgecolor="none")

    ax.set_title("Mean NPK Synergy Ratios: Rice vs. Maize (Loamy/Clay, pH 5.5–7.5)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Mean Ratio")
    ax.grid(axis="y", linestyle="--", alpha=0.25)
    ax.legend(frameon=True, facecolor=bg_color, edgecolor="#334155")
    fig.tight_layout()
    ratio_bar_path = STATIC_OUT / "npk_ratios_comparison.png"
    fig.savefig(ratio_bar_path, dpi=160)
    plt.close(fig)

    # 2. Static Chart 2: N vs K Scatter by Crop
    fig, ax = plt.subplots(figsize=(8.5, 4.8), facecolor=bg_color)
    ax.set_facecolor(panel_color)

    for crop, color in [("Rice", rice_color), ("Maize", maize_color)]:
        sub = comp[comp["Crop"] == crop]
        ax.scatter(
            sub["Nitrogen"],
            sub["Potassium"],
            s=18,
            alpha=0.6,
            label=crop,
            color=color,
            edgecolors="none",
        )

    ax.set_title("Nitrogen vs. Potassium Distribution (Rice vs. Maize)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Nitrogen (mg/kg)")
    ax.set_ylabel("Potassium (mg/kg)")
    ax.grid(True, linestyle="--", alpha=0.2)
    ax.legend(frameon=True, facecolor=bg_color, edgecolor="#334155")
    fig.tight_layout()
    nk_scatter_path = STATIC_OUT / "n_vs_k_scatter.png"
    fig.savefig(nk_scatter_path, dpi=160)
    plt.close(fig)

    # 3. Interactive Plotly HTML Chart
    fig_p = go.Figure()
    for crop, color in [("Rice", rice_color), ("Maize", maize_color)]:
        sub = comp[comp["Crop"] == crop]
        fig_p.add_trace(
            go.Box(
                y=sub["N_to_K"],
                name=crop,
                marker_color=color,
                boxmean="sd",
            )
        )
    fig_p.update_layout(
        title="N:K Synergy Ratio Spread (Rice vs. Maize)",
        yaxis_title="N : K Ratio",
        template="plotly_dark",
        paper_bgcolor=bg_color,
        plot_bgcolor=panel_color,
        margin=dict(l=40, r=20, t=50, b=40),
        height=420,
    )
    plotly_path = STATIC_OUT / "nk_ratio_boxplot.html"
    fig_p.write_html(str(plotly_path), include_plotlyjs="cdn", full_html=False)

    # 4. Animated GIF: Cumulative Mean N:P Ratio Progression
    fig_a, ax_a = plt.subplots(figsize=(8.0, 4.5), facecolor=bg_color)
    ax_a.set_facecolor(panel_color)

    rice_np = comp[comp["Crop"] == "Rice"]["N_to_P"].dropna().reset_index(drop=True).head(120)
    maize_np = comp[comp["Crop"] == "Maize"]["N_to_P"].dropna().reset_index(drop=True).head(120)
    n_frames = min(len(rice_np), len(maize_np), 40)

    rice_cum = rice_np.iloc[:n_frames].expanding().mean()
    maize_cum = maize_np.iloc[:n_frames].expanding().mean()

    line_r, = ax_a.plot([], [], color=rice_color, linewidth=2.2, label="Rice (Cumulative Mean N:P)")
    line_m, = ax_a.plot([], [], color=maize_color, linewidth=2.2, label="Maize (Cumulative Mean N:P)")

    ax_a.set_xlim(1, n_frames)
    y_min = min(rice_cum.min(), maize_cum.min()) * 0.9
    y_max = max(rice_cum.max(), maize_cum.max()) * 1.1
    ax_a.set_ylim(y_min, y_max)
    ax_a.set_title("Cumulative Mean N:P Synergy Ratio Convergence", fontsize=12, fontweight="bold")
    ax_a.set_xlabel("Sample Index")
    ax_a.set_ylabel("Cumulative Mean N:P")
    ax_a.grid(True, linestyle="--", alpha=0.2)
    ax_a.legend(frameon=True, facecolor=bg_color, edgecolor="#334155")
    fig_a.tight_layout()

    def update(frame: int):
        idx = np.arange(1, frame + 2)
        line_r.set_data(idx, rice_cum.iloc[: frame + 1].values)
        line_m.set_data(idx, maize_cum.iloc[: frame + 1].values)
        return line_r, line_m

    anim = FuncAnimation(fig_a, update, frames=n_frames - 1, interval=120, blit=True)
    gif_path = ANIM_OUT / "np_synergy_convergence.gif"
    anim.save(str(gif_path), writer=PillowWriter(fps=10))
    plt.close(fig_a)

    return {
        "static_charts": [ratio_bar_path.name, nk_scatter_path.name],
        "interactive_chart": plotly_path.name,
        "animation": gif_path.name,
    }


if __name__ == "__main__":
    result = generate_visuals()
    print("Visuals generated:", result)

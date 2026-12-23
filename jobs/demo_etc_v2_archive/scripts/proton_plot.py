"""Render a clean transparent proton-pumping stoichiometry chart via matplotlib."""

import os
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#334155"
plt.rcParams["axes.linewidth"] = 1.1

stages = ["Complex I", "Complex III", "Complex IV", "ATP\nSynthase"]
h_translocated = [4, 4, 2, -3]  # Representative H+ stoichiometry per 2e- / per ATP
colors = ["#0F4C81", "#6D597A", "#2A9D8F", "#E76F51"]

fig, ax = plt.subplots(figsize=(4.4, 4.2))
fig.patch.set_alpha(0.0)
ax.set_facecolor("none")

x = np.arange(len(stages))
bars = ax.bar(x, h_translocated, width=0.58, color=colors, edgecolor="#1F2937", linewidth=1.1, zorder=3)
ax.axhline(0, color="#1F2937", linewidth=1.2, zorder=4)
ax.grid(axis="y", linestyle="--", linewidth=0.7, color="#CBD5E1", alpha=0.8, zorder=0)

for bar, val in zip(bars, h_translocated):
    y_pos = val + (0.22 if val > 0 else -0.22)
    va = "bottom" if val > 0 else "top"
    label = f"+{val} H+" if val > 0 else f"{val} H+"
    ax.text(
        bar.get_x() + bar.get_width() / 2.0,
        y_pos,
        label,
        ha="center",
        va=va,
        fontsize=9.5,
        fontweight="bold",
        color="#1F2937",
    )

ax.set_xticks(x)
ax.set_xticklabels(stages, fontsize=8.8, fontweight="bold", color="#1F2937")
ax.set_ylabel("Net H+ Translocated", fontsize=9.8, fontweight="bold", color="#1F2937")
ax.set_title("H+ Flux per Step", fontsize=11.5, fontweight="bold", color="#0F4C81", pad=12)
ax.set_ylim(-4.6, 5.4)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

fig.tight_layout()
fig.savefig(os.environ["SCILAYER_OUT_PNG"], transparent=True, dpi=int(os.environ.get("SCILAYER_DPI", 300)))
if os.environ.get("SCILAYER_OUT_SVG"):
    fig.savefig(os.environ["SCILAYER_OUT_SVG"], transparent=True)
plt.close(fig)

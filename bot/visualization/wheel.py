import io
import math
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np

from bot.config import DEFAULT_SPHERES, SPHERE_COLORS, CUSTOM_COLORS, SPHERE_KEYS
from bot.utils.helpers import format_date_ru


def generate_wheel(entry: dict, custom_entries: list[dict],
                   entry_date: date, streak: int) -> bytes:
    """Generate a balance wheel PNG image. Called in executor."""

    # Collect data
    labels = []
    values = []
    colors = []

    for sphere in DEFAULT_SPHERES:
        val = entry.get(sphere.key)
        labels.append(f"{sphere.emoji} {sphere.name}")
        values.append(val if val is not None else 0)
        colors.append(SPHERE_COLORS[sphere.key])

    for i, ce in enumerate(custom_entries):
        labels.append(f"{ce['emoji']} {ce['name']}")
        values.append(ce["value"] if ce["value"] is not None else 0)
        colors.append(CUSTOM_COLORS[i % len(CUSTOM_COLORS)])

    n = len(labels)
    if n == 0:
        return _empty_image()

    # Calculate average (excluding zeros/skipped)
    non_zero = [v for v in values if v > 0]
    avg = sum(non_zero) / len(non_zero) if non_zero else 0

    # Create polar chart
    fig = plt.figure(figsize=(10, 10), facecolor="#1a1a2e")
    ax = fig.add_axes([0.1, 0.12, 0.8, 0.75], polar=True, facecolor="#1a1a2e")

    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    # Close the polygon
    values_closed = values + [values[0]]
    angles_closed = angles + [angles[0]]

    # Width of each sector
    width = 2 * np.pi / n

    # Draw filled sectors
    for i in range(n):
        theta = angles[i]
        val = values[i]
        color = colors[i]
        ax.bar(
            theta, val, width=width * 0.92, bottom=0,
            color=color, alpha=0.7, edgecolor=color, linewidth=1.5,
            zorder=2,
        )
        # Value label on sector
        if val > 0:
            label_r = val + 0.4
            ax.text(
                theta, label_r, str(val),
                ha="center", va="center",
                fontsize=14, fontweight="bold", color="white",
                zorder=5,
            )

    # Radar line overlay
    ax.plot(angles_closed, values_closed, "o-", color="white",
            linewidth=2, markersize=5, alpha=0.9, zorder=4)

    # Grid
    ax.set_ylim(0, 11)
    ax.set_yticks(range(1, 11))
    ax.set_yticklabels([str(i) for i in range(1, 11)],
                       fontsize=7, color="#555577")
    ax.set_xticks(angles)
    ax.set_xticklabels(labels, fontsize=10, color="white", fontweight="bold")

    # Grid styling
    ax.spines["polar"].set_color("#333355")
    ax.grid(color="#333355", linewidth=0.5, alpha=0.6)
    ax.tick_params(axis="x", pad=15)

    # Title
    date_str = format_date_ru(entry_date)
    fig.text(
        0.5, 0.95, f"🎯 Колесо баланса — {date_str}",
        ha="center", va="center",
        fontsize=16, fontweight="bold", color="white",
    )

    # Average score
    fig.text(
        0.5, 0.06, f"Средний балл: {avg:.1f}/10",
        ha="center", va="center",
        fontsize=14, color="#FFD93D", fontweight="bold",
    )

    # Streak
    if streak > 0:
        fig.text(
            0.5, 0.02, f"🔥 Серия: {streak} {'день' if streak == 1 else 'дней'} подряд",
            ha="center", va="center",
            fontsize=12, color="#FF6B6B",
        )

    # Save to bytes
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight",
                facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def _empty_image() -> bytes:
    fig = plt.figure(figsize=(6, 4), facecolor="#1a1a2e")
    fig.text(0.5, 0.5, "Нет данных", ha="center", va="center",
             fontsize=20, color="white")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.read()

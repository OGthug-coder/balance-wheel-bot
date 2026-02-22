import io
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bot.config import DEFAULT_SPHERES, SPHERE_COLORS, SPHERE_KEYS


BG_COLOR = "#1a1a2e"
GRID_COLOR = "#333355"


def generate_line_chart(entries: list[dict], sphere_key: str, days: int) -> bytes:
    """Line chart for a single sphere over time."""
    dates = []
    values = []

    for e in entries:
        val = e.get(sphere_key)
        if val is not None:
            dates.append(e["date"])
            values.append(val)

    if not dates:
        return _empty_chart("Нет данных для этой сферы")

    # Find sphere info
    sphere_name = sphere_key
    color = "#74B9FF"
    for s in DEFAULT_SPHERES:
        if s.key == sphere_key:
            sphere_name = f"{s.emoji} {s.name}"
            color = SPHERE_COLORS[s.key]
            break

    fig, ax = plt.subplots(figsize=(10, 5), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    x = range(len(dates))
    ax.plot(x, values, "o-", color=color, linewidth=2.5, markersize=8, zorder=3)
    ax.fill_between(x, values, alpha=0.15, color=color, zorder=2)

    # Labels
    ax.set_xticks(list(x))
    date_labels = [d if isinstance(d, str) else d for d in dates]
    # Show only some labels to avoid overlap
    step = max(1, len(date_labels) // 10)
    display_labels = [d if i % step == 0 else "" for i, d in enumerate(date_labels)]
    ax.set_xticklabels(display_labels, rotation=45, fontsize=8, color="#aaaacc")

    ax.set_ylim(0, 11)
    ax.set_yticks(range(1, 11))
    ax.set_yticklabels(range(1, 11), fontsize=9, color="#aaaacc")

    ax.grid(color=GRID_COLOR, linewidth=0.5, alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)

    ax.set_title(f"{sphere_name} — {days} дней", fontsize=14,
                 color="white", fontweight="bold", pad=15)

    # Average line
    avg = sum(values) / len(values)
    ax.axhline(y=avg, color=color, linestyle="--", alpha=0.5, linewidth=1)
    ax.text(len(dates) - 1, avg + 0.3, f"avg: {avg:.1f}",
            color=color, fontsize=10, alpha=0.8)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def generate_multi_chart(entries: list[dict], days: int) -> bytes:
    """Multi-line chart for all spheres."""
    if not entries:
        return _empty_chart("Нет данных")

    dates = [e["date"] for e in entries]
    fig, ax = plt.subplots(figsize=(12, 6), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    for sphere in DEFAULT_SPHERES:
        values = []
        valid_dates = []
        for e in entries:
            val = e.get(sphere.key)
            if val is not None:
                values.append(val)
                valid_dates.append(e["date"])
        if values:
            x = [dates.index(d) for d in valid_dates]
            ax.plot(x, values, "o-", color=SPHERE_COLORS[sphere.key],
                    linewidth=2, markersize=4, label=f"{sphere.emoji} {sphere.name}",
                    alpha=0.85)

    ax.set_ylim(0, 11)
    ax.set_yticks(range(1, 11))
    ax.set_yticklabels(range(1, 11), fontsize=9, color="#aaaacc")

    x_ticks = range(len(dates))
    ax.set_xticks(list(x_ticks))
    step = max(1, len(dates) // 10)
    display_labels = [d if i % step == 0 else "" for i, d in enumerate(dates)]
    ax.set_xticklabels(display_labels, rotation=45, fontsize=8, color="#aaaacc")

    ax.grid(color=GRID_COLOR, linewidth=0.5, alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)

    ax.legend(loc="upper left", fontsize=8, facecolor="#16213e",
              edgecolor=GRID_COLOR, labelcolor="white")

    ax.set_title(f"Все сферы — {days} дней", fontsize=14,
                 color="white", fontweight="bold", pad=15)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def generate_week_comparison(current: list[dict], previous: list[dict]) -> bytes:
    """Bar chart comparing current week vs previous week averages."""
    fig, ax = plt.subplots(figsize=(12, 6), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    labels = []
    curr_avgs = []
    prev_avgs = []

    for sphere in DEFAULT_SPHERES:
        labels.append(f"{sphere.emoji}\n{sphere.name}")

        curr_vals = [e[sphere.key] for e in current if e.get(sphere.key) is not None]
        prev_vals = [e[sphere.key] for e in previous if e.get(sphere.key) is not None]

        curr_avgs.append(sum(curr_vals) / len(curr_vals) if curr_vals else 0)
        prev_avgs.append(sum(prev_vals) / len(prev_vals) if prev_vals else 0)

    x = np.arange(len(labels))
    width = 0.35

    bars1 = ax.bar(x - width / 2, curr_avgs, width, label="Эта неделя",
                   color="#6C5CE7", alpha=0.85, zorder=3)
    bars2 = ax.bar(x + width / 2, prev_avgs, width, label="Прошлая неделя",
                   color="#636e72", alpha=0.6, zorder=3)

    # Value labels on bars
    for bar in bars1:
        h = bar.get_height()
        if h > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.15,
                    f"{h:.1f}", ha="center", va="bottom",
                    fontsize=9, color="white", fontweight="bold")
    for bar in bars2:
        h = bar.get_height()
        if h > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.15,
                    f"{h:.1f}", ha="center", va="bottom",
                    fontsize=8, color="#aaaacc")

    ax.set_ylim(0, 11)
    ax.set_yticks(range(0, 11))
    ax.set_yticklabels(range(0, 11), fontsize=9, color="#aaaacc")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8, color="white")

    ax.grid(axis="y", color=GRID_COLOR, linewidth=0.5, alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)

    ax.legend(fontsize=10, facecolor="#16213e", edgecolor=GRID_COLOR, labelcolor="white")
    ax.set_title("Эта неделя vs Прошлая", fontsize=14,
                 color="white", fontweight="bold", pad=15)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def _empty_chart(text: str) -> bytes:
    fig = plt.figure(figsize=(6, 4), facecolor=BG_COLOR)
    fig.text(0.5, 0.5, text, ha="center", va="center",
             fontsize=18, color="white")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.read()

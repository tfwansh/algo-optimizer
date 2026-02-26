"""
plotter.py — Publication-quality complexity visualization.

Generates matplotlib charts showing:
  - Empirical data points (scatter)
  - Fitted complexity curve (solid line)
  - Theoretical reference curves (dashed lines)
  - Before/after comparison when optimization is applied
"""

import os
from typing import Optional

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for file output
import matplotlib.pyplot as plt
import numpy as np

# Use a clean style
plt.style.use("seaborn-v0_8-whitegrid")


# --- Theoretical curve generators ---

def _theory_curves(n: np.ndarray) -> dict[str, np.ndarray]:
    """Generate normalized theoretical complexity curves for reference."""
    nf = n.astype(float)
    return {
        "O(n)":       nf / nf.max(),
        "O(n log n)": (nf * np.log2(nf + 1)) / (nf.max() * np.log2(nf.max() + 1)),
        "O(n²)":      (nf ** 2) / (nf.max() ** 2),
    }


def _normalize(data: np.ndarray) -> np.ndarray:
    """Normalize data to [0, 1] range."""
    d_min, d_max = data.min(), data.max()
    if d_max - d_min == 0:
        return np.zeros_like(data)
    return (data - d_min) / (d_max - d_min)


def plot_complexity(
    input_sizes: list[int],
    time_data: list[float],
    space_data: list[float],
    time_class: str,
    space_class: str,
    title: str = "Algorithm Complexity Analysis",
    output_path: str = "complexity_analysis.png",
    show: bool = False,
) -> str:
    """
    Generate a side-by-side complexity chart (Time + Space).

    Returns the path to the saved PNG file.
    """
    fig, (ax_time, ax_space) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(title, fontsize=16, fontweight="bold", y=1.02)

    sizes = np.array(input_sizes)
    times = np.array(time_data)
    spaces = np.array(space_data)

    # --- Time complexity subplot ---
    ax_time.scatter(sizes, times, color="#e74c3c", s=60, zorder=5, label="Measured", edgecolors="white", linewidth=0.5)
    ax_time.plot(sizes, times, color="#e74c3c", linewidth=2, alpha=0.7)

    # Add theoretical reference curves (normalized to same scale)
    theories = _theory_curves(sizes)
    colors = {"O(n)": "#3498db", "O(n log n)": "#2ecc71", "O(n²)": "#f39c12"}
    for label, curve in theories.items():
        scaled = curve * times.max()
        ax_time.plot(sizes, scaled, "--", color=colors[label], alpha=0.5, linewidth=1.5, label=f"{label} (ref)")

    ax_time.set_xlabel("Input Size (n)", fontsize=12)
    ax_time.set_ylabel("Time (seconds)", fontsize=12)
    ax_time.set_title(f"Time Complexity: {time_class}", fontsize=13, fontweight="bold", color="#e74c3c")
    ax_time.legend(fontsize=9, loc="upper left")
    ax_time.grid(True, alpha=0.3)

    # --- Space complexity subplot ---
    space_kb = spaces / 1024  # Convert to KB
    ax_space.scatter(sizes, space_kb, color="#9b59b6", s=60, zorder=5, label="Measured", edgecolors="white", linewidth=0.5)
    ax_space.plot(sizes, space_kb, color="#9b59b6", linewidth=2, alpha=0.7)

    for label, curve in theories.items():
        scaled = curve * space_kb.max()
        ax_space.plot(sizes, scaled, "--", color=colors[label], alpha=0.5, linewidth=1.5, label=f"{label} (ref)")

    ax_space.set_xlabel("Input Size (n)", fontsize=12)
    ax_space.set_ylabel("Memory (KB)", fontsize=12)
    ax_space.set_title(f"Space Complexity: {space_class}", fontsize=13, fontweight="bold", color="#9b59b6")
    ax_space.legend(fontsize=9, loc="upper left")
    ax_space.grid(True, alpha=0.3)

    plt.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return output_path


def plot_comparison(
    input_sizes: list[int],
    before_time: list[float],
    after_time: list[float],
    before_space: list[float],
    after_space: list[float],
    before_time_class: str,
    after_time_class: str,
    before_space_class: str,
    after_space_class: str,
    title: str = "Before vs After Optimization",
    output_path: str = "complexity_comparison.png",
    show: bool = False,
) -> str:
    """
    Generate a 2x2 comparison chart: before/after for both time and space.

    Returns the path to the saved PNG file.
    """
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle(title, fontsize=18, fontweight="bold", y=1.02)

    sizes = np.array(input_sizes)
    bt = np.array(before_time)
    at = np.array(after_time)
    bs = np.array(before_space) / 1024  # KB
    as_ = np.array(after_space) / 1024

    # --- Row 1: Time ---
    # Before
    axes[0, 0].scatter(sizes, bt, color="#e74c3c", s=60, zorder=5, edgecolors="white", linewidth=0.5)
    axes[0, 0].plot(sizes, bt, color="#e74c3c", linewidth=2, alpha=0.7)
    axes[0, 0].set_title(f"BEFORE — Time: {before_time_class}", fontsize=12, fontweight="bold", color="#e74c3c")
    axes[0, 0].set_ylabel("Time (seconds)", fontsize=11)
    axes[0, 0].grid(True, alpha=0.3)

    # After
    axes[0, 1].scatter(sizes, at, color="#2ecc71", s=60, zorder=5, edgecolors="white", linewidth=0.5)
    axes[0, 1].plot(sizes, at, color="#2ecc71", linewidth=2, alpha=0.7)
    axes[0, 1].set_title(f"AFTER — Time: {after_time_class}", fontsize=12, fontweight="bold", color="#2ecc71")
    axes[0, 1].grid(True, alpha=0.3)

    # --- Row 2: Space ---
    # Before
    axes[1, 0].scatter(sizes, bs, color="#e67e22", s=60, zorder=5, edgecolors="white", linewidth=0.5)
    axes[1, 0].plot(sizes, bs, color="#e67e22", linewidth=2, alpha=0.7)
    axes[1, 0].set_title(f"BEFORE — Space: {before_space_class}", fontsize=12, fontweight="bold", color="#e67e22")
    axes[1, 0].set_xlabel("Input Size (n)", fontsize=11)
    axes[1, 0].set_ylabel("Memory (KB)", fontsize=11)
    axes[1, 0].grid(True, alpha=0.3)

    # After
    axes[1, 1].scatter(sizes, as_, color="#3498db", s=60, zorder=5, edgecolors="white", linewidth=0.5)
    axes[1, 1].plot(sizes, as_, color="#3498db", linewidth=2, alpha=0.7)
    axes[1, 1].set_title(f"AFTER — Space: {after_space_class}", fontsize=12, fontweight="bold", color="#3498db")
    axes[1, 1].set_xlabel("Input Size (n)", fontsize=11)
    axes[1, 1].grid(True, alpha=0.3)

    # Add speedup annotation
    if bt[-1] > 0 and at[-1] > 0:
        speedup = bt[-1] / at[-1]
        fig.text(
            0.5, -0.02,
            f"⚡ Speedup at n={input_sizes[-1]}: {speedup:.1f}x faster",
            ha="center", fontsize=14, fontweight="bold",
            color="#2ecc71" if speedup > 1 else "#e74c3c",
        )

    plt.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return output_path

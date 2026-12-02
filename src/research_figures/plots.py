"""Data-honest publication plot helpers, statistical brackets, and Kaplan-Meier estimation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .policy import RfigError
from .style import LINESTYLES, MARKERS, get_palette


def format_p_value(p_value: float) -> str:
    """Format an exact p-value for publication axes and captions."""
    if not np.isfinite(p_value) or p_value < 0.0 or p_value > 1.0:
        raise RfigError(f"p_value must be within [0, 1], got {p_value}")
    if p_value < 1e-4:
        return "p < 1e-4"
    if p_value < 0.01:
        return f"p = {p_value:.4f}"
    return f"p = {p_value:.2g}"


def annotate_significance(
    ax: plt.Axes,
    x1: float,
    x2: float,
    y: float,
    *,
    p_value: float,
    test: str,
    height: float | None = None,
    show_test: bool = False,
    fontsize: float = 6.2,
    color: str = "#222222",
) -> None:
    """Draw a significance bracket backed by an explicit statistical test and exact p-value."""
    if not test or not test.strip():
        raise RfigError("annotate_significance requires an explicit statistical test name")
    label = format_p_value(float(p_value))
    if show_test:
        label = f"{label} ({test.strip()})"

    y_min, y_max = ax.get_ylim()
    span = max(1e-6, y_max - y_min)
    tip = height if height is not None else span * 0.035
    top = y + tip
    ax.plot([x1, x1, x2, x2], [y, top, top, y], color=color, linewidth=0.75, clip_on=False)
    ax.text(
        (x1 + x2) / 2.0,
        top + span * 0.015,
        label,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color=color,
    )
    needed_top = top + span * 0.14
    if needed_top > y_max:
        ax.set_ylim(y_min, needed_top)


def kaplan_meier(
    time: np.ndarray, event: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Pure-NumPy Kaplan-Meier survival estimator with Greenwood 95% CI."""
    t = np.asarray(time, dtype=float)
    e = np.asarray(event, dtype=int)
    if len(t) == 0 or len(t) != len(e):
        raise RfigError("kaplan_meier requires non-empty equal-length time and event arrays")
    if np.any(t < 0) or not np.all(np.isin(e, [0, 1])):
        raise RfigError("kaplan_meier requires non-negative time and binary event (0/1)")

    order = np.argsort(t, kind="mergesort")
    t, e = t[order], e[order]

    t_grid, surv, ci_low, ci_high = [0.0], [1.0], [1.0], [1.0]
    censor_t: list[float] = []
    censor_s: list[float] = []
    s_cur = 1.0
    greenwood_sum = 0.0

    for ut in np.unique(t):
        at_risk = int(np.sum(t >= ut))
        mask = t == ut
        events = int(np.sum(e[mask] == 1))
        censored = int(np.sum(e[mask] == 0))
        if events > 0 and at_risk > 0:
            s_cur *= 1.0 - events / at_risk
            if at_risk > events:
                greenwood_sum += events / (at_risk * (at_risk - events))
            se = s_cur * np.sqrt(greenwood_sum)
            t_grid.append(float(ut))
            surv.append(s_cur)
            ci_low.append(float(np.clip(s_cur - 1.96 * se, 0.0, 1.0)))
            ci_high.append(float(np.clip(s_cur + 1.96 * se, 0.0, 1.0)))
        if censored > 0:
            censor_t.append(float(ut))
            censor_s.append(s_cur)

    if t_grid[-1] < float(t[-1]):
        t_grid.append(float(t[-1]))
        surv.append(surv[-1])
        ci_low.append(ci_low[-1])
        ci_high.append(ci_high[-1])

    return (
        np.asarray(t_grid),
        np.asarray(surv),
        np.asarray(ci_low),
        np.asarray(ci_high),
        np.asarray(censor_t),
        np.asarray(censor_s),
    )


def _jitter(n: int, spread: float = 0.12, seed: int = 0) -> np.ndarray:
    return np.random.default_rng(seed).uniform(-spread, spread, size=n)


def _group_error(vals: np.ndarray, mode: str | None) -> float | None:
    if len(vals) <= 1 or not mode:
        return None
    sd = float(np.std(vals, ddof=1))
    key = mode.lower()
    if key == "sd":
        return sd
    if key in {"se", "sem"}:
        return sd / np.sqrt(len(vals))
    if key in {"ci", "ci95", "95% ci"}:
        return 1.96 * sd / np.sqrt(len(vals))
    return None


def plot_strip_bar(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    error: str | None = "sd",
    show_points: bool = True,
    show_n: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Bar summary with overlaid individual data points and explicit error bars."""
    colors = get_palette(palette)
    groups = list(df.groupby(x, sort=False))
    labels: list[str] = []

    for idx, (name, frame) in enumerate(groups):
        vals = frame[y].to_numpy(dtype=float)
        color = colors[idx % len(colors)]
        mean = float(np.mean(vals))
        n = len(vals)
        err = _group_error(vals, error)
        ax.bar(idx, mean, width=0.58, color=color, alpha=0.35, edgecolor=color, linewidth=0.9, zorder=2)
        if err is not None:
            ax.errorbar(idx, mean, yerr=err, fmt="none", ecolor="#222222", elinewidth=0.9, capsize=2.5, zorder=4)
        if show_points:
            ax.scatter(
                np.full(n, idx, dtype=float) + _jitter(n, 0.14, idx + 17),
                vals,
                s=14,
                color=color,
                edgecolors="white",
                linewidths=0.4,
                zorder=3,
            )
        labels.append(f"{name}\n(n={n})" if show_n and n > 1 else str(name))

    ax.set_xticks(np.arange(len(groups)))
    ax.set_xticklabels(labels)


def plot_raincloud_box(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    violin: bool = False,
    show_points: bool = True,
    show_n: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Box or violin distribution plot with overlaid individual observations."""
    colors = get_palette(palette)
    groups = list(df.groupby(x, sort=False))
    positions = np.arange(1, len(groups) + 1)
    arrays = [frame[y].to_numpy(dtype=float) for _, frame in groups]

    if violin:
        parts = ax.violinplot(arrays, positions=positions, showmedians=True, showextrema=False)
        for idx, body in enumerate(parts["bodies"]):
            color = colors[idx % len(colors)]
            body.set_facecolor(color)
            body.set_edgecolor(color)
            body.set_alpha(0.32)
        if "cmedians" in parts:
            parts["cmedians"].set_color("#111111")
            parts["cmedians"].set_linewidth(1.1)
    else:
        bp = ax.boxplot(
            arrays,
            positions=positions,
            widths=0.45,
            patch_artist=True,
            showfliers=not show_points,
            medianprops={"color": "#111111", "linewidth": 1.1},
            whiskerprops={"color": "#444444", "linewidth": 0.8},
            capprops={"color": "#444444", "linewidth": 0.8},
        )
        for idx, patch in enumerate(bp["boxes"]):
            color = colors[idx % len(colors)]
            patch.set_facecolor(color)
            patch.set_alpha(0.32)
            patch.set_edgecolor(color)
            patch.set_linewidth(0.9)

    labels: list[str] = []
    for idx, (name, frame) in enumerate(groups):
        vals = frame[y].to_numpy(dtype=float)
        n = len(vals)
        if show_points:
            ax.scatter(
                np.full(n, idx + 1, dtype=float) + _jitter(n, 0.12, idx + 31),
                vals,
                s=12,
                color=colors[idx % len(colors)],
                edgecolors="white",
                linewidths=0.35,
                alpha=0.9,
                zorder=3,
            )
        labels.append(f"{name}\n(n={n})" if show_n and n > 1 else str(name))

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)


def plot_line_ci(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    group: str | None = None,
    error: str | None = None,
    palette: str = "okabe_ito",
) -> None:
    """Line plot with redundant color + marker + linestyle encoding and optional error band."""
    colors = get_palette(palette)
    groups = [(None, df)] if not group else list(df.groupby(group, sort=False))
    for idx, (name, frame) in enumerate(groups):
        color = colors[idx % len(colors)]
        marker = MARKERS[idx % len(MARKERS)]
        linestyle = LINESTYLES[idx % len(LINESTYLES)]
        label = str(name) if name is not None else None

        grouped_x = list(frame.groupby(x, sort=False))
        if error and any(len(f) > 1 for _, f in grouped_x):
            xs = [k for k, _ in grouped_x]
            means = np.array([f[y].mean() for _, f in grouped_x], dtype=float)
            errs = np.array(
                [_group_error(f[y].to_numpy(dtype=float), error) or 0.0 for _, f in grouped_x],
                dtype=float,
            )
            ax.plot(xs, means, color=color, marker=marker, linestyle=linestyle, label=label, zorder=3)
            ax.fill_between(xs, means - errs, means + errs, color=color, alpha=0.18, zorder=2)
        else:
            ax.plot(
                frame[x], frame[y], color=color, marker=marker, linestyle=linestyle, label=label, zorder=3
            )
    if len(groups) > 1:
        ax.legend(frameon=False)


def plot_volcano(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    label_col: str | None = None,
    fc_thresh: float = 1.0,
    y_thresh: float = 1.301,
    top_n: int = 8,
) -> None:
    """Colorblind-safe volcano plot (blue down / vermilion up / grey NS) with staggered labels."""
    xv = df[x].to_numpy(dtype=float)
    yv = df[y].to_numpy(dtype=float)
    up = (xv >= fc_thresh) & (yv >= y_thresh)
    down = (xv <= -fc_thresh) & (yv >= y_thresh)
    ns = ~(up | down)

    ax.scatter(xv[ns], yv[ns], s=10, color="#999999", alpha=0.55, label="NS", linewidths=0)
    ax.scatter(xv[down], yv[down], s=14, color="#0072B2", alpha=0.85, label="Down", linewidths=0)
    ax.scatter(xv[up], yv[up], s=14, color="#D55E00", alpha=0.85, label="Up", linewidths=0)
    ax.axvline(-fc_thresh, color="#555555", linestyle="--", linewidth=0.6)
    ax.axvline(fc_thresh, color="#555555", linestyle="--", linewidth=0.6)
    ax.axhline(y_thresh, color="#555555", linestyle="--", linewidth=0.6)

    if label_col and label_col in df.columns:
        sig = df[up | down].copy()
        if not sig.empty:
            sig["_score"] = sig[y].abs() * sig[x].abs()
            x_span = max(1e-6, float(np.ptp(xv)))
            y_span = max(1e-6, float(np.ptp(yv)))
            placed: list[tuple[float, float]] = []
            offsets = [(4, 3), (-4, 3), (4, -8), (-4, -8), (6, 8), (-6, 8)]
            for _, row in sig.nlargest(top_n, "_score").iterrows():
                px, py = float(row[x]), float(row[y])
                close_count = sum(
                    abs(px - ox) / x_span < 0.14 and abs(py - oy) / y_span < 0.12
                    for ox, oy in placed
                )
                if close_count >= len(offsets):
                    continue
                dx, dy = offsets[close_count]
                ax.annotate(
                    str(row[label_col]),
                    (px, py),
                    xytext=(dx, dy),
                    textcoords="offset points",
                    ha="left" if dx >= 0 else "right",
                    fontsize=6.0,
                )
                placed.append((px, py))

    y_min, y_max = ax.get_ylim()
    ax.set_ylim(y_min, y_max + max(0.5, (y_max - y_min) * 0.16))
    ax.legend(
        frameon=False,
        loc="upper center",
        ncol=3,
        columnspacing=0.8,
        handletextpad=0.2,
        markerscale=0.9,
    )


def plot_heatmap_annotated(
    ax: plt.Axes,
    matrix: pd.DataFrame,
    *,
    cmap: str = "viridis",
    annotate: bool = True,
    fmt: str = ".2g",
    cbar_label: str | None = None,
) -> None:
    """Perceptually uniform heatmap with crisp tick labels and contrast-aware cell text."""
    arr = matrix.to_numpy(dtype=float)
    im = ax.imshow(arr, aspect="auto", cmap=cmap)
    ax.set_xticks(np.arange(matrix.shape[1]))
    ax.set_yticks(np.arange(matrix.shape[0]))
    ax.set_xticklabels([str(c) for c in matrix.columns], rotation=35, ha="right")
    ax.set_yticklabels([str(r) for r in matrix.index])
    for spine in ax.spines.values():
        spine.set_visible(False)

    if annotate and arr.size <= 100:
        vmin, vmax = float(np.nanmin(arr)), float(np.nanmax(arr))
        mid = (vmin + vmax) / 2.0 if vmax > vmin else vmin
        for i in range(arr.shape[0]):
            for j in range(arr.shape[1]):
                val = arr[i, j]
                ax.text(
                    j, i, format(val, fmt), ha="center", va="center", color="white" if val < mid else "#111111", fontsize=6
                )

    cbar = ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    if cbar_label:
        cbar.set_label(cbar_label)


def plot_paired_slope(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    subject: str,
    error: str | None = "sd",
    show_n: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Paired before/after trajectory plot showing individual subjects plus group mean ± error."""
    colors = get_palette(palette)
    conditions = list(dict.fromkeys(df[x].tolist()))
    pos_map = {c: idx for idx, c in enumerate(conditions)}

    for _, subj_df in df.groupby(subject, sort=False):
        ordered = subj_df.sort_values(x, key=lambda s: s.map(pos_map))
        ax.plot(
            [pos_map[v] for v in ordered[x]],
            ordered[y].to_numpy(dtype=float),
            color="#888888",
            linewidth=0.65,
            alpha=0.55,
            zorder=2,
        )

    labels: list[str] = []
    for idx, cond in enumerate(conditions):
        vals = df[df[x] == cond][y].to_numpy(dtype=float)
        color = colors[idx % len(colors)]
        n = len(vals)
        ax.scatter(
            np.full(n, idx, dtype=float),
            vals,
            s=14,
            color=color,
            edgecolors="white",
            linewidths=0.4,
            zorder=3,
        )
        offset = -0.14 if idx == 0 else 0.14
        ax.errorbar(
            idx + offset,
            float(np.mean(vals)),
            yerr=_group_error(vals, error),
            fmt="D",
            color=color,
            ecolor="#111111",
            elinewidth=1.0,
            capsize=2.5,
            markersize=4.2,
            zorder=4,
        )
        labels.append(f"{cond}\n(n={n})" if show_n and n > 1 else str(cond))

    ax.set_xticks(np.arange(len(conditions)))
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.35, len(conditions) - 0.65)


def plot_dotplot(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    x: str,
    y: str,
    size: str,
    color: str,
    cmap: str = "viridis",
    color_label: str | None = None,
    size_scale: float = 95.0,
) -> None:
    """Bubble dot plot (scRNA-seq / pathway enrichment) with perceptually uniform colormap."""
    x_cats = list(dict.fromkeys(df[x].tolist()))
    y_cats = list(dict.fromkeys(df[y].tolist()))
    x_idx = df[x].map({v: i for i, v in enumerate(x_cats)}).to_numpy(dtype=float)
    y_idx = df[y].map({v: i for i, v in enumerate(y_cats)}).to_numpy(dtype=float)
    s_raw = df[size].to_numpy(dtype=float)
    sizes = np.clip(s_raw / max(1e-6, float(np.nanmax(s_raw))), 0.08, 1.0) * size_scale

    sc = ax.scatter(
        x_idx,
        y_idx,
        s=sizes,
        c=df[color].to_numpy(dtype=float),
        cmap=cmap,
        edgecolors="#222222",
        linewidths=0.45,
        zorder=3,
    )
    ax.set_xticks(np.arange(len(x_cats)))
    ax.set_xticklabels([str(v) for v in x_cats], rotation=30, ha="right")
    ax.set_yticks(np.arange(len(y_cats)))
    ax.set_yticklabels([str(v) for v in y_cats])
    ax.set_xlim(-0.5, len(x_cats) - 0.5)
    ax.set_ylim(-0.5, len(y_cats) - 0.5)
    ax.grid(True, linestyle=":", linewidth=0.4, color="#DDDDDD", zorder=1)
    cbar = ax.figure.colorbar(sc, ax=ax, fraction=0.05, pad=0.04)
    if color_label:
        cbar.set_label(color_label)


def plot_kaplan_meier(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    time: str,
    event: str,
    group: str | None = None,
    show_ci: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Kaplan-Meier survival plot with Greenwood 95% CI bands and censor ticks."""
    colors = get_palette(palette)
    groups = [(None, df)] if not group else list(df.groupby(group, sort=False))
    for idx, (name, frame) in enumerate(groups):
        color = colors[idx % len(colors)]
        linestyle = LINESTYLES[idx % len(LINESTYLES)]
        t_grid, surv, ci_low, ci_high, c_t, c_s = kaplan_meier(
            frame[time].to_numpy(dtype=float), frame[event].to_numpy(dtype=int)
        )
        label = f"{name} (n={len(frame)})" if name is not None else f"n={len(frame)}"
        ax.step(t_grid, surv, where="post", color=color, linestyle=linestyle, label=label, zorder=3)
        if show_ci:
            ax.fill_between(t_grid, ci_low, ci_high, step="post", color=color, alpha=0.16, zorder=2)
        if len(c_t) > 0:
            ax.scatter(c_t, c_s, marker="|", s=24, color=color, linewidths=0.9, zorder=4)
    ax.set_ylim(-0.03, 1.05)
    ax.legend(frameon=False, loc="lower left")


def plot_ecdf_compare(
    ax: plt.Axes,
    df: pd.DataFrame,
    *,
    value: str,
    group: str | None = None,
    show_median: bool = True,
    palette: str = "okabe_ito",
) -> None:
    """Empirical cumulative distribution plot with redundant linestyles and median guides."""
    colors = get_palette(palette)
    groups = [(None, df)] if not group else list(df.groupby(group, sort=False))
    for idx, (name, frame) in enumerate(groups):
        vals = np.sort(frame[value].dropna().to_numpy(dtype=float))
        if len(vals) == 0:
            continue
        color = colors[idx % len(colors)]
        linestyle = LINESTYLES[idx % len(LINESTYLES)]
        label = f"{name} (n={len(vals)})" if name is not None else f"n={len(vals)}"
        ax.step(
            vals, np.arange(1, len(vals) + 1) / len(vals), where="post", color=color, linestyle=linestyle, label=label, zorder=3
        )
        if show_median:
            ax.axvline(float(np.median(vals)), color=color, linestyle=":", linewidth=0.65, alpha=0.65, zorder=2)
    ax.set_ylim(-0.02, 1.04)
    ax.legend(frameon=False, loc="lower right")

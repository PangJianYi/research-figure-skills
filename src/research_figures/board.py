"""True-to-size multi-panel FigureBoard, lossless image panels, and factual caption drafting."""

from __future__ import annotations

import platform
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ._version import __version__
from .policy import BlockedError, FigureContract, RfigError, digest, dump_yaml
from .style import MEDIUM_SCALE, JournalPreset, get_palette, get_preset, publication_rc

FORBIDDEN_PRIMARY_OPS = {
    "healing",
    "clone",
    "content_aware",
    "object_removal",
    "generative_fill",
    "ai_denoising",
    "ai_super_resolution",
}


def primary_integrity(original: Path, operations: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate lossless operations on a primary research image and record original SHA-256."""
    if not original.is_file():
        raise RfigError("missing primary image")
    if any(op.get("op") in FORBIDDEN_PRIMARY_OPS for op in operations):
        raise BlockedError("protected primary image operation blocked")
    with Image.open(original) as im:
        size = [im.width, im.height]
    return {
        "original": {"path": str(original), "sha256": digest(original), "size_px": size},
        "operations": operations,
        "ai": {"used": False},
    }


def _check_channel_colors(channel_colors: list[str] | None) -> list[str]:
    if not channel_colors:
        return []
    lowered = {c.lower().strip() for c in channel_colors}
    red_like = {"red", "#ff0000", "#f00", "r"}
    green_like = {"green", "#00ff00", "#0f0", "g", "lime"}
    if (lowered & red_like) and (lowered & green_like):
        return [
            "Pure red/green fluorescence channels are not colorblind-safe; use magenta/green or cyan/yellow."
        ]
    return []


def draft_caption_from_contract(contract: FigureContract, base: Path) -> str:
    """Draft a factual caption skeleton from a FigureContract and its declared sources."""
    sources_map = {s.source_id: s for s in contract.sources}
    parts = [f"**{contract.figure_id}.** {contract.claim.statement}"]

    for panel in contract.panels:
        src = sources_map.get(panel.plot.source)
        n_note = ""
        if src is not None:
            path = base / src.path
            if path.is_file() and src.kind in {"csv", "tsv", "json"}:
                df = (
                    pd.read_json(path)
                    if src.kind == "json"
                    else pd.read_csv(path, sep="\t" if src.kind == "tsv" else ",")
                )
                grp = panel.plot.group or (
                    panel.plot.x
                    if panel.plot.type in {"bar", "box", "violin", "point_range", "paired_slope"}
                    else None
                )
                if grp and grp in df.columns:
                    counts = df.groupby(grp, sort=False).size().to_dict()
                    n_note = f" ({', '.join(f'{k}: n={v}' for k, v in counts.items())})."
                else:
                    n_note = f" (n={len(df)} observations)."
        unc_note = ""
        if panel.plot.uncertainty:
            spec = contract.statistics.get("uncertainty", {}).get(panel.plot.uncertainty)
            unc_note = f" Uncertainty: {spec or panel.plot.uncertainty}."
        x_lbl = panel.axes.get("x_label", panel.plot.x or "x")
        y_lbl = panel.axes.get("y_label", panel.plot.y or "y")
        parts.append(f"**{panel.id}**, {panel.purpose} ({y_lbl} vs. {x_lbl}){n_note}{unc_note}")

    if contract.transformations:
        t_names = ", ".join(
            str(t.get("kind") or t.get("name") or "transform") for t in contract.transformations
        )
        parts.append(f"Declared preprocessing: {t_names}.")
    parts.append(
        "[TODO: add experimental conditions, baseline controls, statistical test details, and exact n definitions.]"
    )
    return " ".join(parts)


@dataclass
class PanelRecord:
    panel_id: str
    kind: str
    title: str | None = None
    source: str | None = None
    source_sha256: str | None = None
    operations: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class FigureBoard:
    """True-to-size physical-mm multi-panel figure composer."""

    def __init__(
        self,
        *,
        width_mm: float,
        height_mm: float,
        journal: str = "nature",
        medium: str = "paper",
        palette: str = "okabe_ito",
        font_pt: float | None = None,
        panel_case: str | None = None,
        dpi: int | None = None,
    ) -> None:
        self.preset: JournalPreset = get_preset(journal)
        self.medium = medium
        self.scale = MEDIUM_SCALE[medium]
        self.width_mm = float(width_mm) * self.scale
        self.height_mm = float(height_mm) * self.scale
        self.palette_name = palette
        self.colors = get_palette(palette)
        self.font_pt = font_pt if font_pt is not None else self.preset.rec_font_pt
        self.panel_case = panel_case or self.preset.panel_case
        self.dpi = dpi or self.preset.dpi
        self.rc = publication_rc(font_pt=self.font_pt, medium=medium, palette=palette)
        self.panels: list[PanelRecord] = []
        self.axes_map: dict[str, plt.Axes] = {}
        self._grid: GridSpec | None = None
        self._uses_freeform = False

        with matplotlib.rc_context(self.rc):
            self.fig = plt.figure(
                figsize=(self.width_mm / 25.4, self.height_mm / 25.4),
                layout="constrained",
            )
        self.fig._rfig_rc = self.rc  # type: ignore[attr-defined]

    @classmethod
    def from_journal(
        cls,
        journal: str = "nature",
        *,
        width: str | float = "single",
        height_mm: float = 65.0,
        medium: str = "paper",
        palette: str = "okabe_ito",
        font_pt: float | None = None,
        panel_case: str | None = None,
        dpi: int | None = None,
    ) -> FigureBoard:
        preset = get_preset(journal)
        return cls(
            width_mm=preset.resolve_width_mm(width),
            height_mm=height_mm,
            journal=journal,
            medium=medium,
            palette=palette,
            font_pt=font_pt,
            panel_case=panel_case,
            dpi=dpi,
        )

    def add_grid(
        self,
        nrows: int,
        ncols: int,
        *,
        width_ratios: list[float] | None = None,
        height_ratios: list[float] | None = None,
        wspace: float | None = None,
        hspace: float | None = None,
    ) -> GridSpec:
        self._grid = self.fig.add_gridspec(
            nrows,
            ncols,
            width_ratios=width_ratios,
            height_ratios=height_ratios,
            wspace=wspace,
            hspace=hspace,
        )
        return self._grid

    def _resolve_axes(
        self,
        *,
        slot: tuple[int | slice, int | slice] | int | None = None,
        rect_mm: tuple[float, float, float, float] | None = None,
    ) -> plt.Axes:
        if rect_mm is not None:
            if not self._uses_freeform:
                self.fig.set_layout_engine(None)
                self._uses_freeform = True
            x_mm, y_mm, w_mm, h_mm = (v * self.scale for v in rect_mm)
            return self.fig.add_axes(
                [
                    x_mm / self.width_mm,
                    y_mm / self.height_mm,
                    w_mm / self.width_mm,
                    h_mm / self.height_mm,
                ]
            )
        if self._grid is None:
            self.add_grid(1, 1)
        assert self._grid is not None
        if slot is None:
            row, col = divmod(len(self.panels), self._grid.ncols)
            return self.fig.add_subplot(self._grid[row, col])
        if isinstance(slot, int):
            row, col = divmod(slot, self._grid.ncols)
            return self.fig.add_subplot(self._grid[row, col])
        return self.fig.add_subplot(self._grid[slot[0], slot[1]])

    def _label_panel(self, ax: plt.Axes, panel_id: str, title: str | None = None) -> None:
        label = panel_id.upper() if self.panel_case.startswith("upper") else panel_id.lower()
        ax.set_title(
            label, loc="left", fontweight="bold", fontsize=(self.font_pt + 1.5) * self.scale, pad=4.0 * self.scale
        )
        if title:
            ax.set_title(
                title,
                loc="center",
                fontweight="normal",
                fontsize=self.font_pt * self.scale,
                pad=4.0 * self.scale,
            )

    def place(
        self,
        panel_id: str,
        fn: Callable[..., Any],
        *,
        data: Any = None,
        slot: tuple[int | slice, int | slice] | int | None = None,
        rect_mm: tuple[float, float, float, float] | None = None,
        source_path: Path | None = None,
        title: str | None = None,
        **kwargs: Any,
    ) -> plt.Axes:
        if panel_id in self.axes_map:
            raise RfigError(f"duplicate panel id: {panel_id}")
        with matplotlib.rc_context(self.rc):
            ax = self._resolve_axes(slot=slot, rect_mm=rect_mm)
            if data is not None:
                fn(ax, data, **kwargs)
            else:
                fn(ax, **kwargs)
            self._label_panel(ax, panel_id, title=title)
        self.axes_map[panel_id] = ax
        self.panels.append(
            PanelRecord(
                panel_id=panel_id,
                kind="data_panel",
                title=title,
                source=str(source_path) if source_path else None,
                source_sha256=digest(source_path) if source_path and source_path.is_file() else None,
            )
        )
        return ax

    def place_image(
        self,
        panel_id: str,
        image_path: Path | str,
        *,
        slot: tuple[int | slice, int | slice] | int | None = None,
        rect_mm: tuple[float, float, float, float] | None = None,
        crop_px: tuple[int, int, int, int] | None = None,
        um_per_px: float | None = None,
        scale_bar_um: float | None = None,
        scale_bar_color: str = "white",
        roi_px: tuple[int, int, int, int] | None = None,
        roi_color: str = "#FFD700",
        channel_colors: list[str] | None = None,
        title: str | None = None,
    ) -> plt.Axes:
        """Lossless microscopy/primary image panel with calibrated scale bar and ROI box."""
        path = Path(image_path)
        if panel_id in self.axes_map:
            raise RfigError(f"duplicate panel id: {panel_id}")
        operations: list[dict[str, Any]] = []
        if crop_px is not None:
            operations.append({"op": "crop", "bounds_px": list(crop_px)})
        if scale_bar_um is not None:
            if um_per_px is None or um_per_px <= 0:
                raise RfigError("scale_bar_um requires explicit positive um_per_px calibration")
            operations.append(
                {"op": "scale_bar", "scale_bar_um": scale_bar_um, "um_per_px": um_per_px}
            )
        if roi_px is not None:
            operations.append({"op": "roi_box", "bounds_px": list(roi_px)})

        integrity = primary_integrity(path, operations)
        warnings = _check_channel_colors(channel_colors)

        with Image.open(path) as im:
            arr = np.asarray(im.crop(crop_px) if crop_px is not None else im)

        with matplotlib.rc_context(self.rc):
            ax = self._resolve_axes(slot=slot, rect_mm=rect_mm)
            ax.imshow(arr, aspect="equal", interpolation="nearest")
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)

            h, w = arr.shape[:2]
            if scale_bar_um is not None and um_per_px is not None:
                bar_px = scale_bar_um / um_per_px
                if bar_px <= 0 or bar_px > w * 0.9:
                    raise RfigError("scale bar length exceeds image width")
                margin_x = max(4.0, w * 0.05)
                margin_y = max(4.0, h * 0.06)
                bar_h = max(2.0, h * 0.025)
                x0, y0 = w - margin_x - bar_px, h - margin_y - bar_h
                ax.add_patch(
                    Rectangle((x0, y0), bar_px, bar_h, facecolor=scale_bar_color, edgecolor="none")
                )
                label = (
                    f"{int(scale_bar_um)} µm"
                    if float(scale_bar_um).is_integer()
                    else f"{scale_bar_um:g} µm"
                )
                ax.text(
                    x0 + bar_px / 2,
                    y0 - max(2.0, h * 0.02),
                    label,
                    color=scale_bar_color,
                    ha="center",
                    va="bottom",
                    fontsize=max(6.0, (self.font_pt - 0.5) * self.scale),
                    fontweight="bold",
                )

            if roi_px is not None:
                rx, ry, rw, rh = roi_px
                ax.add_patch(
                    Rectangle(
                        (rx, ry),
                        rw,
                        rh,
                        facecolor="none",
                        edgecolor=roi_color,
                        linewidth=1.0 * self.scale,
                    )
                )
            self._label_panel(ax, panel_id, title=title)

        self.axes_map[panel_id] = ax
        self.panels.append(
            PanelRecord(
                panel_id=panel_id,
                kind="primary_research_image",
                title=title,
                source=str(path),
                source_sha256=integrity["original"]["sha256"],
                operations=operations,
                warnings=warnings,
            )
        )
        return ax

    def place_inset(
        self,
        parent_panel_id: str,
        fn: Callable[..., Any],
        *,
        bounds: tuple[float, float, float, float] = (0.56, 0.54, 0.40, 0.40),
        data: Any = None,
        **kwargs: Any,
    ) -> plt.Axes:
        if parent_panel_id not in self.axes_map:
            raise RfigError(f"unknown parent panel id: {parent_panel_id}")
        parent_ax = self.axes_map[parent_panel_id]
        with matplotlib.rc_context(self.rc):
            inset = parent_ax.inset_axes(list(bounds))
            if data is not None:
                fn(inset, data, **kwargs)
            else:
                fn(inset, **kwargs)
            for spine in inset.spines.values():
                spine.set_visible(True)
                spine.set_linewidth(0.55 * self.scale)
                spine.set_edgecolor("#444444")
        return inset

    def draft_caption(self, claim: str, *, figure_id: str = "Fig. 1") -> str:
        chunks = [f"**{figure_id}.** {claim}"]
        for p in self.panels:
            label = p.panel_id.upper() if self.panel_case.startswith("upper") else p.panel_id.lower()
            desc = p.title or p.kind.replace("_", " ")
            scale_ops = [op for op in p.operations if op.get("op") == "scale_bar"]
            extra = f" Scale bar, {scale_ops[0]['scale_bar_um']:g} µm." if scale_ops else ""
            chunks.append(f"**{label}**, {desc}.{extra}")
        chunks.append(
            "[TODO: verify exact sample sizes n, error-bar definitions (SD/SE/95% CI), and statistical tests.]"
        )
        return " ".join(chunks)

    def export(
        self,
        out_dir: Path | str,
        *,
        figure_id: str = "Fig1",
        formats: tuple[str, ...] | list[str] = ("pdf", "svg", "png"),
        dpi: int | None = None,
        write_provenance: bool = True,
        close: bool = True,
    ) -> Path:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        save_dpi = dpi or self.dpi
        with matplotlib.rc_context(self.rc):
            for fmt in formats:
                self.fig.savefig(out / f"{figure_id}.{fmt}", format=fmt, dpi=save_dpi)
        if write_provenance:
            dump_yaml(
                out / "provenance.yaml",
                {
                    "figure_id": figure_id,
                    "journal": self.preset.journal,
                    "medium": self.medium,
                    "width_mm": round(self.width_mm, 2),
                    "height_mm": round(self.height_mm, 2),
                    "palette": self.palette_name,
                    "renderer_version": __version__,
                    "python": platform.python_version(),
                    "generated_at": datetime.now(UTC).isoformat(),
                    "panels": [
                        {
                            "id": p.panel_id,
                            "kind": p.kind,
                            "source": p.source,
                            "sha256": p.source_sha256,
                            "operations": p.operations,
                            "warnings": p.warnings,
                        }
                        for p in self.panels
                    ],
                },
            )
        if close:
            plt.close(self.fig)
        return out

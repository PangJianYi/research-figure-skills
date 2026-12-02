"""Tests for contracts, journal policies, FigureBoard, plots, rendering, schematics, and packaging."""

from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pytest
import yaml
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from research_figures import (
    BlockedError,
    FigureBoard,
    RfigError,
    annotate_significance,
    apply_transformations,
    check_figure,
    contract_from,
    format_audit_markdown,
    format_p_value,
    graph_from,
    inspect,
    kaplan_meier,
    package,
    plot_dotplot,
    plot_ecdf_compare,
    plot_kaplan_meier,
    plot_paired_slope,
    plot_raincloud_box,
    plot_strip_bar,
    plot_volcano,
    policy_check,
    primary_integrity,
    render,
    resolve_profile,
    schematic,
    summarize_dataset,
    validate_contract,
    validate_graph,
)
from research_figures.policy import digest, dump_yaml, fresh, policy_decision

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/contract"


def _copy_contract(tmp_path: Path) -> Path:
    for name in ("figure.yaml", "graph.yaml", "metrics.csv"):
        (tmp_path / name).write_bytes((EX / name).read_bytes())
    return tmp_path / "figure.yaml"


def test_contract_lineage_render_and_package(tmp_path: Path):
    cpath = _copy_contract(tmp_path)
    c = contract_from(cpath)
    validate_contract(c, tmp_path)
    out = render(cpath, ROOT)
    assert all((out / f"Fig1.{ext}").is_file() for ext in ("pdf", "svg", "png"))
    lineage = yaml.safe_load((out / "data-lineage.yaml").read_text(encoding="utf-8"))
    assert lineage["nodes"][0]["sha256"] == digest(tmp_path / "metrics.csv")

    report = inspect(out / "Fig1.pdf", c, base_dir=tmp_path)
    assert report["overall"] == "TECHNICAL_PASS"

    bundle = package(cpath, ROOT)
    assert (bundle / "artwork/Fig1.pdf").is_file()
    assert (bundle / "manifests/provenance.yaml").is_file()
    assert (bundle / "audit/accessibility_proof.png").is_file()


def test_no_fabrication_missing_values_and_stale_policy(tmp_path: Path):
    cpath = _copy_contract(tmp_path)
    c = contract_from(cpath)
    c.panels[0].plot.uncertainty = "invented"
    with pytest.raises(RfigError, match="missing-statistical"):
        validate_contract(c, tmp_path)

    c = contract_from(cpath)
    c.panels[0].plot.significance = "stars"
    with pytest.raises(RfigError, match="test-result contract"):
        validate_contract(c, tmp_path)

    csv = tmp_path / "missing.csv"
    csv.write_text("environment,pcc\nE1,\n", encoding="utf-8")
    c = contract_from(cpath)
    c.sources[0].path = "missing.csv"
    bad_path = tmp_path / "bad.yaml"
    dump_yaml(bad_path, c.model_dump(mode="json"))
    with pytest.raises(RfigError, match="missing values"):
        render(bad_path, ROOT)

    profile = resolve_profile(ROOT, contract_from(cpath).journal_context)
    profile["verification"]["last_verified"] = "2000-01-01"
    assert fresh(profile) == "STALE"
    assert policy_decision(profile, "data_visualization", "generative_image") == "BLOCKED"


def test_policy_operators_and_ai_blocking():
    base = contract_from(EX / "figure.yaml")

    assert any(r.rule_id == "NATURE-MAIN-WIDTH-001" and r.status == "PASS" for r in policy_check(ROOT, base))

    ai_bad = base.model_copy(deep=True)
    ai_bad.ai_usage = [{"capability": "generative_image"}]
    assert any(r.status == "BLOCKED" for r in policy_check(ROOT, ai_bad))

    for publisher, journal, width_mm in (
        ("elsevier", "cell", 85.0),
        ("generic", "generic", 89.0),
        ("pnas", "pnas", 87.0),
        ("ieee", "ieee", 88.9),
    ):
        c = base.model_copy(deep=True)
        c.journal_context.publisher = publisher
        c.journal_context.journal = journal
        c.export.width_mm = width_mm
        assert all(r.status == "PASS" for r in policy_check(ROOT, c))

    sci = base.model_copy(deep=True)
    sci.journal_context.publisher = "aaas"
    sci.journal_context.journal = "science"
    sci.journal_context.submission_phase = "initial"
    sci_res = policy_check(ROOT, sci)
    assert any(r.status == "MANUAL_CHECK" for r in sci_res)
    assert not any(r.status == "FAIL" for r in sci_res)


def test_schematic_and_primary_integrity(tmp_path: Path):
    gpath = tmp_path / "graph.yaml"
    gpath.write_bytes((EX / "graph.yaml").read_bytes())
    graph = graph_from(gpath)
    validate_graph(graph)
    assert schematic(gpath).is_file()
    graph.edges[0].evidence = []
    with pytest.raises(RfigError):
        validate_graph(graph)

    raw = tmp_path / "raw.png"
    Image.new("RGB", (20, 20)).save(raw)
    assert primary_integrity(raw, [{"op": "crop", "bounds_px": [0, 0, 10, 10]}])["original"]["sha256"] == digest(raw)
    with pytest.raises(BlockedError):
        primary_integrity(raw, [{"op": "generative_fill"}])


def test_figure_board_multipanel_plots_and_microscopy(tmp_path: Path):
    rng = np.random.default_rng(42)
    df_bar = pd.DataFrame(
        {"group": ["Ctrl"] * 8 + ["Treat"] * 8, "val": np.concatenate([rng.normal(1.0, 0.15, 8), rng.normal(1.8, 0.2, 8)])}
    )
    df_vol = pd.DataFrame(
        {"log2fc": rng.normal(0.0, 1.5, 40), "neglog10p": rng.uniform(0.1, 4.0, 40), "gene": [f"G{i}" for i in range(40)]}
    )
    df_paired = pd.DataFrame(
        {"subject": ["S1", "S2", "S3", "S4"] * 2, "cond": ["Pre"] * 4 + ["Post"] * 4, "score": [0.4, 0.5, 0.3, 0.45, 0.7, 0.75, 0.65, 0.8]}
    )
    df_km = pd.DataFrame(
        {"days": [5, 12, 18, 25, 30, 10, 22, 35, 48, 60], "event": [1, 1, 0, 1, 1, 0, 1, 0, 1, 0], "arm": ["Ctrl"] * 5 + ["Drug"] * 5}
    )
    raw_img = tmp_path / "cells.png"
    Image.fromarray(rng.integers(20, 220, size=(128, 128, 3), dtype=np.uint8)).save(raw_img)

    board = FigureBoard.from_journal("nature", width="double", height_mm=115.0)
    board.add_grid(2, 3, height_ratios=[1.0, 1.05])
    ax_a = board.place("a", plot_strip_bar, data=df_bar, slot=(0, 0), x="group", y="val", error="sd", title="Expression")
    annotate_significance(ax_a, 0, 1, y=2.2, p_value=0.0014, test="Welch t-test")
    board.place("b", plot_raincloud_box, data=df_bar, slot=(0, 1), x="group", y="val", violin=True)
    board.place("c", plot_volcano, data=df_vol, slot=(0, 2), x="log2fc", y="neglog10p", label_col="gene")
    board.place("d", plot_paired_slope, data=df_paired, slot=(1, 0), x="cond", y="score", subject="subject")
    board.place("e", plot_kaplan_meier, data=df_km, slot=(1, 1), time="days", event="event", group="arm")
    board.place_image(
        "f", raw_img, slot=(1, 2), um_per_px=0.5, scale_bar_um=20, roi_px=(20, 20, 32, 32), channel_colors=["#E600E6", "#00C800"]
    )

    assert "Scale bar, 20 µm." in board.draft_caption("Synthetic benchmark.")
    out = board.export(tmp_path / "out", figure_id="FigMulti", close=False)
    report = check_figure(board.fig, journal="nature", out_dir=out, cvd_proof=True)
    plt.close(board.fig)

    assert report["overall"] == "TECHNICAL_PASS", report["checks"]
    assert "# Figure Audit Report" in format_audit_markdown(report)


def test_dotplot_ecdf_inset_scaling_and_transformations(tmp_path: Path):
    assert format_p_value(5e-5) == "p < 1e-4"
    assert format_p_value(0.0014) == "p = 0.0014"
    t, s, lo, hi, ct, _ = kaplan_meier(np.array([2, 4, 6, 8]), np.array([1, 0, 1, 0]))
    assert s[0] == 1.0 and s[-1] < 1.0 and len(ct) == 2 and np.all(lo <= s) and np.all(s <= hi)

    paper = FigureBoard.from_journal("nature", width="single", height_mm=60.0, medium="paper")
    poster = FigureBoard.from_journal("nature", width="single", height_mm=60.0, medium="poster")
    assert poster.width_mm == pytest.approx(paper.width_mm * 2.2)
    plt.close(paper.fig)
    plt.close(poster.fig)

    df_dot = pd.DataFrame({"cell": ["T", "T", "B", "B"], "gene": ["CD3D", "MS4A1", "CD3D", "MS4A1"], "pct": [0.9, 0.1, 0.05, 0.85], "expr": [2.4, 0.2, 0.1, 2.8]})
    df_ecdf = pd.DataFrame({"val": [1.0, 2.0, 3.0, 2.5, 3.5, 4.5], "grp": ["A"] * 3 + ["B"] * 3})
    board = FigureBoard.from_journal("nature", width="double", height_mm=70.0)
    board.add_grid(1, 2)
    board.place("a", plot_dotplot, data=df_dot, slot=(0, 0), x="cell", y="gene", size="pct", color="expr")
    board.place("b", plot_ecdf_compare, data=df_ecdf, slot=(0, 1), value="val", group="grp")
    assert board.place_inset("b", lambda ax: ax.plot([0, 1], [0, 1])) is not None
    with pytest.raises(RfigError, match="explicit statistical test name"):
        annotate_significance(board.axes_map["b"], 0, 1, 0.5, p_value=0.01, test=" ")
    raw = tmp_path / "raw.png"
    Image.new("RGB", (64, 64), "black").save(raw)
    with pytest.raises(RfigError, match="um_per_px"):
        board.place_image("c", raw, scale_bar_um=10)
    plt.close(board.fig)

    tsv = tmp_path / "data.tsv"
    tsv.write_text("group\tval\nA\t10\nA\t\nB\t100\nB\t200\n", encoding="utf-8")
    assert summarize_dataset(tsv)["columns"]["val"]["missing"] == 1
    cleaned, log = apply_transformations(
        pd.read_csv(tsv, sep="\t"),
        [{"kind": "dropna", "columns": ["val"]}, {"kind": "log10", "column": "val", "output_column": "log_val"}],
        "s1",
    )
    assert len(cleaned) == 3 and log[0]["rows_dropped"] == 1 and np.isclose(cleaned["log_val"].iloc[0], 1.0)

"""Tests for standalone geometry, font, SVG, raster, CVD, duplication, and claim-data audits."""

from __future__ import annotations

from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from research_figures import (
    contract_from,
    inspect,
    render,
    save_cvd_proof,
    screen_image_duplication,
)

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/contract"


def test_audit_catches_bad_raster_and_external_svg(tmp_path: Path):
    c = contract_from(EX / "figure.yaml")
    bad_png = tmp_path / "lowdpi.png"
    Image.new("RGB", (20, 20)).save(bad_png, dpi=(600, 600))
    assert inspect(bad_png, c)["overall"] == "INCOMPLETE"

    bad_svg = tmp_path / "external.svg"
    bad_svg.write_text('<svg><image href="https://bad.invalid/x.png"/></svg>', encoding="utf-8")
    assert any(x["status"] == "FAIL" for x in inspect(bad_svg, c)["checks"])


def test_audit_catches_clipping_overlap_cvd_and_claim_direction(tmp_path: Path):
    # 1. Off-page clipped text
    fig, ax = plt.subplots(figsize=(89 / 25.4, 65 / 25.4))
    ax.plot([0, 1], [0, 1])
    ax.text(-0.35, 0.5, "CLIPPED_Y_LABEL", transform=ax.transAxes, fontsize=9)
    clipped_pdf = tmp_path / "clipped.pdf"
    fig.savefig(clipped_pdf)
    plt.close(fig)
    rep_clip = inspect(clipped_pdf, journal="nature")
    assert rep_clip["overall"] == "INCOMPLETE"
    assert any("clipped" in c["message"] and c["status"] == "FAIL" for c in rep_clip["checks"])

    # 2. Cross-line overlapping text
    fig, ax = plt.subplots(figsize=(89 / 25.4, 65 / 25.4), layout="constrained")
    ax.text(0.5, 0.5, "LabelAlpha", fontsize=9, ha="center", va="center")
    ax.text(0.5, 0.5, "LabelBeta", fontsize=9, ha="center", va="center")
    overlap_pdf = tmp_path / "overlap.pdf"
    fig.savefig(overlap_pdf)
    plt.close(fig)
    rep_ov = inspect(overlap_pdf, journal="nature")
    assert any("overlapping" in c["message"] and c["status"] == "WARN" for c in rep_ov["checks"])

    # 3. Red-green CVD warning & 4-way proof sheet
    fig, ax = plt.subplots(figsize=(89 / 25.4, 65 / 25.4), layout="constrained")
    ax.bar([0, 1], [5, 7], color=["#FF0000", "#00AA00"])
    rg_png = tmp_path / "redgreen.png"
    fig.savefig(rg_png, dpi=300)
    plt.close(fig)
    proof = tmp_path / "proof.png"
    rep_rg = inspect(rg_png, cvd_proof_path=proof)
    assert proof.is_file()
    assert any("red-green CVD" in c["message"] for c in rep_rg["checks"])

    # 4. Bidirectional claim direction check
    for name in ("figure.yaml", "metrics.csv"):
        (tmp_path / name).write_bytes((EX / name).read_bytes())
    out = render(tmp_path / "figure.yaml", ROOT)
    assert save_cvd_proof(out / "Fig1.png", tmp_path / "cvd.png").is_file()

    c_wrong = contract_from(tmp_path / "figure.yaml")
    c_wrong.claim.statement = "Model B has higher PCC in this fixture."
    assert inspect(out / "Fig1.pdf", c_wrong, base_dir=tmp_path)["overall"] == "INCOMPLETE"

    c_right = contract_from(tmp_path / "figure.yaml")
    c_right.claim.statement = "Model B has lower PCC in this fixture."
    assert inspect(out / "Fig1.pdf", c_right, base_dir=tmp_path)["overall"] == "TECHNICAL_PASS"


def test_duplication_screening_catches_cloned_patch(tmp_path: Path):
    rng = np.random.default_rng(7)
    img = rng.integers(10, 240, size=(128, 128), dtype=np.uint8)
    clean_path = tmp_path / "clean.png"
    Image.fromarray(img).save(clean_path)
    assert screen_image_duplication(clean_path)["status"] == "PASS"

    cloned = img.copy()
    cloned[64:96, 64:96] = cloned[0:32, 0:32]
    cloned_path = tmp_path / "cloned.png"
    Image.fromarray(cloned).save(cloned_path)
    assert screen_image_duplication(cloned_path)["status"] == "WARN"

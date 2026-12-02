"""Tests for CLI commands, packaged resources, multi-agent skill install, and stdio MCP server."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image
from typer.testing import CliRunner

from research_figures import render
from research_figures.agent import install as install_skill
from research_figures.agent import uninstall as uninstall_skill
from research_figures.cli import app
from research_figures.mcp import handle_request
from research_figures.resources import ROOT as RES_ROOT
from research_figures.resources import iter_bundled_skills, iter_profiles, resource_path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/contract"


def test_packaged_resources_and_multi_agent_skill_install(tmp_path: Path):
    assert list(iter_profiles())
    assert list(iter_bundled_skills())
    assert resource_path("contract.schema.json").is_file()
    assert RES_ROOT.joinpath("project.toml").is_file()

    manifest = install_skill("claude", global_=False, project=tmp_path)
    files = manifest["skills"]["research-figure"]["files"]
    assert "SKILL.md" in files and "rules/layout.md" in files
    assert (tmp_path / ".agents/skills/research-figure/rules/layout.md").is_file()

    removed = uninstall_skill("claude", global_=False, project=tmp_path)
    assert removed["status"] == "PASS"
    assert not (tmp_path / ".agents/skills/research-figure").exists()


def test_cli_commands_and_strict_markdown_audit(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    assert runner.invoke(app, ["--version"]).exit_code == 0
    assert runner.invoke(app, ["doctor", "--json"]).exit_code == 0
    assert runner.invoke(app, ["self-test"]).exit_code == 0
    assert runner.invoke(app, ["presets"]).exit_code == 0
    assert "claude" in runner.invoke(app, ["agent", "list"]).stdout
    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["new", "Fig1", "--source", "data.csv"]).exit_code == 0
    assert runner.invoke(app, ["agent", "install", "--project", str(tmp_path)]).exit_code == 0
    assert (tmp_path / ".agents/skills/research-figure-install.json").is_file()
    assert runner.invoke(app, ["inspect-data", str(EX / "metrics.csv")]).exit_code == 0
    assert runner.invoke(app, ["caption", str(EX / "figure.yaml")]).exit_code == 0

    scaff = runner.invoke(
        app, ["scaffold", "Fig2", "--journal", "cell", "--width", "single", "--out-dir", str(tmp_path)]
    )
    assert scaff.exit_code == 0 and (tmp_path / "plot_fig2.py").is_file()

    for name in ("figure.yaml", "metrics.csv"):
        (tmp_path / name).write_bytes((EX / name).read_bytes())
    out = render(tmp_path / "figure.yaml", ROOT)
    md_out = tmp_path / "audit.md"
    chk = runner.invoke(
        app,
        [
            "check",
            str(out / "Fig1.pdf"),
            "--contract",
            str(tmp_path / "figure.yaml"),
            "--no-cvd-proof",
            "--strict",
            "--format",
            "md",
            "--out",
            str(md_out),
        ],
    )
    assert chk.exit_code == 0
    assert "TECHNICAL_PASS" in md_out.read_text(encoding="utf-8")


def test_mcp_server_tools_and_resources(tmp_path: Path):
    init_resp = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp is not None and init_resp["result"]["serverInfo"]["name"] == "research-figure"

    tools_resp = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert tools_resp is not None
    names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert {"rfig_inspect_dataset", "rfig_resolve_journal_policy", "rfig_audit_artifact", "rfig_check_primary_image", "rfig_draft_caption"} <= names

    res_list = handle_request({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})
    assert res_list is not None
    uris = {r["uri"] for r in res_list["result"]["resources"]}
    assert "rfig://presets" in uris and "rfig://rules/layout" in uris

    res_read = handle_request(
        {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "rfig://rules/layout"}}
    )
    assert res_read is not None and "FigureBoard" in res_read["result"]["contents"][0]["text"]

    cap_resp = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "rfig_draft_caption", "arguments": {"contract_path": str(EX / "figure.yaml")}},
        }
    )
    assert cap_resp is not None and cap_resp["result"]["isError"] is False
    assert "Fig1" in json.loads(cap_resp["result"]["content"][0]["text"])["caption"]

    raw_img = tmp_path / "img.png"
    Image.new("RGB", (64, 64), "black").save(raw_img)
    img_resp = handle_request(
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "rfig_check_primary_image",
                "arguments": {"image_path": str(raw_img), "channel_colors": ["#FF0000", "#00FF00"]},
            },
        }
    )
    assert img_resp is not None and img_resp["result"]["isError"] is False
    assert len(json.loads(img_resp["result"]["content"][0]["text"])["channel_warnings"]) == 1

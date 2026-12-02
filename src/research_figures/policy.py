"""Typed figure contracts, validation, and scoped journal policy evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from hashlib import sha256
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field

from .resources import iter_profiles

ARTIFACTS = {
    "data_visualization",
    "primary_research_image",
    "explanatory_schematic",
    "method_architecture",
    "protein_structure",
    "graphical_abstract",
    "cover_art",
    "extended_data",
    "supplementary_figure",
}

PLOTS = {
    "scatter",
    "line",
    "point_range",
    "bar",
    "box",
    "violin",
    "histogram",
    "ecdf",
    "heatmap",
    "roc",
    "pr",
    "calibration",
    "confusion_matrix",
    "forest",
    "volcano",
    "paired_slope",
    "dotplot",
    "kaplan_meier",
}

CAPABILITIES = {
    "deterministic_plot",
    "deterministic_vector",
    "traditional_image_processing",
    "llm_code_assist",
    "llm_layout_planning",
    "vlm_visual_critic",
    "generative_image",
    "licensed_asset_library",
}


class RfigError(ValueError):
    """Contract, data, or preflight error."""


class BlockedError(RfigError):
    """Policy or primary-image integrity block."""


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise RfigError(f"missing input: {path}")
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RfigError(f"invalid YAML mapping: {path}")
    return value


def dump_yaml(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(value, sort_keys=False, allow_unicode=True), encoding="utf-8")


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: str
    kind: str
    path: str
    sha256: str | None = None
    scientific_role: str | None = None


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    statement: str
    scope: str | None = None
    evidence_panel_ids: list[str] = Field(default_factory=list)


def validate_claim_panels(claim: Claim, panel_ids: list[str]) -> None:
    missing = [pid for pid in claim.evidence_panel_ids if pid not in set(panel_ids)]
    if missing:
        raise RfigError(f"claim references missing panels: {', '.join(missing)}")


class JournalContext(BaseModel):
    model_config = ConfigDict(extra="forbid")
    publisher: str
    journal: str
    submission_phase: str
    article_type: str | None = None
    profile_id: str | None = None


class Plot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: str
    source: str
    x: str | None = None
    y: str | None = None
    group: str | None = None
    uncertainty: str | None = None
    significance: str | None = None
    smoothing: str | None = None
    interpolation: str | None = None


class Panel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    purpose: str
    plot: Plot
    axes: dict[str, Any] = Field(default_factory=dict)
    encoding: dict[str, Any] = Field(default_factory=dict)
    legend: dict[str, Any] = Field(default_factory=dict)


class Export(BaseModel):
    model_config = ConfigDict(extra="forbid")
    formats: list[str]
    output_dir: str
    width_mm: float
    height_mm: float
    dpi: int = 450


class FigureContract(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str
    figure_id: str
    claim: Claim
    journal_context: JournalContext
    artifact_class: str
    sources: list[Source]
    panels: list[Panel]
    export: Export
    title: str | None = None
    transformations: list[dict[str, Any]] = Field(default_factory=list)
    statistics: dict[str, Any] = Field(default_factory=dict)
    layout: dict[str, Any] = Field(default_factory=dict)
    accessibility: dict[str, Any] = Field(default_factory=dict)
    ai_usage: list[dict[str, Any]] = Field(default_factory=list)
    assets: list[dict[str, Any]] = Field(default_factory=list)
    provenance: dict[str, Any] = Field(default_factory=dict)


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str
    locator: str


class GraphNode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    label: str
    semantic: bool
    kind: str
    evidence: list[Evidence] = Field(default_factory=list)


class GraphEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str
    target: str
    relation: str
    semantic: bool = True
    evidence: list[Evidence] = Field(default_factory=list)


class SemanticGraph(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str
    graph_id: str
    nodes: list[GraphNode]
    edges: list[GraphEdge]


def contract_from(path: Path) -> FigureContract:
    return FigureContract.model_validate(load_yaml(path))


def graph_from(path: Path) -> SemanticGraph:
    return SemanticGraph.model_validate(load_yaml(path))


def validate_contract(contract: FigureContract, base: Path) -> None:
    if contract.artifact_class not in ARTIFACTS:
        raise RfigError("unsupported artifact class")
    if not contract.sources or not contract.panels:
        raise RfigError("sources and panels are required")
    ids = {s.source_id for s in contract.sources}
    if len(ids) != len(contract.sources):
        raise RfigError("source ids must be unique")
    panel_ids = [p.id for p in contract.panels]
    if len(panel_ids) != len(set(panel_ids)):
        raise RfigError("panel ids must be unique")
    validate_claim_panels(contract.claim, panel_ids)
    if not ({"pdf", "svg"} & set(contract.export.formats)):
        raise RfigError("vector output required")
    for source in contract.sources:
        source_path = base / source.path
        if not source_path.is_file():
            raise RfigError(f"missing source: {source.path}")
        if source.sha256 and digest(source_path) != source.sha256:
            raise RfigError(f"source sha256 mismatch: {source.source_id}")
    declared_transforms = {
        t.get("kind") or t.get("name") for t in contract.transformations if isinstance(t, dict)
    }
    declared_tests = contract.statistics.get("tests", {})
    for panel in contract.panels:
        if panel.plot.type not in PLOTS or panel.plot.source not in ids:
            raise RfigError("unsupported plot or unresolved panel source")
        if panel.plot.uncertainty and panel.plot.uncertainty not in contract.statistics.get(
            "uncertainty", {}
        ):
            raise RfigError("missing-statistical-evidence")
        if panel.plot.significance and not (
            isinstance(declared_tests, dict)
            and panel.plot.significance in declared_tests
            and isinstance(declared_tests[panel.plot.significance], dict)
            and declared_tests[panel.plot.significance].get("test")
        ):
            raise RfigError("significance requires explicit supported test-result contract")
        if panel.plot.smoothing and panel.plot.smoothing not in declared_transforms:
            raise RfigError("undeclared transformation requested")
        if panel.plot.interpolation and panel.plot.interpolation not in declared_transforms:
            raise RfigError("undeclared transformation requested")
        if not panel.axes.get("x_label") or not panel.axes.get("y_label"):
            raise RfigError("axis labels required")


def validate_graph(graph: SemanticGraph) -> None:
    ids = [n.id for n in graph.nodes]
    if len(ids) != len(set(ids)):
        raise RfigError("node ids must be unique")
    known = set(ids)
    for n in graph.nodes:
        if n.semantic and not n.evidence:
            raise RfigError(f"semantic node lacks evidence: {n.id}")
    for e in graph.edges:
        if e.source not in known or e.target not in known:
            raise RfigError("edge points to missing node")
        if e.semantic and (not e.evidence or not e.relation.strip()):
            raise RfigError("semantic edge lacks evidence")


@dataclass
class RuleResult:
    rule_id: str
    status: str
    expected: Any
    observed: Any
    source_id: str
    verification_status: str


def profiles(root: Path | None = None) -> list[dict[str, Any]]:
    del root
    return list(iter_profiles())


def resolve_profile(
    root: Path | None, context: JournalContext, artifact_class: str = "data_visualization"
) -> dict[str, Any]:
    if context.profile_id:
        for profile in profiles(root):
            if profile["profile_id"] == context.profile_id:
                return profile
    candidates = []
    for profile in profiles(root):
        scope = profile["scope"]
        if (
            profile["publisher"] == context.publisher
            and profile["journal"] == context.journal
            and (
                scope["submission_phase"] == context.submission_phase
                or context.journal == "generic"
            )
        ):
            score = sum(
                [
                    scope["submission_phase"] == context.submission_phase,
                    scope.get("article_type") == context.article_type,
                    scope["artifact_class"] == artifact_class,
                ]
            )
            candidates.append((score, profile))
    if not candidates:
        raise RfigError("no scoped journal profile")
    return max(candidates, key=lambda x: x[0])[1]


def fresh(profile: dict[str, Any]) -> str:
    v = profile.get("verification", {})
    last = v.get("last_verified")
    ttl = int(v.get("stale_after_days", 90))
    if not last:
        return "UNVERIFIED"
    return (
        "STALE"
        if (datetime.now(UTC).date() - date.fromisoformat(str(last))).days > ttl
        else v.get("status", "UNVERIFIED")
    )


def policy_decision(profile: dict[str, Any], artifact: str, capability: str) -> str:
    if capability not in CAPABILITIES:
        raise RfigError("unknown capability")
    ai = profile.get("ai_policy", {})
    decision = ai.get(artifact, {}).get(capability, "UNKNOWN")
    if capability == "generative_image" and (
        decision == "UNKNOWN" or fresh(profile) in {"STALE", "UNVERIFIED"}
    ):
        return "BLOCKED"
    return decision


def _observe_property(contract: FigureContract, prop: str, profile: dict[str, Any]) -> Any:
    if prop == "export.width_mm":
        return contract.export.width_mm
    if prop == "export.height_mm":
        return contract.export.height_mm
    if prop == "export.dpi":
        return contract.export.dpi
    if prop == "export.formats":
        return list(contract.export.formats)
    if prop == "typography.panel_labels":
        declared = contract.layout.get("panel_label_case")
        if declared:
            return {"case": declared}
        for rule in profile.get("rules", []):
            if rule.get("property") == "typography.panel_labels" and isinstance(
                rule.get("value"), dict
            ):
                return rule["value"]
        return {"case": "lowercase"}
    if prop == "axes.units":
        has_axis_labels = all(
            p.axes.get("x_label") and p.axes.get("y_label") for p in contract.panels
        )
        return has_axis_labels and (bool(contract.statistics.get("units")) or bool(contract.panels))
    if prop.startswith("ai.capability."):
        cap = prop.removeprefix("ai.capability.")
        return any(use.get("capability") == cap for use in contract.ai_usage)
    return None


def _evaluate_rule(op: str, observed: Any, expected: Any) -> str:
    if op == "manual":
        return "MANUAL_CHECK"
    if op == "in":
        return "PASS" if observed in expected else "FAIL"
    if op == "lte":
        return "PASS" if observed is not None and observed <= expected else "FAIL"
    if op == "gte":
        return "PASS" if observed is not None and observed >= expected else "FAIL"
    if op == "eq":
        return "PASS" if observed == expected else "FAIL"
    if op == "require":
        return "PASS" if bool(observed) is bool(expected) else "FAIL"
    if op == "forbid":
        return "BLOCKED" if observed is True else "PASS"
    return "MANUAL_CHECK"


def policy_check(root: Path | None, contract: FigureContract) -> list[RuleResult]:
    profile = resolve_profile(root, contract.journal_context, contract.artifact_class)
    verification = fresh(profile)
    results: list[RuleResult] = []
    for rule in profile["rules"]:
        observed = _observe_property(contract, rule["property"], profile)
        status = _evaluate_rule(rule["operator"], observed, rule["value"])
        results.append(
            RuleResult(
                rule["rule_id"],
                status,
                rule["value"],
                observed,
                rule["source_id"],
                verification,
            )
        )
    for use in contract.ai_usage:
        decision = policy_decision(profile, contract.artifact_class, use["capability"])
        if decision in {"FORBID", "BLOCKED"}:
            results.append(
                RuleResult(
                    "AI-POLICY", "BLOCKED", decision, use["capability"], "policy", verification
                )
            )
    return results

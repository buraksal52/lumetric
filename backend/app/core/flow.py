"""Flow data for an analysis (API-03): observed edges with source links, plus separately marked assumed edges and steps.

Observed edges are payer -> target payments from the stored record. Assumed edges exist only if the scenario returns funds
(controlled_target style): one assumed return edge target -> payer per observed edge with the same count and volume. They are
hypothetical, carry no source links, and are never merged with observed edges.
"""
from __future__ import annotations

from typing import Any


def build_flow(result: dict[str, Any] | None) -> dict[str, Any] | None:
    if not result or not result.get("relationships"):
        return None
    rel = result["relationships"]
    scenario = result.get("scenario")
    observed = [{**e, "kind": "observed"} for e in rel["edges"]]
    steps = []
    assumed_edges = []
    if scenario:
        steps = [{"index": i, "kind": s["kind"], "description": s["description"], "operation_count": s["operation_count"],
                  "amount_stroops": s.get("amount_stroops"), "basis": s["basis"], "kind_label": "assumed"}
                 for i, s in enumerate(scenario["plan"]["steps"], start=1)]
        if any(s["kind"] == "return" for s in scenario["plan"]["steps"]):
            assumed_edges = [{"kind": "assumed", "source": e["target"], "target": e["source"], "asset": e["asset"],
                              "payment_count": e["payment_count"], "volume_stroops": e["volume_stroops"], "source_urls": [],
                              "note": "hypothetical return of the observed payments; not an observed transfer"} for e in rel["edges"]]
    quality = result.get("data_quality") or {}
    return {
        "observed_edges": observed, "assumed_edges": assumed_edges, "assumed_steps": steps,
        "coverage": {"edges_total": rel["edges_total"], "edges_shown": len(rel["edges"]), "edges_truncated": rel["edges_truncated"],
                     "data_coverage": quality.get("coverage"), "partial_reasons": quality.get("partial_reasons", [])},
        "funders": rel["funders"], "funder_groups": rel["funder_groups"], "fee_payers": rel["fee_payers"],
        "notes": rel["notes"],
        "labels": "observed edges are payer -> target payments seen on the source; assumed edges and steps belong to a hypothetical plan",
    }


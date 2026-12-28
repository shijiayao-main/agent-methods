#!/usr/bin/env python3
"""Report validation skeleton for swarm governance.

Checks report HTML self-containment, report data schema, obligations ledgers,
gate-result conditions, and uncompromised provenance against read-only DB.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT_DEFAULT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import governance_check as gc  # noqa: E402
import verify_provenance as vp  # noqa: E402


def check_html_self_contained(text: str) -> list[str]:
    issues: list[str] = []
    if not re.search(r"<!doctype\s+html|<html\b", text, re.I):
        issues.append("missing HTML document structure")
    if "{{" in text:
        issues.append("unresolved {{ placeholder")
    if re.search(r"https?://", text, re.I):
        issues.append("external network URL present")
    if re.search(r"@import\b|//cdn\b", text, re.I):
        issues.append("external import/CDN reference present")
    if len(text.strip()) < 100:
        issues.append("HTML content too short")
    return issues


def _resolve_path(root: Path, p: str) -> Path:
    q = Path(p)
    return q if q.is_absolute() else (root / q)


def validate_final_activity_views(html_text: str, facts: dict[str, Any] | None) -> list[str]:
    issues: list[str] = []
    if 'id="agent-topology"' not in html_text:
        issues.append("missing #agent-topology section")
    if 'id="agent-launch-order"' not in html_text:
        issues.append("missing #agent-launch-order section")
    node_count = len(re.findall(r"\bdata-agent-node(?:\s|=|>)", html_text))
    edge_count = len(re.findall(r"\bdata-agent-edge(?:\s|=|>)", html_text))
    launch_tags = re.findall(r"<[^>]*\bdata-agent-launch=\"[^\"]+\"[^>]*>", html_text)
    if node_count < 2:
        issues.append(f"agent topology needs at least 2 nodes, found {node_count}")
    if edge_count < 1:
        issues.append(f"agent topology needs at least 1 edge, found {edge_count}")
    if len(launch_tags) < 1:
        issues.append("agent launch timeline is empty")
    launch_times: list[datetime] = []
    for tag in launch_tags:
        match = re.search(r'\bdata-launched-at="([^"]+)"', tag)
        if match:
            try:
                launch_times.append(
                    datetime.fromisoformat(match.group(1).replace("Z", "+00:00"))
                )
            except ValueError:
                issues.append(f"invalid data-launched-at timestamp: {match.group(1)}")
    if len(launch_times) != len(launch_tags):
        issues.append("every launch row must expose data-launched-at")
    elif launch_times != sorted(launch_times):
        issues.append("agent launch rows are not in nondecreasing timestamp order")
    if facts and facts.get("report_kind") == "final":
        graph = facts.get("agent_graph") or {}
        launches = facts.get("agent_launch_order") or []
        expected_nodes = len(graph.get("nodes") or [])
        expected_edges = len(graph.get("edges") or [])
        if node_count != expected_nodes:
            issues.append(f"HTML agent node count {node_count} != report data {expected_nodes}")
        if edge_count != expected_edges:
            issues.append(f"HTML agent edge count {edge_count} != report data {expected_edges}")
        if len(launch_tags) != len(launches):
            issues.append(f"HTML launch count {len(launch_tags)} != report data {len(launches)}")
        reporting_edges = [
            edge for edge in graph.get("edges") or [] if edge.get("kind") == "reporting"
        ]
        topology_status = graph.get("logical_topology_status")
        if not reporting_edges and topology_status != "incomplete":
            issues.append(
                "logical reporting graph is absent; mark logical_topology_status "
                "as incomplete and disclose the gap"
            )
        if topology_status == "incomplete" and not str(
            graph.get("logical_topology_gap") or ""
        ).strip():
            issues.append("incomplete logical topology must include logical_topology_gap")
    return issues


def validate_report(root: Path, run_id: str, report_path: str, md_path: str | None = None,
                    facts_path: str | None = None, obligations_paths: list[str] | None = None,
                    gate_paths: list[str] | None = None, provenance_path: str | None = None,
                    user_decision_path: str | None = None, db_path: str | None = None,
                    executor_handle: str | None = None, executive_handle: str | None = None) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    # HTML
    rp = _resolve_path(root, report_path)
    html_text: str | None = None
    if not rp.exists():
        add("report_html_exists", False, str(rp))
    else:
        html_text = rp.read_text(encoding="utf-8", errors="replace")
        issues = check_html_self_contained(html_text)
        add("report_html_self_contained", not issues, "; ".join(issues) if issues else "ok")

    # MD mirror
    if md_path:
        mp = _resolve_path(root, md_path)
        if not mp.exists():
            add("report_md_exists", False, str(mp))
        else:
            mdt = mp.read_text(encoding="utf-8", errors="replace")
            add("report_md_mirror", bool(mdt.strip()) and "{{" not in mdt, "ok" if mdt.strip() else "empty")

    # facts
    facts = None
    if not facts_path:
        add("report_facts_present", False, "missing report-data/facts path")
    else:
        fp = _resolve_path(root, facts_path)
        if not fp.exists():
            add("report_facts_present", False, f"missing {fp}")
        else:
            try:
                facts = json.loads(fp.read_text(encoding="utf-8"))
                schema = gc.load_schema(root, "skills/swarm/tools/schema/report-data.schema.json")
                errs: list[str] = []
                gc.validate_schema(facts, schema, "report-data", errs)
                add("report_facts_schema", not errs, "; ".join(errs) if errs else "ok")
            except Exception as exc:
                add("report_facts_schema", False, f"parse error: {exc}")

    # Final user-facing reports must visualize the measured agent activity.
    is_final_report = rp.name.startswith("EXEC_REPORT") or (
        isinstance(facts, dict) and facts.get("report_kind") == "final"
    )
    if is_final_report:
        if html_text is None:
            add("final_agent_activity_views", False, "report HTML missing")
        else:
            activity_issues = validate_final_activity_views(html_text, facts if isinstance(facts, dict) else None)
            add(
                "final_agent_activity_views",
                not activity_issues,
                "; ".join(activity_issues) if activity_issues else "ok",
            )

    # obligations
    ob_paths = obligations_paths or []
    if not ob_paths:
        add("obligations_present", False, "no obligations ledger provided")
    else:
        ob_schema = gc.load_schema(root, "skills/swarm/tools/schema/obligations.schema.json")
        all_ok = True
        details: list[str] = []
        for p in ob_paths:
            op = _resolve_path(root, p)
            if not op.exists():
                all_ok = False
                details.append(f"missing {p}")
                continue
            try:
                data = json.loads(op.read_text(encoding="utf-8"))
                errs = []
                gc.validate_schema(data, ob_schema, f"obligations:{p}", errs)
                if errs:
                    all_ok = False
                    details.extend(errs)
                    continue
                for row in data.get("rows", []):
                    if row.get("verdict") == "PASS":
                        ev = row.get("evidence_path", "")
                        ev_path = _resolve_path(root, ev) if ev else None
                        if not ev or not ev_path.exists():
                            all_ok = False
                            details.append(f"{p}:{row.get('obligation_id')} evidence missing: {ev}")
                        elif row.get("evidence_sha256"):
                            actual = hashlib.sha256(ev_path.read_bytes()).hexdigest()
                            if actual != row["evidence_sha256"]:
                                all_ok = False
                                details.append(f"{p}:{row.get('obligation_id')} evidence_sha256 mismatch")
                        if row.get("unmet"):
                            all_ok = False
                            details.append(f"{p}:{row.get('obligation_id')} PASS but marked unmet")
                        if row.get("real_world") is True and row.get("evidence_type") not in ("real-output replay", "user ground truth"):
                            all_ok = False
                            details.append(f"{p}:{row.get('obligation_id')} real-world PASS needs real-output replay or user ground truth")
            except Exception as exc:
                all_ok = False
                details.append(f"{p}: parse error {exc}")
        add("obligations_valid", all_ok, "; ".join(details) if details else "ok")

    # gate conditions
    gate_ok = True
    gate_details: list[str] = []
    gate_schema = gc.load_schema(root, "skills/swarm/tools/schema/gate-result.schema.json")
    for p in gate_paths or []:
        gp = _resolve_path(root, p)
        if not gp.exists():
            gate_ok = False
            gate_details.append(f"missing gate result {p}")
            continue
        try:
            data = json.loads(gp.read_text(encoding="utf-8"))
            errs = []
            gc.validate_schema(data, gate_schema, f"gate:{p}", errs)
            if errs:
                gate_ok = False
                gate_details.extend(errs)
                continue
            for c in data.get("conditions", []):
                if c.get("status") != "closed":
                    gate_ok = False
                    gate_details.append(f"{p}:{c.get('condition_id')} is open")
                else:
                    for req in ("independent_closer", "closure_evidence_path", "closure_verdict"):
                        if not c.get(req):
                            gate_ok = False
                            gate_details.append(f"{p}:{c.get('condition_id')} closed missing {req}")
                    if c.get("closure_evidence_path") and not _resolve_path(root, c["closure_evidence_path"]).exists():
                        gate_ok = False
                        gate_details.append(f"{p}:{c.get('condition_id')} closure evidence missing")
            for f in data.get("findings", []):
                if f.get("severity") == "P0" and data.get("verdict") == "PASS":
                    gate_ok = False
                    gate_details.append(f"{p}: P0 finding on PASS verdict")
        except Exception as exc:
            gate_ok = False
            gate_details.append(f"{p}: parse error {exc}")
    add("gate_conditions", gate_ok, "; ".join(gate_details) if gate_details else "ok")

    # provenance:
    if not provenance_path or not db_path:
        add("provenance_recomputed", False, "provenance result and read-only DB are required")
    else:
        pp = _resolve_path(root, provenance_path)
        if not pp.exists():
            add("provenance_recomputed", False, f"missing {pp}")
        else:
            try:
                schema = gc.load_schema(root, "skills/swarm/tools/schema/provenance-result.schema.json")
                data = json.loads(pp.read_text(encoding="utf-8"))
                errs = []
                gc.validate_schema(data, schema, "provenance-result", errs)
                if errs:
                    add("provenance_recomputed", False, "; ".join(errs))
                else:
                    ok, perrs, _ = vp.verify_result_file(
                        db_path, pp,
                        _resolve_path(root, user_decision_path) if user_decision_path else None,
                    )
                    add("provenance_recomputed", ok, "; ".join(perrs) if perrs else "recomputed from DB ok")
            except Exception as exc:
                add("provenance_recomputed", False, f"parse error: {exc}")

    verdict = "PASS" if all(c["status"] == "pass" for c in checks) else "BLOCKED"
    exec_handle = executor_handle or "report-validation-executor"
    result = {
        "run_id": run_id,
        "target_report_path": report_path,
        "verdict": verdict,
        "checks": checks,
        "executor_handle": exec_handle,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "output_sha256": hashlib.sha256(json.dumps(checks, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
    }
    if executive_handle:
        result["executive_handle"] = executive_handle
    if facts_path:
        result["report_data_path"] = facts_path
    if provenance_path:
        result["provenance_result_path"] = provenance_path
    return result


def validate_report_audit(root: Path, validation_result_path: str, audit_path: str,
                          executor_handle: str | None = None,
                          executive_handle: str | None = None) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    vp_path = _resolve_path(root, validation_result_path)
    ap_path = _resolve_path(root, audit_path)
    validation = None
    audit = None
    if not vp_path.exists():
        add("validation_result_exists", False, str(vp_path))
    else:
        try:
            validation = json.loads(vp_path.read_text(encoding="utf-8"))
            errors: list[str] = []
            gc.validate_schema(validation, gc.load_schema(root, "skills/swarm/tools/schema/report-validation.schema.json"), "report-validation", errors)
            add("validation_result_schema", not errors, "; ".join(errors) if errors else "ok")
        except Exception as exc:
            add("validation_result_schema", False, f"parse error: {exc}")
    if not ap_path.exists():
        add("audit_result_exists", False, str(ap_path))
    else:
        try:
            audit = json.loads(ap_path.read_text(encoding="utf-8"))
            errors = []
            gc.validate_schema(audit, gc.load_schema(root, "skills/swarm/tools/schema/report-audit.schema.json"), "report-audit", errors)
            add("audit_result_schema", not errors, "; ".join(errors) if errors else "ok")
        except Exception as exc:
            add("audit_result_schema", False, f"parse error: {exc}")

    if validation is not None and audit is not None:
        add("run_id_match", validation.get("run_id") == audit.get("run_id"), f"validation={validation.get('run_id')} audit={audit.get('run_id')}")
        add("validation_verdict_pass", validation.get("verdict") == "PASS", str(validation.get("verdict")))
        add("audit_verdict_pass", audit.get("verdict") == "PASS", str(audit.get("verdict")))
        exec_h = executor_handle or validation.get("executor_handle") or "report-validation-executor"
        exec_handle = validation.get("executive_handle") or executive_handle
        auditor = str(audit.get("auditor_handle", ""))
        add("auditor_not_executor", bool(auditor) and auditor != exec_h, f"auditor={auditor} executor={exec_h}")
        if exec_handle:
            add("auditor_not_executive", auditor != exec_handle, f"auditor={auditor} executive={exec_handle}")
        audit_vp = audit.get("validation_result_path")
        audit_sha = audit.get("validation_result_sha256")
        add("audit_references_validation_result", bool(audit_vp and audit_sha), "validation_result_path and validation_result_sha256 required")
        if audit_vp and audit_sha:
            arp = _resolve_path(root, audit_vp)
            if not arp.exists():
                add("audit_validation_sha_match", False, f"missing referenced validation result {audit_vp}")
            else:
                actual = hashlib.sha256(arp.read_bytes()).hexdigest()
                add("audit_validation_sha_match", actual == audit_sha, f"file={actual} audit={audit_sha}")
        for f in audit.get("findings", []):
            if f.get("severity") == "P0":
                add("audit_no_p0_on_pass", False, "P0 finding present")
                break
        else:
            add("audit_no_p0_on_pass", True, "ok")

    verdict = "PASS" if checks and all(c["status"] == "pass" for c in checks) else "BLOCKED"
    result = {
        "run_id": (validation or {}).get("run_id", "unknown") if isinstance(validation, dict) else "unknown",
        "target_report_path": (validation or {}).get("target_report_path", "") if isinstance(validation, dict) else "",
        "verdict": verdict,
        "checks": checks,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "output_sha256": hashlib.sha256(json.dumps(checks, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
    }
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="swarm report validator")
    ap.add_argument("--root", default=str(ROOT_DEFAULT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--run-id", required=True)
    p.add_argument("--report", required=True)
    p.add_argument("--md", default=None)
    p.add_argument("--facts", default=None)
    p.add_argument("--obligations", action="append", default=[])
    p.add_argument("--gate", action="append", default=[])
    p.add_argument("--provenance", default=None)
    p.add_argument("--user-decision", default=None)
    p.add_argument("--db", default=None)
    p.add_argument("--executor-handle", default=None)
    p.add_argument("--executive-handle", default=None)
    p.add_argument("--out", default=None)
    p = sub.add_parser("audit")
    p.add_argument("--validation-result", required=True)
    p.add_argument("--audit", required=True)
    p.add_argument("--executor-handle", default=None)
    p.add_argument("--executive-handle", default=None)
    p.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if args.cmd == "audit":
        res = validate_report_audit(
            root, args.validation_result, args.audit,
            executor_handle=args.executor_handle, executive_handle=args.executive_handle,
        )
        text = json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True)
        if args.out:
            outp = _resolve_path(root, args.out)
            outp.parent.mkdir(parents=True, exist_ok=True)
            outp.write_text(text + "\n", encoding="utf-8")
            print(f"wrote {outp} verdict={res['verdict']}")
        else:
            print(text)
        print(f"SUMMARY: {res['verdict']}")
        return 0 if res["verdict"] == "PASS" else 1
    res = validate_report(
        root, args.run_id, args.report, md_path=args.md, facts_path=args.facts,
        obligations_paths=args.obligations, gate_paths=args.gate,
        provenance_path=args.provenance, user_decision_path=args.user_decision, db_path=args.db,
        executor_handle=args.executor_handle, executive_handle=args.executive_handle,
    )
    schema = gc.load_schema(root, "skills/swarm/tools/schema/report-validation.schema.json")
    errs: list[str] = []
    gc.validate_schema(res, schema, "report-validation", errs)
    if errs:
        res["verdict"] = "BLOCKED"
        res["checks"].append({"name": "result_schema", "status": "fail", "detail": "; ".join(errs)})
    text = json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True)
    if args.out:
        outp = _resolve_path(root, args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {outp} verdict={res['verdict']}")
    else:
        print(text)
    print(f"SUMMARY: {res['verdict']}")
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

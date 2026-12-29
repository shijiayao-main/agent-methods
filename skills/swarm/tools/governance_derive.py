#!/usr/bin/env python3
"""Governance derivation: compare or atomically refresh generated blocks."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT_DEFAULT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import governance_check as gc  # noqa: E402

BEGIN_RE = re.compile(r"<!--\s*governance:begin\s+(role|context)=([^\s>]+)\s*-->")
END_RE = re.compile(r"<!--\s*governance:end\s*-->")


def render_role_block(model: dict, role: str) -> str:
    lines = [f"<!-- governance:begin role={role} -->", f"role: {role}"]
    appts = [name for name, a in model["appointments"].items() if role in a.get("base_roles", [])]
    if appts:
        lines.append("appointments: " + ", ".join(appts))
        for name in appts:
            a = model["appointments"][name]
            lines.append(
                f"- {name}: class={a.get('class')} offline={bool(a.get('off_chain'))} "
                f"span={bool(a.get('span'))}"
            )
    rules = [
        r["id"] for r in model["rules"]
        if role in r.get("applies_to", []) or r.get("owner") == role
    ]
    if rules:
        lines.append("rules: " + ", ".join(rules[:20]))
    lines.append("<!-- governance:end -->")
    return "\n".join(lines)


def render_context_block(model: dict, skill: str) -> str:
    ctx = model["contexts"].get(skill, {})
    lines = [
        f"<!-- governance:begin context={skill} -->",
        f"context: {skill}",
        f"entry: {ctx.get('entry_skill', f'skills/{skill}/SKILL.md')}",
        f"managed_scope_version: {model.get('schema_version', '1.0')}",
        "<!-- governance:end -->",
    ]
    return "\n".join(lines)


def managed_block_targets(root: Path, model: dict) -> list[dict[str, Any]]:
    """Return the authoritative generated block expected in each managed file."""
    targets: list[dict[str, Any]] = []
    for path in sorted(root.glob(model["managed_scope"]["agents_glob"])):
        role = gc.read_frontmatter_name(path) or ""
        targets.append({
            "path": path,
            "kind": "role",
            "name": role,
            "expected": render_role_block(model, role) if role else "",
        })
    for skill in model["managed_scope"].get("portable_skills", []):
        path = root / "skills" / skill / "SKILL.md"
        if path.exists():
            targets.append({
                "path": path,
                "kind": "context",
                "name": skill,
                "expected": render_context_block(model, skill),
            })
    return targets


def inspect_generated_blocks(root: Path, model: dict) -> tuple[list[dict[str, Any]], list[str]]:
    """Inspect blocks without writing. Structural ambiguity is always fatal."""
    records: list[dict[str, Any]] = []
    structure_errors: list[str] = []
    for target in managed_block_targets(root, model):
        path: Path = target["path"]
        rel = str(path.relative_to(root))
        text = path.read_text(encoding="utf-8")
        begins = list(BEGIN_RE.finditer(text))
        ends = list(END_RE.finditer(text))
        errors: list[str] = []
        start = end = None
        if not begins:
            errors.append(f"{rel}: missing_governance_block")
        elif len(begins) != 1:
            errors.append(f"{rel}: multiple_governance_blocks ({len(begins)})")
        if len(ends) != 1:
            errors.append(f"{rel}: governance_end_marker_count ({len(ends)})")
        if len(begins) == 1 and len(ends) == 1:
            begin, stop = begins[0], ends[0]
            if stop.start() < begin.end():
                errors.append(f"{rel}: unclosed_governance_block")
            else:
                actual_kind, actual_name = begin.groups()
                if actual_kind != target["kind"] or actual_name != target["name"]:
                    errors.append(
                        f"{rel}: block_identity_mismatch "
                        f"expected={target['kind']}:{target['name']} "
                        f"actual={actual_kind}:{actual_name}"
                    )
                start, end = begin.start(), stop.end()
        if not target["expected"]:
            errors.append(f"{rel}: missing_expected_governance_block")
        actual = text[start:end] if start is not None and end is not None else None
        drift = bool(
            not errors and actual is not None and actual != target["expected"]
        )
        records.append({
            **target,
            "relative": rel,
            "text": text,
            "start": start,
            "end": end,
            "actual": actual,
            "drift": drift,
            "errors": errors,
        })
        structure_errors.extend(errors)
    return records, structure_errors


def check_generated_blocks(root: Path, model: dict) -> tuple[list[str], list[str]]:
    records, errors = inspect_generated_blocks(root, model)
    for record in records:
        if record["drift"]:
            errors.append(f"{record['relative']}: generated_governance_block_drift")
    return errors, []


def sync_generated_blocks(
    root: Path,
    model: dict,
    *,
    write: bool,
) -> tuple[list[str], list[str]]:
    """Refresh existing exact blocks; refuse every write on structural ambiguity."""
    records, structure_errors = inspect_generated_blocks(root, model)
    if structure_errors:
        return structure_errors, []
    changes = [record for record in records if record["drift"]]
    changed_paths = [record["relative"] for record in changes]
    if write and changes:
        # Prepare the complete replacement set before touching files. The block
        # boundary is the only region replaced, so all surrounding bytes remain.
        rendered = []
        for record in changes:
            text = record["text"]
            updated = text[:record["start"]] + record["expected"] + text[record["end"]:]
            rendered.append((record["path"], updated))
        for path, updated in rendered:
            path.write_text(updated, encoding="utf-8")
    return [], changed_paths


def build_pilot(root: Path, model: dict, outdir: Path) -> dict[str, Any]:
    outdir.mkdir(parents=True, exist_ok=True)
    roles = {}
    for role in model["roles"]:
        roles[role] = render_role_block(model, role)
    (outdir / "role-blocks.md").write_text(
        "\n\n".join(roles.values()) + "\n", encoding="utf-8"
    )
    template_contract = {
        "model_version": model.get("model_version"),
        "managed_scope": model["managed_scope"],
        "report_output_contract": model["report_output_contract"],
        "deployment": model["deployment"],
    }
    (outdir / "task-order-fields.json").write_text(
        json.dumps(template_contract, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (outdir / "model.snapshot.json").write_text(
        json.dumps(
            {k: v for k, v in model.items() if not k.startswith("_")},
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    return {
        "outdir": str(outdir),
        "role_blocks": len(roles),
        "files": sorted(path.name for path in outdir.iterdir()),
    }


def _show_errors(errors: list[str]) -> None:
    for error in errors:
        print(f"ERROR: {error}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="swarm governance derivation")
    ap.add_argument("--root", default=str(ROOT_DEFAULT))
    ap.add_argument("--model", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("sync")
    p.add_argument("--check", action="store_true")
    p = sub.add_parser("pilot")
    p.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    model = gc.load_model(root, args.model)
    errors, warnings = gc.validate_model(root, model)
    if args.cmd == "sync":
        # The assets digest is expected to drift until the explicit final
        # `governance_check.py digest --write` step. Structural/model errors
        # still abort synchronization before any write.
        errors = [
            error for error in errors
            if not error.startswith("deployment.assets_digest mismatch:")
        ]
    for warning in warnings:
        print(f"WARN: {warning}")

    if args.cmd in ("check", "sync"):
        if errors:
            _show_errors(errors)
            print(f"SUMMARY: {len(errors)} error(s), {len(warnings)} warning(s)")
            return 1
        if args.cmd == "check":
            errors, extra_warnings = check_generated_blocks(root, model)
            warnings.extend(extra_warnings)
            _show_errors(errors)
            print(f"SUMMARY: {len(errors)} error(s), {len(warnings)} warning(s)")
            return 1 if errors else 0

        errors, changed = sync_generated_blocks(root, model, write=not args.check)
        if errors:
            _show_errors(errors)
            print(f"SUMMARY: sync aborted, {len(errors)} error(s), 0 file(s) written")
            return 1
        if args.check:
            for path in changed:
                print(f"DRIFT: {path}")
            print(f"SUMMARY: {len(changed)} drift(s), 0 error(s)")
            return 1 if changed else 0
        for path in changed:
            print(f"UPDATED: {path}")
        print(f"SUMMARY: sync complete, {len(changed)} file(s) written")
        return 0

    if args.cmd == "pilot":
        if errors:
            _show_errors(errors)
            print("SUMMARY: pilot aborted (validation errors)")
            return 1
        outdir = Path(args.out).resolve() if args.out else (root / "out/governance-pilot")
        result = build_pilot(root, model, outdir)
        print("SUMMARY: pilot generated")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())

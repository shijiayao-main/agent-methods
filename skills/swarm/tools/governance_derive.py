#!/usr/bin/env python3
"""Minimal governance derivation: compact blocks, pilot outputs, consistency check."""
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


def render_role_block(model: dict, role: str) -> str:
    lines = [f"<!-- governance:begin role={role} -->", f"role: {role}"]
    appts = [name for name, a in model["appointments"].items() if role in a.get("base_roles", [])]
    if appts:
        lines.append("appointments: " + ", ".join(appts))
        for name in appts:
            a = model["appointments"][name]
            lines.append(f"- {name}: class={a.get('class')} offline={bool(a.get('off_chain'))} span={bool(a.get('span'))}")
    rules = [r["id"] for r in model["rules"] if role in r.get("applies_to", []) or r.get("owner") == role]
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


def check_generated_blocks(root: Path, model: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    files: list[Path] = []
    files.extend(sorted(root.glob(model["managed_scope"]["agents_glob"])))
    for s in model["managed_scope"].get("portable_skills", []):
        p = root / "skills" / s / "SKILL.md"
        if p.exists():
            files.append(p)
    begin_re = re.compile(r"<!--\s*governance:begin\b")
    end_re = re.compile(r"<!--\s*governance:end\s*-->")
    for p in files:
        txt = p.read_text(encoding="utf-8")
        b = len(begin_re.findall(txt))
        e = len(end_re.findall(txt))
        if b != e:
            errors.append(f"{p.relative_to(root)}: unclosed governance block ({b} begin, {e} end)")
        if b:
            warnings.append(f"{p.relative_to(root)}: contains {b} generated governance block(s) (stage-3 migration)")
    return errors, warnings


def build_pilot(root: Path, model: dict, outdir: Path) -> dict[str, Any]:
    outdir.mkdir(parents=True, exist_ok=True)
    roles = {}
    for role in model["roles"]:
        roles[role] = render_role_block(model, role)
    (outdir / "role-blocks.md").write_text("\n\n".join(roles.values()) + "\n", encoding="utf-8")
    template_contract = {
        "model_version": model.get("model_version"),
        "managed_scope": model["managed_scope"],
        "report_output_contract": model["report_output_contract"],
        "deployment": model["deployment"],
    }
    (outdir / "task-order-fields.json").write_text(
        json.dumps(template_contract, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (outdir / "model.snapshot.json").write_text(
        json.dumps({k: v for k, v in model.items() if not k.startswith("_")}, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return {"outdir": str(outdir), "role_blocks": len(roles), "files": sorted(x.name for x in outdir.iterdir())}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="swarm governance derivation")
    ap.add_argument("--root", default=str(ROOT_DEFAULT))
    ap.add_argument("--model", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("pilot")
    p.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    model = gc.load_model(root, args.model)
    errors, warnings = gc.validate_model(root, model)
    werrs, wwarns = check_generated_blocks(root, model)
    errors.extend(werrs)
    warnings.extend(wwarns)
    if args.cmd == "check":
        for w in warnings:
            print(f"WARN: {w}")
        for e in errors:
            print(f"ERROR: {e}")
        print(f"SUMMARY: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1 if errors else 0
    if args.cmd == "pilot":
        if errors:
            for e in errors:
                print(f"ERROR: {e}")
            print("SUMMARY: pilot aborted (validation errors)")
            return 1
        outdir = Path(args.out).resolve() if args.out else (root / "out/governance-pilot")
        res = build_pilot(root, model, outdir)
        print("SUMMARY: pilot generated")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Portable runtime self-check for the swarm governance kit."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT_DEFAULT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import governance_check as gc  # noqa: E402


def run_selftest(root: Path) -> tuple[int, int, list[str]]:
    passed = 0
    failed = 0
    details: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal passed, failed
        if ok:
            passed += 1
        else:
            failed += 1
            details.append(f"FAIL {name}: {detail}")

    model_path = root / "governance/governance.model.yaml"
    if not model_path.exists():
        model_path = root / "skills/swarm/references/governance.model.yaml"
    check("model_exists", model_path.exists(), str(model_path))
    model = None
    if model_path.exists():
        try:
            model = gc.load_model(root)
            check("model_loads", isinstance(model, dict) and bool(model.get("managed_scope")), "parse/merge failed")
        except Exception as exc:
            check("model_loads", False, str(exc))
    # schemas parse
    schema_dir = root / "skills/swarm/tools/schema"
    schema_files = sorted(schema_dir.glob("*.schema.json")) if schema_dir.exists() else []
    check("schemas_exist", len(schema_files) >= 8, f"found {len(schema_files)}")
    for sf in schema_files:
        try:
            json.loads(sf.read_text(encoding="utf-8"))
        except Exception as exc:
            check(f"schema_parse:{sf.name}", False, str(exc))
    # required assets exist (relative to root if present; portable deployment may not include repo-only model)
    if model:
        missing = [a for a in model.get("managed_scope", {}).get("required_assets", []) if not (root / a).exists()]
        # in repo the repo-local governance files exist; in a copied package some repo-specific required assets may be absent
        check("required_assets_exist", not missing, ", ".join(missing))
    # deployment is required fail-closed; migration is optional in portable packages
    errors: list[str] = []
    if model:
        dep = gc.resolve_deployment_manifest_path(root, model)
        check("deployment_manifest_exists", dep.exists(), str(dep))
        # full model validation includes deployment, migration, assets, roles and write-roots
        merrs, _ = gc.validate_model(root, model)
        errors.extend(merrs)
    check("deployment_migration_validate", not errors, "; ".join(errors[:5]))
    return passed, failed, details


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT_DEFAULT
    passed, failed, details = run_selftest(root)
    for d in details:
        print(d)
    print(f"SUMMARY: {failed} failed, {passed} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

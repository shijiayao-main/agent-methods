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
        orchestration = model.get("orchestration", {})
        contract_path = root / orchestration.get("contract", "")
        contract_text = contract_path.read_text(encoding="utf-8") if contract_path.is_file() else ""
        check(
            "agent_owned_loop",
            orchestration.get("owner_principle") == "agent_owned_closed_loop"
            and orchestration.get("management_owner") == "swarm-executive"
            and "## Manager-owned dispatch is mandatory" in contract_text
            and "## Stable appointments and reuse-first dispatch" in contract_text,
            "manager-owned fail-closed or stable-appointment contract missing",
        )
        host_path = root / model.get("host_capabilities", {}).get("manifest", "")
        try:
            host_manifest = json.loads(host_path.read_text(encoding="utf-8"))
            leaked = [
                name for name, host in host_manifest.get("hosts", {}).items()
                if "runtime_probe" in host
            ]
            check(
                "portable_capability_manifest",
                host_manifest.get("runtime_probe_policy")
                == "manager_dispatch_required_no_main_relay"
                and not leaked,
                f"runtime observations leaked for {leaked}",
            )
        except Exception as exc:
            check("portable_capability_manifest", False, str(exc))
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

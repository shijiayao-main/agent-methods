#!/usr/bin/env python3
"""Portable governance validator for the swarm family.

Subcommands:
  validate   Validate model, schemas, artifacts, deployment, migration, rules.
  resolve    Validate capabilities.json and compute effective tools / hard failures.
  digest     Compute required_assets digest; --write updates governance/deployment.yaml.
  inventory  Generate migration legacy parent-role baseline; --write updates migration.yaml.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
    from jsonschema import Draft7Validator
except Exception as exc:  # pragma: no cover
    print(f"governance_check: missing dependency: {exc}", file=sys.stderr)
    sys.exit(2)

REQUIRED_MODEL_SECTIONS = [
    "schema_version", "managed_scope", "authority", "contexts", "roles",
    "orchestration", "host_capabilities", "appointments", "edges", "artifacts",
    "obligations", "capabilities", "tooling", "policy", "constraints",
    "semantic_contracts", "gate_results", "ledger",
    "deployment", "report_output_contract", "migration", "rules",
]
PARENT_ROLE_RE = re.compile(r"\b(orchestrator|swarm-executive|swarm-director|swarm-lead)\b")
MANAGEMENT_ROLES = ["orchestrator", "swarm-executive", "swarm-director", "swarm-lead"]
SPECIAL_ROLES = {"main-conversation", "worker", "gate-worker", "off-chain-service", "manager-or-relay", "summoner"}


def repo_root_from_script() -> Path:
    return Path(__file__).resolve().parents[3]


def deep_merge(base: dict, overlay: dict) -> dict:
    out = dict(base)
    for k, v in overlay.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_model(root: Path, model_path: str | None = None) -> dict:
    path = root / (model_path or "governance/governance.model.yaml")
    repo_overlay_exists = path.exists() and model_path is None
    if not path.exists():
        path = root / "skills/swarm/references/governance.model.yaml"
    data = load_yaml(path)
    ref = data.get("model_ref")
    if ref:
        base_path = root / ref
        base = load_yaml(base_path)
        data = deep_merge(base, {k: v for k, v in data.items() if k != "model_ref"})
        data["_model_ref_loaded"] = str(base_path.relative_to(root))
    data["_source_path"] = str(path.relative_to(root))
    data["_repo_overlay"] = bool(repo_overlay_exists)
    return data


def resolve_deployment_manifest_path(root: Path, model: dict) -> Path:
    primary = root / model["deployment"]["manifest_path"]
    if primary.exists():
        return primary
    alt = root / "skills/swarm/references/deployment.yaml"
    if alt.exists():
        return alt
    return primary


def load_schema(root: Path, rel: str) -> dict:
    p = root / rel
    if not p.exists():
        # portable override fallback
        alt = root / "skills/swarm/tools/schema" / Path(rel).name
        if alt.exists():
            p = alt
        else:
            raise FileNotFoundError(f"schema not found: {rel}")
    return json.loads(p.read_text(encoding="utf-8"))


def validate_schema(instance: Any, schema: dict, label: str, errors: list[str]) -> None:
    v = Draft7Validator(schema)
    for err in sorted(v.iter_errors(instance), key=lambda e: list(e.path)):
        loc = ".".join(str(x) for x in err.path) or "<root>"
        errors.append(f"{label}: schema error at {loc}: {err.message}")


def read_frontmatter_name(path: Path) -> str | None:
    try:
        txt = path.read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.match(r"^---\n(.*?)\n---", txt, re.S)
    if not m:
        return None
    nm = re.search(r"^name:\s*(.+)$", m.group(1), re.M)
    return nm.group(1).strip() if nm else None


def path_pattern_to_regex(pattern: str) -> re.Pattern:
    parts = re.split(r"(<[^>]+>)", pattern)
    out = ""
    for part in parts:
        if part.startswith("<") and part.endswith(">"):
            out += r"[^/]+"
        else:
            out += re.escape(part)
    return re.compile("^" + out + "$")


def path_allowed(path: str, roots: list[str]) -> bool:
    """Match a concrete or template path against appointment write roots.

    Placeholders (<name>) match exactly one path segment; a trailing '/' root
    matches the directory itself and everything beneath it.
    """
    for root in roots or []:
        if not root or root == "<doc-apply-order-paths>":
            continue
        parts = re.split(r"(<[^>]+>)", root)
        pat = "".join(r"[^/]+" if (p.startswith("<") and p.endswith(">")) else re.escape(p) for p in parts)
        if root.endswith("/"):
            pat += ".*"
        if re.match("^" + pat + "$", path):
            return True
    return False


def compute_assets_digest(root: Path, model: dict) -> str:
    mapping: dict[str, str] = {}
    required = model.get("managed_scope", {}).get("required_assets", [])
    for rel in required:
        p = root / rel
        if not p.exists():
            continue
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc":
                    mapping[str(f.relative_to(root))] = hashlib.sha256(f.read_bytes()).hexdigest()
        else:
            mapping[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    canon = json.dumps(mapping, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def normalize_line(line: str) -> str:
    return " ".join(line.strip().split())


def normalize_anchor_text(anchor: str) -> str:
    return "\n".join(normalize_line(x) for x in anchor.splitlines())


def anchor_sha256(anchor_text: str) -> str:
    return hashlib.sha256(normalize_anchor_text(anchor_text).encode("utf-8")).hexdigest()


def count_anchor_matches(file_lines: list[str], anchor_text: str) -> list[int]:
    lines = [normalize_line(x) for x in file_lines]
    anchor_lines = normalize_anchor_text(anchor_text).split("\n")
    k = len(anchor_lines)
    if k == 0 or not any(anchor_lines):
        return []
    starts: list[int] = []
    i = 0
    while i + k <= len(lines):
        if lines[i:i + k] == anchor_lines:
            starts.append(i)
            i += k  # non-overlapping left-to-right
        else:
            i += 1
    return starts


def validate_deployment_manifest(root: Path, model: dict, manifest_path: Path, errors: list[str], warnings: list[str]) -> dict:
    result = {"effective_signable": {}, "overall_signable": False}
    if not manifest_path.exists():
        errors.append(f"deployment manifest missing: {manifest_path}")
        return result
    try:
        manifest = load_yaml(manifest_path)
    except Exception as exc:
        errors.append(f"deployment manifest parse error: {exc}")
        return result
    schema = load_schema(root, model["deployment"]["schema"])
    validate_schema(manifest, schema, "deployment", errors)
    if any(e.startswith("deployment: schema error") for e in errors):
        return result
    # digest
    try:
        expected_digest = compute_assets_digest(root, model)
        if manifest.get("assets_digest") != expected_digest:
            errors.append(f"deployment.assets_digest mismatch: manifest={manifest.get('assets_digest')} computed={expected_digest}")
    except Exception as exc:
        errors.append(f"deployment digest calculation failed: {exc}")
    contexts = manifest["contexts"]
    caps = manifest["context_capabilities"]
    top = manifest["signable"]
    all_ctx_true = all(contexts[c]["signable"] for c in ("swarm", "xqc-swarm", "expert-team"))
    any_ctx_true = any(contexts[c]["signable"] for c in ("swarm", "xqc-swarm", "expert-team"))
    if top and not all_ctx_true:
        errors.append("deployment: top-level signable=true but at least one context signable=false")
    if not top and all_ctx_true:
        errors.append("deployment: top-level signable=false while all contexts signable=true (declaration conflict)")
    effective: dict[str, bool] = {}
    for ctx in ("swarm", "xqc-swarm", "expert-team"):
        c = caps[ctx]
        declared = bool(contexts[ctx]["signable"])
        if not c["mode_one"] and not c["mode_two"]:
            effective[ctx] = False
            if declared:
                errors.append(f"deployment: signable context {ctx} has mode_one=false and mode_two=false")
            else:
                warnings.append(f"deployment: context {ctx} is non-signable and declares no runnable mode")
            continue
        reqs: list[str] = []
        if c["mode_one"]:
            reqs.extend(model["deployment"]["contexts"][ctx]["requirements"]["mode_one"])
        if c["mode_two"]:
            reqs.extend(model["deployment"]["contexts"][ctx]["requirements"]["mode_two"])
        missing = [r for r in dict.fromkeys(reqs) if not c.get(r, False)]
        if missing:
            if declared:
                errors.append(f"deployment: context {ctx} capabilities missing for declared modes: {missing}")
            else:
                warnings.append(f"deployment: non-signable context {ctx} lacks capabilities {missing}")
            effective[ctx] = False
        else:
            effective[ctx] = declared
    if top and not all(effective.get(c, False) for c in effective):
        errors.append("deployment: top-level signable=true requires all contexts effective-signable")
    result["effective_signable"] = effective
    result["overall_signable"] = bool(top and all(effective.get(c, False) for c in ("swarm", "xqc-swarm", "expert-team")))
    if not top and any_ctx_true:
        warnings.append("deployment: mixed degraded deployment (top-level non-signable; some contexts signable)")
    return result


def _frontmatter_indices(lines: list[str]) -> set[int]:
    if not lines or lines[0].strip() != "---":
        return set()
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return set(range(1, i))
    return set()


def _managed_files(root: Path, model: dict) -> list[Path]:
    files = sorted(root.glob(model["managed_scope"]["agents_glob"]))
    for s in model["managed_scope"].get("portable_skills", []):
        p = root / "skills" / s / "SKILL.md"
        if p.exists():
            files.append(p)
    return files


def find_protected_parent_refs(root: Path, model: dict) -> list[dict]:
    """G3 zero-tolerance surfaces: description and identity lines in managed files."""
    out = []
    for p in _managed_files(root, model):
        lines = p.read_text(encoding="utf-8").splitlines()
        fm = _frontmatter_indices(lines)
        for i, line in enumerate(lines):
            stripped = line.lstrip()
            is_desc = i in fm and stripped.startswith("description:")
            is_identity = stripped.startswith("- **Identity**:")
            if (is_desc or is_identity) and PARENT_ROLE_RE.search(line):
                out.append({"file": str(p.relative_to(root)), "line": i + 1,
                            "kind": "description" if is_desc else "identity", "text": line})
    return out


PARENT_ROLE_MAP = {
    "orchestrator": set(),
    "swarm-executive": set(),
    "swarm-director": {"swarm-executive"},
    "swarm-lead": {"swarm-executive", "swarm-director"},
    "user-writer": {"swarm-executive"},
}


def parent_roles_for_file(file_rel: str) -> set[str]:
    """Return ancestor management roles that a managed agent file must not hardcode.

    Context skills define the role hierarchy and dispatch vocabulary, so their body
    is not role-parent hardcoding; their frontmatter description remains protected.
    Worker roles inherit all management roles as potential ancestors.
    """
    if not file_rel.startswith("agents/") or not file_rel.endswith(".md"):
        return set()
    role = Path(file_rel).stem
    if role in PARENT_ROLE_MAP:
        return set(PARENT_ROLE_MAP[role])
    return {"orchestrator", "swarm-executive", "swarm-director", "swarm-lead"}


def _parent_role_regex(roles: set[str]) -> re.Pattern | None:
    if not roles:
        return None
    return re.compile(r"\b(" + "|".join(sorted(re.escape(r) for r in roles)) + r")\b")


def scan_parent_refs(root: Path, model: dict) -> list[dict]:
    out = []
    for p in _managed_files(root, model):
        rel = str(p.relative_to(root))
        role_re = _parent_role_regex(parent_roles_for_file(rel))
        if role_re is None:
            continue
        lines = p.read_text(encoding="utf-8").splitlines()
        fm = _frontmatter_indices(lines)
        for i, line in enumerate(lines):
            if i in fm and line.strip().startswith("name:"):
                continue
            if role_re.search(line):
                out.append({"file": rel, "line": i + 1, "text": line})
    return out


def build_migration_inventory(root: Path, model: dict) -> dict:
    files_map = {}
    for p in sorted(root.glob(model["managed_scope"]["agents_glob"])):
        files_map[str(p.relative_to(root))] = {"status": "pending", "owner": "governance-maintainer"}
    for s in model["managed_scope"].get("portable_skills", []):
        p = root / "skills" / s / "SKILL.md"
        if p.exists():
            files_map[str(p.relative_to(root))] = {"status": "pending", "owner": "governance-maintainer"}
    entries = []
    for p in sorted(root.glob(model["managed_scope"]["agents_glob"])):
        entries.extend(_inventory_for_file(root, p, model))
    for s in model["managed_scope"].get("portable_skills", []):
        p = root / "skills" / s / "SKILL.md"
        if p.exists():
            entries.extend(_inventory_for_file(root, p, model))
    return {"current_stage": model.get("migration", {}).get("current_stage", 1), "files": files_map, "legacy_parent_refs": entries}


def _inventory_for_file(root: Path, p: Path, model: dict) -> list[dict]:
    lines = p.read_text(encoding="utf-8").splitlines()
    rel = str(p.relative_to(root))
    role_re = _parent_role_regex(parent_roles_for_file(rel))
    if role_re is None:
        return []
    owner = read_frontmatter_name(p) or "skill"
    out = []
    for i, line in enumerate(lines):
        if not role_re.search(line):
            continue
        # choose smallest window around line with a unique normalized match
        chosen = None
        for radius in range(0, 4):
            lo = max(0, i - radius)
            hi = min(len(lines), i + radius + 1)
            block = "\n".join(normalize_line(x) for x in lines[lo:hi])
            if count_anchor_matches(lines, block):
                # need exactly one match position at lo and no other occurrences
                starts = count_anchor_matches(lines, block)
                if len(starts) == 1:
                    chosen = block
                    break
        if chosen is None:
            chosen = normalize_line(line)
        out.append({
            "file": rel,
            "anchor_text": chosen,
            "anchor_sha256": anchor_sha256(chosen),
            "owner_role": owner,
            "migration_trigger": "stage-3 file generated-block migration",
            "due_stage": 3,
            "classification": "normative",
            "status": "active",
            "source_line_hint": i + 1,
        })
    return out


def validate_migration(root: Path, model: dict, errors: list[str], warnings: list[str]) -> None:
    manifest_path = root / model["migration"]["manifest_path"]
    if not manifest_path.exists():
        if model.get("_repo_overlay"):
            errors.append(f"migration manifest missing: {manifest_path}")
        else:
            warnings.append("migration: portable deployment has no migration manifest (skipped)")
        return
    try:
        migration = load_yaml(manifest_path)
    except Exception as exc:
        errors.append(f"migration parse error: {exc}")
        return
    schema = load_schema(root, model["migration"]["schema"])
    validate_schema(migration, schema, "migration", errors)
    if any(e.startswith("migration: schema error") for e in errors):
        return
    current_stage = migration["current_stage"]
    files_meta = migration["files"]
    entries = migration["legacy_parent_refs"]
    seen_spans: dict[tuple[str, int, int], str] = {}
    covered_lines: dict[str, set[int]] = {}
    for idx, e in enumerate(entries):
        eid = f"migration.legacy_parent_refs[{idx}]"
        file_rel = e["file"]
        fpath = root / file_rel
        line_count = 0
        lines: list[str] = []
        if fpath.exists():
            lines = fpath.read_text(encoding="utf-8").splitlines()
            line_count = len(lines)
        if e["status"] == "active":
            if e.get("source_line_hint") is not None and (not isinstance(e.get("source_line_hint"), int) or e["source_line_hint"] < 1 or e["source_line_hint"] > line_count):
                errors.append(f"{eid}: source_line_hint out of range")
            if not fpath.exists():
                errors.append(f"{eid}: active allowlist file missing: {file_rel}")
                continue
            recomputed = anchor_sha256(e["anchor_text"])
            if recomputed != e["anchor_sha256"]:
                errors.append(f"{eid}: anchor_sha256 mismatch")
            if current_stage > e["due_stage"]:
                errors.append(f"{eid}: active entry past due_stage {e['due_stage']} at current_stage {current_stage}")
            if files_meta.get(file_rel, {}).get("status") == "complete":
                errors.append(f"{eid}: active legacy ref in a complete-migration file: {file_rel}")
            starts = count_anchor_matches(lines, e["anchor_text"])
            if len(starts) != 1:
                errors.append(f"{eid}: active anchor must match exactly once, matched {len(starts)}")
            elif starts:
                span_len = len(normalize_anchor_text(e["anchor_text"]).split("\n"))
                span_key = (file_rel, starts[0], span_len)
                if span_key in seen_spans:
                    errors.append(f"{eid}: overlaps allowlist entry {seen_spans[span_key]}")
                else:
                    seen_spans[span_key] = eid
                    covered_lines.setdefault(file_rel, set()).update(
                        range(starts[0] + 1, starts[0] + 1 + span_len)
                    )
        else:
            if not isinstance(e.get("retired_stage"), int):
                errors.append(f"{eid}: retired entry requires retired_stage")
            if fpath.exists():
                starts = count_anchor_matches(lines, e["anchor_text"])
                if len(starts) != 0:
                    errors.append(f"{eid}: retired anchor still matches {len(starts)} time(s)")
                else:
                    span_text = normalize_anchor_text(e["anchor_text"])
                    if not span_text:
                        errors.append(f"{eid}: empty anchor_text")
    # G3 body checks: body refs stay allowlisted until a file is migrated to a generated block.
    refs = scan_parent_refs(root, model)
    if current_stage >= 3:
        protected_keys = {(p["file"], p["line"]) for p in find_protected_parent_refs(root, model)}
        for r in refs:
            key = (r["file"], r["line"])
            if key in protected_keys:
                continue
            if r["line"] not in covered_lines.get(r["file"], set()):
                errors.append(f"G3: {r['file']}:{r['line']} unregistered parent-role reference in body")
    elif refs:
        warnings.append(f"migration: {len(refs)} parent-role references still present in managed files (stage 3 cleanup pending)")
    # coverage of managed files
    expected_files = set(migration["files"].keys())
    for p in root.glob(model["managed_scope"]["agents_glob"]):
        rel = str(p.relative_to(root))
        if rel not in expected_files:
            errors.append(f"migration.files missing managed agent: {rel}")
    for s in model["managed_scope"].get("portable_skills", []):
        rel = f"skills/{s}/SKILL.md"
        if (root / rel).exists() and rel not in expected_files:
            errors.append(f"migration.files missing managed skill: {rel}")


def validate_semantic_contracts(model: dict) -> list[str]:
    """Validate the typed contract declaratively mirrored for generation."""
    errors: list[str] = []
    sc = model.get("semantic_contracts")
    if not isinstance(sc, dict):
        return ["semantic_contracts: must be an object"]

    expected_direction = {
        "lead_producing_directions": 1,
        "director_min_directions": 2,
        "defect_code": "topology_order_defect",
        "director_role": "swarm-director",
        "lead_role": "swarm-lead",
        "single_child_management_layer_forbidden": True,
        "shared_output_or_evidence_destination_does_not_couple": True,
    }
    actual_direction = sc.get("direction_ownership")
    if not isinstance(actual_direction, dict):
        errors.append("semantic_contracts.direction_ownership: must be an object")
    else:
        for key, expected in expected_direction.items():
            if actual_direction.get(key) != expected:
                errors.append(
                    f"semantic_contracts.direction_ownership.{key}: expected {expected!r}"
                )

    expected_off_chain = {
        "roles": ["user-writer", "arbiter"],
        "primary_management_allowed": False,
        "span": False,
        "primary_edge_kinds": ["reporting"],
        "service_id_pattern": r"^(user-writer|arbiter)#[0-9]+$",
    }
    actual_off_chain = sc.get("off_chain")
    if not isinstance(actual_off_chain, dict):
        errors.append("semantic_contracts.off_chain: must be an object")
    else:
        for key, expected in expected_off_chain.items():
            if actual_off_chain.get(key) != expected:
                errors.append(f"semantic_contracts.off_chain.{key}: expected {expected!r}")

    expected_handle = {
        "input_to_script": {"zh": "han", "en": "latin"},
        "zh_requires_han": True,
        "zh_forbids_ascii_letters": True,
        "en_requires_latin": True,
        "exempt_roles": ["user-writer", "arbiter"],
    }
    actual_handle = sc.get("handle_orthography")
    if not isinstance(actual_handle, dict):
        errors.append("semantic_contracts.handle_orthography: must be an object")
    else:
        for key, expected in expected_handle.items():
            if actual_handle.get(key) != expected:
                errors.append(f"semantic_contracts.handle_orthography.{key}: expected {expected!r}")

    actual_axes = sc.get("outcome_axes")
    if not isinstance(actual_axes, dict):
        errors.append("semantic_contracts.outcome_axes: must be an object")
    else:
        if actual_axes.get("legacy_coarse_status_authoritative") is not False:
            errors.append(
                "semantic_contracts.outcome_axes.legacy_coarse_status_authoritative must be false"
            )
        for key in ("execution_state", "review_state", "product_test_state"):
            value = actual_axes.get(key)
            if not isinstance(value, list) or not value or len(value) != len(set(value)):
                errors.append(f"semantic_contracts.outcome_axes.{key}: must be unique nonempty list")

    actual_telemetry = sc.get("telemetry")
    if not isinstance(actual_telemetry, dict):
        errors.append("semantic_contracts.telemetry: must be an object")
    else:
        if actual_telemetry.get("zero_denominator") != "json_null_with_reason":
            errors.append("semantic_contracts.telemetry.zero_denominator: expected json_null_with_reason")
        if actual_telemetry.get("logical_appointment_count") != "management_nodes":
            errors.append("semantic_contracts.telemetry.logical_appointment_count: expected management_nodes")
        if actual_telemetry.get("transport_session_count") != "transport_sessions":
            errors.append("semantic_contracts.telemetry.transport_session_count: expected transport_sessions")

    return errors


def validate_semantic_contract_parity(root: Path, model: dict) -> list[str]:
    """Lazy-import D1 production constants so governance cannot silently drift."""
    errors: list[str] = []
    sc = model.get("semantic_contracts")
    if not isinstance(sc, dict):
        return ["semantic_contract_parity: semantic_contracts missing"]
    try:
        # report_validate imports this module at load time. Importing it lazily
        # after governance_check initializes avoids a circular import.
        import report_validate as rv
    except Exception as exc:
        return [f"semantic_contract_parity: cannot import report_validate: {exc}"]

    axes = sc.get("outcome_axes") if isinstance(sc.get("outcome_axes"), dict) else {}
    expected_sets = {
        "execution_state": getattr(rv, "EXECUTION_STATES", set()),
        "review_state": getattr(rv, "REVIEW_STATES", set()),
        "product_test_state": getattr(rv, "PRODUCT_TEST_STATES", set()),
    }
    for key, expected in expected_sets.items():
        actual = set(axes.get(key) or [])
        if actual != set(expected):
            errors.append(
                f"semantic_contract_parity: outcome_axes.{key} differs from report_validate"
            )

    actual_off_chain = set(
        ((sc.get("off_chain") or {}).get("roles") or [])
        if isinstance(sc.get("off_chain"), dict) else []
    )
    if actual_off_chain != set(getattr(rv, "OFF_CHAIN_ROLES", set())):
        errors.append("semantic_contract_parity: off_chain.roles differs from report_validate")

    actual_formulas = (
        (sc.get("telemetry") or {}).get("formulas")
        if isinstance(sc.get("telemetry"), dict) else None
    )
    if actual_formulas != getattr(rv, "TELEMETRY_FORMULAS", {}):
        errors.append("semantic_contract_parity: telemetry.formulas differs from report_validate")

    try:
        schema = load_schema(root, "skills/swarm/tools/schema/report-data.schema.json")
        pattern = schema["properties"]["service_lane"]["items"]["properties"]["service_id"]["pattern"]
    except Exception as exc:
        errors.append(f"semantic_contract_parity: cannot read report-data service pattern: {exc}")
        pattern = None
    actual_pattern = (
        (sc.get("off_chain") or {}).get("service_id_pattern")
        if isinstance(sc.get("off_chain"), dict) else None
    )
    if pattern is not None and actual_pattern != pattern:
        errors.append(
            "semantic_contract_parity: off_chain.service_id_pattern differs from report-data schema"
        )
    return errors


def validate_handle(
    instance: str,
    role: str,
    input_language: str,
    model: dict,
) -> list[str]:
    """Enforce the model's input-language to nickname-script policy."""
    sc = model.get("semantic_contracts") or {}
    exempt = set(((sc.get("handle_orthography") or {}).get("exempt_roles") or []))
    if role in exempt:
        return []
    errors: list[str] = []
    prefix = f"{role}-"
    if not isinstance(instance, str) or not instance.startswith(prefix) or len(instance) <= len(prefix):
        return [
            f"handle_script_violation: {instance!r} must use registered role prefix {prefix!r}"
        ]
    nickname = instance[len(prefix):]
    if input_language == "zh":
        has_han = bool(re.search(r"[\u3400-\u4dbf\u4e00-\u9fff]", nickname))
        has_ascii_letters = bool(re.search(r"[A-Za-z]", nickname))
        if not has_han:
            errors.append(
                f"handle_script_violation: Chinese handle {instance!r} requires a Han-character nickname"
            )
        if has_ascii_letters:
            errors.append(
                f"handle_script_violation: Chinese handle {instance!r} contains Latin nickname characters"
            )
    elif input_language == "en":
        has_latin = bool(re.search(r"[A-Za-z]", nickname))
        has_han = bool(re.search(r"[\u3400-\u4dbf\u4e00-\u9fff]", nickname))
        if not has_latin or has_han:
            errors.append(
                f"handle_script_violation: English handle {instance!r} requires a Latin nickname"
            )
    return errors


def validate_direction_order(order: Any) -> list[str]:
    """Validate one producing order before any lead is allowed to delegate."""
    errors: list[str] = []
    if not isinstance(order, dict):
        return ["direction_order_schema: order must be an object"]
    order_id = order.get("order_id")
    if not isinstance(order_id, str) or not order_id.strip():
        errors.append("direction_order_schema: order_id must be a nonempty string")
    role = order.get("assignee_role")
    if role not in ("swarm-lead", "swarm-director"):
        errors.append("direction_order_schema: assignee_role must be swarm-lead or swarm-director")
    handle = order.get("assignee_handle")
    if not isinstance(handle, str) or not handle.strip():
        errors.append("direction_order_schema: assignee_handle must be a nonempty string")
    directions = order.get("direction_ids")
    if not isinstance(directions, list) or any(
        not isinstance(item, str) or not item.strip() for item in directions
    ):
        errors.append("direction_order_schema: direction_ids must be a list of nonempty strings")
        directions = []
    delegations = order.get("delegations")
    if not isinstance(delegations, list):
        errors.append("direction_order_schema: delegations must be a list")
        delegations = []
    if errors:
        return errors

    if len(directions) != len(set(directions)):
        errors.append("duplicate_direction_id: direction_ids contains duplicates")

    if role == "swarm-lead":
        if len(directions) != 1:
            errors.append(
                "topology_order_defect: a producing swarm-lead must own exactly one direction"
            )
        if delegations:
            errors.append(
                "topology_order_defect: a producing swarm-lead cannot delegate producing directions"
            )
        return errors

    if len(set(directions)) < 2:
        errors.append(
            "topology_order_defect: a producing swarm-director requires at least two distinct directions"
        )
    if len(delegations) == 1:
        errors.append("single_child_management_layer: director fanout cannot contain one delegation")

    seen_handles: set[str] = set()
    delegated_directions: list[str] = []
    for index, delegation in enumerate(delegations):
        if not isinstance(delegation, dict):
            errors.append(f"direction_order_schema: delegations[{index}] must be an object")
            continue
        child_role = delegation.get("role")
        child_handle = delegation.get("handle")
        child_directions = delegation.get("direction_ids")
        if child_role != "swarm-lead":
            errors.append(
                f"topology_order_defect: delegations[{index}].role must be swarm-lead"
            )
        if not isinstance(child_handle, str) or not child_handle.strip():
            errors.append(
                f"direction_order_schema: delegations[{index}].handle must be a nonempty string"
            )
            child_handle = ""
        if not isinstance(child_directions, list) or any(
            not isinstance(item, str) or not item.strip() for item in child_directions
        ):
            errors.append(
                f"direction_order_schema: delegations[{index}].direction_ids must be a string list"
            )
            child_directions = []
        if child_handle:
            if child_handle == handle:
                errors.append(
                    "duplicate_lead_handle: a delegated lead handle must differ from the director handle"
                )
            if child_handle in seen_handles:
                errors.append(
                    f"duplicate_lead_handle: delegated lead handle {child_handle!r} is repeated"
                )
            seen_handles.add(child_handle)
        if len(child_directions) != 1:
            errors.append(
                "topology_order_defect: each delegated swarm-lead must own exactly one direction"
            )
        delegated_directions.extend(child_directions)

    expected = set(directions)
    delegated_counts = {direction: delegated_directions.count(direction) for direction in set(delegated_directions)}
    if len(delegations) != len(expected) or set(delegated_directions) != expected or any(
        delegated_counts.get(direction) != 1 for direction in expected
    ):
        errors.append(
            "topology_order_defect: director directions and child-lead direction_ids must map one-to-one"
        )
    return list(dict.fromkeys(errors))


def validate_model(root: Path, model: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    for sec in REQUIRED_MODEL_SECTIONS:
        if sec not in model:
            errors.append(f"model: missing section {sec}")
    if errors:
        return errors, warnings
    if model.get("schema_version") != "1.0":
        errors.append("model: schema_version must be '1.0'")
    errors.extend(validate_semantic_contracts(model))
    errors.extend(validate_semantic_contract_parity(root, model))

    # managed_scope
    scope = model["managed_scope"]
    for s in scope.get("portable_skills", []):
        if not (root / "skills" / s / "SKILL.md").exists():
            errors.append(f"managed_scope: missing portable skill skills/{s}/SKILL.md")
    for s in scope.get("referenced_skills", []):
        if not (root / "skills" / s / "SKILL.md").exists():
            errors.append(f"managed_scope: missing referenced skill skills/{s}/SKILL.md")
    for asset in scope.get("required_assets", []):
        if not (root / asset).exists():
            errors.append(f"managed_scope: missing required asset {asset}")
    agent_files = sorted(root.glob(scope["agents_glob"]))
    agent_names = {read_frontmatter_name(p) for p in agent_files}
    role_names = set(model["roles"].keys())
    if agent_names != role_names:
        errors.append(f"roles mismatch agents: missing_roles={sorted(agent_names - role_names)} extra_roles={sorted(role_names - agent_names)}")
    total_skills = len(list(root.glob("skills/*/SKILL.md")))
    cp = scope.get("count_policy")
    if cp and cp.get("total_skills") != total_skills:
        warnings.append(f"managed_scope.count_policy.total_skills={cp.get('total_skills')} but disk has {total_skills} SKILL.md")
    if cp and cp.get("managed_skills") != len(scope.get("portable_skills", [])):
        errors.append("managed_scope.count_policy.managed_skills mismatch portable_skills")

    # contexts
    for ctx, c in model["contexts"].items():
        if not (root / c["entry_skill"]).exists():
            errors.append(f"contexts.{ctx}: missing entry skill {c['entry_skill']}")
        if c.get("design_owner") not in role_names:
            errors.append(f"contexts.{ctx}: unknown design_owner {c.get('design_owner')}")
        for r in c.get("manager_chain", []):
            if r not in role_names:
                errors.append(f"contexts.{ctx}: unknown manager role {r}")

    # authority / policy
    protected = set(model["authority"]["protected_constants"])
    if protected & set(model["policy"].get("tunable", [])):
        errors.append("policy: tunable overlaps protected constants")
    if model["policy"].get("numeric_breakers_allowed") is not False:
        errors.append("policy: numeric_breakers_allowed must be false")
    if model["policy"].get("structure_gate") != "single":
        errors.append("policy: structure_gate must be single")
    if model["policy"].get("overlay_defaults_win") is not False:
        errors.append("policy: overlay_defaults_win must be false")
    if set(model["policy"].get("protected", [])) != protected:
        errors.append("policy.protected must match authority.protected_constants")

    # Agent-owned orchestration: host primitives may execute and enforce, but
    # they cannot take ownership of the management loop.
    orch = model.get("orchestration", {})
    if orch.get("owner_principle") != "agent_owned_closed_loop":
        errors.append("orchestration.owner_principle must be agent_owned_closed_loop")
    if orch.get("management_owner") != "swarm-executive":
        errors.append("orchestration.management_owner must remain swarm-executive")
    if orch.get("host_role") != "execution_and_enforcement_only":
        errors.append("orchestration.host_role must remain execution_and_enforcement_only")
    required_loop = {
        "goal_interpretation", "charter_authoring", "topology_selection",
        "scheduling", "acceptance", "rework_ruling", "escalation", "final_reporting",
    }
    if not required_loop.issubset(set(orch.get("protected_loop", []))):
        errors.append("orchestration.protected_loop is missing management responsibilities")
    contract = root / orch.get("contract", "")
    if not contract.is_file():
        errors.append(f"orchestration.contract missing: {orch.get('contract')}")
    required_topologies = {
        "lead-direct", "director-fanout", "mixed-portfolio",
        "probe-then-build", "independent-acceptance",
    }
    if not required_topologies.issubset(set(orch.get("topologies", {}))):
        errors.append("orchestration.topologies is missing a required topology")

    host_cfg = model.get("host_capabilities", {})
    host_path = root / host_cfg.get("manifest", "")
    host_schema_path = root / host_cfg.get("schema", "")
    if not host_path.is_file():
        errors.append(f"host_capabilities.manifest missing: {host_cfg.get('manifest')}")
    elif not host_schema_path.is_file():
        errors.append(f"host_capabilities.schema missing: {host_cfg.get('schema')}")
    else:
        try:
            host_schema = json.loads(host_schema_path.read_text(encoding="utf-8"))
            host_manifest = json.loads(host_path.read_text(encoding="utf-8"))
            validate_schema(host_manifest, host_schema, "host-capabilities", errors)
        except Exception as exc:
            errors.append(f"host_capabilities parse error: {exc}")

    # appointments
    for name, appt in model["appointments"].items():
        base_roles = appt.get("base_roles", [])
        for br in base_roles:
            if br not in role_names and br not in SPECIAL_ROLES:
                errors.append(f"appointments.{name}: unknown base_role {br}")
        for cap in appt.get("required_capabilities", []):
            if cap not in model["capabilities"]["names"]:
                errors.append(f"appointments.{name}: unknown required_capability {cap}")
        if appt.get("off_chain") and appt.get("span"):
            errors.append(f"appointments.{name}: off_chain appointment cannot have span")
        roots = appt.get("write_roots", [])
        if not roots:
            errors.append(f"appointments.{name}: write_roots must be non-empty")
        if name == "orchestrator":
            if not any("governance/capabilities" in r for r in roots):
                errors.append("appointments.orchestrator: missing restricted governance capabilities write root")
            if not appt.get("required_governance_write"):
                errors.append("appointments.orchestrator: required_governance_write must be true")
        if appt.get("class") == "off-chain-service" and not appt.get("off_chain"):
            errors.append(f"appointments.{name}: off-chain-service must set off_chain=true")

    # edges
    edge_ids: set[str] = set()
    valid_writer_names = set(model["appointments"].keys()) | role_names | SPECIAL_ROLES
    for e in model["edges"]:
        eid = e.get("id", "")
        if not eid or eid in edge_ids:
            errors.append(f"edges: missing/duplicate id {eid}")
        edge_ids.add(eid)
        if e.get("appointment") not in model["appointments"] and e.get("appointment") != "off-chain-service":
            errors.append(f"edges.{eid}: unknown appointment {e.get('appointment')}")
        for ctx in e.get("contexts", []):
            if ctx not in model["contexts"]:
                errors.append(f"edges.{eid}: unknown context {ctx}")
        cw = e.get("capabilities_writer", {})
        for mode in ("mode_one", "mode_two"):
            if mode not in cw:
                errors.append(f"edges.{eid}: capabilities_writer missing {mode}")
            elif cw[mode] not in valid_writer_names:
                errors.append(f"edges.{eid}: unknown capabilities_writer {mode}={cw[mode]}")
        if cw.get("mode_two") != "relay-transport":
            errors.append(f"edges.{eid}: mode_two capabilities_writer must be relay-transport")
        if cw.get("mode_one") and cw.get("mode_one") == e.get("dispatched"):
            errors.append(f"edges.{eid}: dispatched instance cannot write its own capabilities")
        if e.get("appointment") in ("producing-worker", "gate-worker", "off-chain-service") and e.get("dispatched") not in valid_writer_names:
            errors.append(f"edges.{eid}: unknown dispatched {e.get('dispatched')}")

    # artifacts
    for cls, art in model["artifacts"].items():
        if art.get("audience") not in ("process", "user"):
            errors.append(f"artifacts.{cls}: invalid audience {art.get('audience')}")
        if not art.get("path"):
            errors.append(f"artifacts.{cls}: missing path")
        writers: set[str] = set()
        if art.get("writers"):
            writers.update(art["writers"])
        for k in ("primary_writer", "fallback_writer", "exclusive_writer", "signer", "writer"):
            if art.get(k):
                writers.add(art[k])
        if art.get("writer_by_scope"):
            writers.update(art["writer_by_scope"].values())
        if not writers:
            errors.append(f"artifacts.{cls}: no writer declared")
        for w in sorted(writers):
            if w not in valid_writer_names:
                errors.append(f"artifacts.{cls}: unknown writer {w}")
        if art.get("exclusive_writer"):
            if not art.get("writers") and not art.get("primary_writer"):
                pass
        if art.get("schema") and not (root / art["schema"]).exists() and not (root / "skills/swarm/tools/schema" / Path(art["schema"]).name).exists():
            errors.append(f"artifacts.{cls}: missing schema {art['schema']}")
        # generic writer write-root checks
        if cls == "obligations":
            for scope_name, w in (art.get("writer_by_scope") or {}).items():
                if w not in model["appointments"]:
                    errors.append(f"artifacts.obligations: scope {scope_name} writer {w} is not an appointment")
                else:
                    roots = model["appointments"][w].get("write_roots", [])
                    if not any(".governance/obligations/" in r for r in roots):
                        errors.append(f"artifacts.obligations: writer {w} lacks obligations write root")
        else:
            for w in sorted(writers):
                appt = model["appointments"].get(w)
                if appt is None:
                    continue
                if w in ("user-writer", "swarm-executive", "swarm-director", "swarm-lead", "gate-worker", "producing-worker", "arbiter"):
                    pass
                if not path_allowed(art["path"], appt.get("write_roots", [])):
                    errors.append(f"artifacts.{cls}: writer {w} write_roots do not cover {art['path']}")
            # primary writer uniqueness vs fallback allowed; exclusive_writer must be in writers/single
        if art.get("exclusive_writer"):
            if len(writers) > 1 and not art.get("fallback_writer") and not art.get("writer_by_scope"):
                errors.append(f"artifacts.{cls}: exclusive_writer with multiple writers")

    # capabilities / obligations
    for cap in model["capabilities"]["names"]:
        if not model["capabilities"]["names"][cap]:
            errors.append(f"capabilities.names.{cap}: empty description")
    allowed_indep = {"design-gate", "acceptance-gate", "report-audit", "managerial-measure", "production"}
    for ob in model["obligations"]["definitions"]:
        for req in ("id", "statement", "required_capability", "independence_class"):
            if not ob.get(req):
                errors.append(f"obligations.{ob.get('id','?')}: missing {req}")
        if ob.get("required_capability") not in model["capabilities"]["names"]:
            errors.append(f"obligations.{ob.get('id','?')}: unknown capability {ob.get('required_capability')}")
        if ob.get("independence_class") not in allowed_indep:
            errors.append(f"obligations.{ob.get('id','?')}: invalid independence_class {ob.get('independence_class')}")
    if model["obligations"].get("additional_resolutions_allowed") is not False:
        errors.append("obligations.additional_resolutions_allowed must be false")

    # tooling paths exist (meta tests live in the repo harness, not share packages)
    for name, t in model["tooling"].items():
        if not (root / t["path"]).exists():
            if name in ("meta_tests", "stage2_tests", "orchestration_tests") and not model.get("_repo_overlay"):
                warnings.append(f"tooling.{name}: repo-only harness path absent in portable deployment")
            else:
                errors.append(f"tooling.{name}: missing path {t['path']}")

    # constraints
    for entry in model["constraints"]["inventory"]:
        for req in ("id", "file", "line_hint", "current", "classification", "decision", "replacement_signal", "retires"):
            if req not in entry:
                errors.append(f"constraints.{entry.get('id','?')}: missing {req}")
        if entry.get("classification") not in ("invariant", "operational"):
            errors.append(f"constraints.{entry.get('id','?')}: invalid classification")
        if not (root / entry["file"]).exists():
            errors.append(f"constraints.{entry.get('id','?')}: missing file {entry['file']}")

    # gate_results
    gr = model["gate_results"]
    if not (root / gr["schema"]).exists():
        errors.append(f"gate_results.schema missing: {gr['schema']}")
    if gr.get("verdicts") != ["PASS", "REWORK", "BLOCKED"]:
        warnings.append("gate_results.verdicts differs from default")
    if "independent_closer" not in gr.get("closed_requires", []):
        errors.append("gate_results.closed_requires must include independent_closer")

    # deployment
    status_before = len(errors)
    validate_deployment_manifest(root, model, resolve_deployment_manifest_path(root, model), errors, warnings)

    # G3 protected surfaces (description/identity) are checked regardless of repo overlay
    if model.get("migration", {}).get("current_stage", 1) >= 3:
        for pr in find_protected_parent_refs(root, model):
            errors.append(
                f"G3: {pr['file']}:{pr['line']} {pr['kind']} hardcodes a parent role name; rewrite it context-agnostically"
            )
    # migration
    validate_migration(root, model, errors, warnings)

    # change records
    change_schema_path = model["artifacts"].get("change-record", {}).get("schema")
    if change_schema_path and (root / change_schema_path).exists():
        cschema = load_schema(root, change_schema_path)
        for p in sorted((root / "governance/changes").glob("*.yaml")) if (root / "governance/changes").exists() else []:
            try:
                data = load_yaml(p)
            except Exception as exc:
                errors.append(f"change-record {p.name}: parse error {exc}")
                continue
            validate_schema(data, cschema, f"change-record:{p.name}", errors)

    # rules
    rule_ids: set[str] = set()
    for r in model["rules"]:
        rid = r.get("id")
        if not rid or rid in rule_ids:
            errors.append(f"rules: missing/duplicate id {rid}")
        rule_ids.add(rid)
        for req in ("owner", "statement", "applies_to"):
            if not r.get(req):
                errors.append(f"rules.{rid}: missing {req}")
        for ctx in r.get("applies_to", []):
            if ctx not in model["contexts"]:
                errors.append(f"rules.{rid}: unknown context {ctx}")
    return errors, warnings


def resolve_capabilities(root: Path, model: dict, caps_path: Path, role: str | None = None,
                         context: str | None = None) -> tuple[dict, list[str]]:
    errors: list[str] = []
    schema = load_schema(root, model["artifacts"]["capabilities"]["schema"])
    data = json.loads(caps_path.read_text(encoding="utf-8"))
    validate_schema(data, schema, "capabilities", errors)
    if errors:
        return {"effective_tools": [], "hard_failure": True, "reasons": errors}, errors
    role_name = role or data.get("role")
    role_file = root / "agents" / f"{role_name}.md"
    role_tools: list[str] = []
    if role_file.exists():
        txt = role_file.read_text(encoding="utf-8")
        fm = re.match(r"^---\n(.*?)\n---", txt, re.S)
        fm_text = fm.group(1) if fm else ""
        m = re.search(r"^tools:\s*(.+)$", fm_text, re.M)
        if m:
            role_tools = [x.strip() for x in m.group(1).split(",") if x.strip()]
    else:
        errors.append(f"capabilities: unknown role file {role_file}")
    reasons: list[str] = []
    obs = data.get("observed_tools", [])
    declared = data.get("declared_tools", [])
    eff = sorted(set(obs) & set(role_tools))
    hard_codes: list[str] = []
    if data.get("missing_tools_control_header") or not obs:
        hard_codes.append("missing_tools_control_header")
    if not declared or set(declared) != set(role_tools):
        hard_codes.append("capabilities_missing_invalid_or_contradictory")
    if data.get("pending_probe") or data.get("probe_status") == "pending":
        hard_codes.append("pending_probe_unresolved")
    if not eff:
        hard_codes.append("capable_executor_not_dispatched")
    if data.get("required_governance_write") and "Write" not in eff:
        hard_codes.append("required_governance_write_not_granted")
    if (context == "expert-team" and data.get("mode") == "one" and role_name == "orchestrator"
            and "Write" not in eff):
        hard_codes.append("required_governance_write_not_granted")
    for code in dict.fromkeys(hard_codes):
        reasons.append(code)
    hard = bool(reasons or errors)
    return {
        "role": role_name,
        "effective_tools": eff,
        "role_tools": role_tools,
        "observed_tools": obs,
        "hard_failure_codes": list(dict.fromkeys(hard_codes)),
        "hard_failure": hard,
        "reasons": reasons + errors,
    }, reasons + errors


def check_writer_allowed(model: dict, artifact_class: str, writer: str, path: str) -> bool:
    art = model["artifacts"].get(artifact_class)
    if not art:
        return False
    scope_writers = art.get("writer_by_scope") or {}
    writers: set[str] = set()
    for k in ("writers", "primary_writer", "fallback_writer", "exclusive_writer", "writer"):
        v = art.get(k)
        if isinstance(v, list):
            writers.update(v)
        elif v:
            writers.add(v)
    if scope_writers:
        writers.update(scope_writers.values())
    if writer not in writers:
        return False
    if art.get("exclusive_writer") and writer != art["exclusive_writer"]:
        return False
    scope_ok = False
    if scope_writers:
        base = path.rsplit("/", 1)[-1]
        if not base.endswith(".json"):
            return False
        scope = base[:-5]
        if scope_writers.get(scope) != writer:
            return False
        scope_ok = True
    appt = model["appointments"].get(writer)
    if appt is not None:
        root_target = path if scope_ok else art["path"]
        if not path_allowed(root_target, appt.get("write_roots", [])):
            return False
    try:
        if not path_pattern_to_regex(art["path"]).match(path):
            return False
    except Exception:
        return False
    return True


def check_capabilities_writer_allowed(model: dict, edge_id: str, mode: str, writer: str) -> bool:
    for edge in model.get("edges", []):
        if edge.get("id") != edge_id:
            continue
        cw = (edge.get("capabilities_writer") or {}).get(mode)
        if not cw or writer != cw:
            return False
        if writer == edge.get("dispatched"):
            return False
        if mode == "mode_two" and writer in ("swarm-executive", "swarm-director", "swarm-lead", "orchestrator"):
            return False
        return True
    return False


def cmd_validate(root: Path, args: argparse.Namespace) -> int:
    model = load_model(root, args.model)
    errors, warnings = validate_model(root, model)
    if args.json:
        print(json.dumps({"errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        for w in warnings:
            print(f"WARN: {w}")
        for e in errors:
            print(f"ERROR: {e}")
        print(f"SUMMARY: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


def cmd_digest(root: Path, args: argparse.Namespace) -> int:
    model = load_model(root, args.model)
    digest = compute_assets_digest(root, model)
    if args.write:
        manifest_path = resolve_deployment_manifest_path(root, model)
        data = load_yaml(manifest_path)
        data["assets_digest"] = digest
        manifest_path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        print(f"updated {manifest_path.relative_to(root)} assets_digest={digest}")
    else:
        print(digest)
    return 0


def cmd_inventory(root: Path, args: argparse.Namespace) -> int:
    model = load_model(root, args.model)
    inv = build_migration_inventory(root, model)
    if args.write:
        path = root / model["migration"]["manifest_path"]
        path.write_text(yaml.safe_dump(inv, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")
        print(f"updated {path.relative_to(root)}: files={len(inv['files'])} legacy_parent_refs={len(inv['legacy_parent_refs'])}")
    else:
        print(json.dumps({"files": len(inv["files"]), "legacy_parent_refs": len(inv["legacy_parent_refs"])}, ensure_ascii=False))
    return 0


def cmd_resolve(root: Path, args: argparse.Namespace) -> int:
    model = load_model(root, args.model)
    result, reasons = resolve_capabilities(root, model, Path(args.capabilities), args.role, getattr(args, "context", None))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("hard_failure") else 0


def cmd_assignment(root: Path, args: argparse.Namespace) -> int:
    try:
        order = json.loads(Path(args.file).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: direction_order_schema: cannot read {args.file}: {exc}")
        print("SUMMARY: FAIL errors=1")
        return 1
    errors = validate_direction_order(order)
    for error in errors:
        print(f"ERROR: {error}")
    print(f"SUMMARY: {'PASS' if not errors else 'FAIL'} errors={len(errors)}")
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="swarm governance validator")
    ap.add_argument("--root", default=None, help="workspace root")
    ap.add_argument("--model", default=None, help="model path relative to root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("digest")
    p.add_argument("--write", action="store_true")
    p = sub.add_parser("inventory")
    p.add_argument("--write", action="store_true")
    p = sub.add_parser("resolve")
    p.add_argument("--capabilities", required=True)
    p.add_argument("--role", default=None)
    p.add_argument("--context", default=None)
    p = sub.add_parser("assignment")
    p.add_argument("--file", required=True)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve() if args.root else repo_root_from_script()
    if args.cmd == "validate":
        return cmd_validate(root, args)
    if args.cmd == "digest":
        return cmd_digest(root, args)
    if args.cmd == "inventory":
        return cmd_inventory(root, args)
    if args.cmd == "resolve":
        return cmd_resolve(root, args)
    if args.cmd == "assignment":
        return cmd_assignment(root, args)
    return 2


if __name__ == "__main__":
    sys.exit(main())

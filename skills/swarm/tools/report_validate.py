#!/usr/bin/env python3
"""Report validation skeleton for swarm governance.

Checks report HTML self-containment, report data schema, obligations ledgers,
gate-result conditions, and uncompromised provenance against read-only DB.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter, deque
from html.parser import HTMLParser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT_DEFAULT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import governance_check as gc  # noqa: E402
import activity_semantics as sa  # noqa: E402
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


FACTS_HTML_PATTERN = re.compile(
    r"<script\b[^>]*\bid=[\"']swarm-report-facts[\"'][^>]*>(.*?)</script>",
    re.S | re.I,
)
FACTS_MD_PATTERN = re.compile(
    r"<!--\s*SWARM_REPORT_FACTS_JSON_BEGIN\s*-->(.*?)"
    r"<!--\s*SWARM_REPORT_FACTS_JSON_END\s*-->",
    re.S,
)
EXECUTION_STATES = {"success", "failed", "blocked", "aborted", "incomplete"}
REVIEW_STATES = {
    "not_applicable", "not_run", "pending", "conditions_open", "passed", "rework"
}
PRODUCT_TEST_STATES = {"not_applicable", "not_run", "passed", "red"}
OFF_CHAIN_ROLES = {"user-writer", "arbiter"}
SPAWN_REASONS = {
    "initial_appointment", "transport_continuation", "rotation",
    "new_capacity", "not_applicable",
}
TOTAL_NUMERIC_FIELDS = [
    "model_requests", "logical_requests", "failed_requests",
    "input_tokens", "output_tokens", "reasoning_tokens",
    "cache_read_input_tokens", "cache_creation_input_tokens",
    "uncached_input_tokens", "computed_total_tokens",
    "tool_calls", "failed_tool_calls", "tool_duration_ms", "elapsed_seconds",
]
ROLE_NUMERIC_FIELDS = [
    "model_requests", "input_tokens", "output_tokens", "reasoning_tokens",
    "cache_read_input_tokens", "cache_creation_input_tokens",
    "uncached_input_tokens", "computed_total_tokens", "tool_calls",
]
TELEMETRY_FORMULAS = {
    "cache_share": "cache_share = cache_read_input_tokens / nullif(input_tokens, 0)",
    "uncached_input": "uncached_input = input_tokens - cache_read_input_tokens - cache_creation_input_tokens",
    "total_tokens": "total_tokens = computed_total_tokens = input_tokens + output_tokens",
    "management_share": "management_share = (executive + director) / total",
}


def canonical_facts_json(facts: dict[str, Any]) -> str:
    """Return deterministic JSON safe inside both HTML script and Markdown comments."""
    raw = json.dumps(facts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return raw.replace("<", "\\u003c").replace(">", "\\u003e")


def extract_html_facts(text: str) -> tuple[dict[str, Any] | None, list[str]]:
    matches = FACTS_HTML_PATTERN.findall(text)
    if len(matches) != 1:
        return None, [f"expected one embedded HTML report facts block, found {len(matches)}"]
    try:
        value = json.loads(matches[0])
    except json.JSONDecodeError as exc:
        return None, [f"invalid embedded HTML report facts JSON: {exc}"]
    if not isinstance(value, dict):
        return None, ["embedded HTML report facts must be a JSON object"]
    return value, []


def extract_markdown_facts(text: str) -> tuple[dict[str, Any] | None, list[str]]:
    matches = FACTS_MD_PATTERN.findall(text)
    if len(matches) != 1:
        return None, [f"expected one embedded Markdown report facts block, found {len(matches)}"]
    try:
        value = json.loads(matches[0])
    except json.JSONDecodeError as exc:
        return None, [f"invalid embedded Markdown report facts JSON: {exc}"]
    if not isinstance(value, dict):
        return None, ["embedded Markdown report facts must be a JSON object"]
    return value, []


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def _parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _handle_issue(instance: str, role: str, language: str) -> str | None:
    prefix = role + "-"
    if not instance.startswith(prefix) or len(instance) <= len(prefix):
        return f"management handle {instance!r} does not start with {prefix!r}"
    nickname = instance[len(prefix):]
    if language == "zh":
        if re.search(r"[A-Za-z]", nickname):
            return f"Chinese-request handle {instance!r} contains a Latin nickname"
        if not re.search(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]", nickname):
            return f"Chinese-request handle {instance!r} lacks a Han nickname"
    elif language == "en":
        if re.search(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]", nickname):
            return f"English-request handle {instance!r} contains a Han nickname"
        if not re.search(r"[A-Za-z]", nickname):
            return f"English-request handle {instance!r} lacks a Latin nickname"
    return None


def _telemetry_issues(telemetry: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    availability = telemetry.get("availability")
    if availability not in {"measured", "partial", "unavailable"}:
        issues.append("telemetry.availability must be measured, partial or unavailable")
        return issues
    totals = telemetry.get("totals") if isinstance(telemetry.get("totals"), dict) else {}
    missing = telemetry.get("missing_fields") if isinstance(telemetry.get("missing_fields"), list) else []
    reason = str(telemetry.get("reason") or "").strip()
    limitations = telemetry.get("source_limitations") or []
    null_total_fields = {field for field in TOTAL_NUMERIC_FIELDS if totals.get(field) is None}

    if availability == "measured":
        if missing:
            issues.append("measured telemetry must have empty missing_fields")
        if null_total_fields:
            issues.append(
                "measured telemetry has null mandatory totals: " + ", ".join(sorted(null_total_fields))
            )
        if not isinstance(limitations, list):
            issues.append("telemetry.source_limitations must be an array")
    elif availability == "partial":
        if not reason:
            issues.append("partial telemetry requires a non-empty reason")
        if not isinstance(limitations, list) or not [x for x in limitations if str(x).strip()]:
            issues.append("partial telemetry requires at least one source limitation")
        measured_count = sum(
            1 for field in TOTAL_NUMERIC_FIELDS
            if _is_number(totals.get(field))
        )
        if measured_count == 0:
            issues.append("partial telemetry must retain at least one measured total")
        for field in null_total_fields:
            path = f"totals.{field}"
            if path not in missing:
                issues.append(f"partial telemetry null {path} is not listed in missing_fields")
    else:
        present_values = [
            field for field in TOTAL_NUMERIC_FIELDS
            if totals.get(field) is not None
        ]
        if present_values:
            issues.append("unavailable telemetry must use null for all aggregate totals")
        if not reason:
            issues.append("unavailable telemetry requires a non-empty reason")
        for field in TOTAL_NUMERIC_FIELDS:
            if f"totals.{field}" not in missing:
                issues.append(f"unavailable telemetry omits totals.{field} from missing_fields")

    for field in TOTAL_NUMERIC_FIELDS:
        value = totals.get(field)
        if value is not None and not _is_number(value):
            issues.append(f"telemetry.totals.{field} must be a nonnegative number or null")

    input_tokens = totals.get("input_tokens")
    output_tokens = totals.get("output_tokens")
    reasoning_tokens = totals.get("reasoning_tokens")
    cache_read = totals.get("cache_read_input_tokens")
    cache_creation = totals.get("cache_creation_input_tokens")
    uncached = totals.get("uncached_input_tokens")
    computed_total = totals.get("computed_total_tokens")
    cache_share = totals.get("cache_share")
    if _is_number(input_tokens):
        if input_tokens == 0:
            if cache_share is not None:
                issues.append("cache_share must be null when input_tokens is zero")
            if not reason:
                issues.append("zero-denominator cache_share requires a reason")
        elif _is_number(cache_read):
            expected = float(cache_read) / float(input_tokens)
            if not _is_number(cache_share) or not math.isclose(
                float(cache_share), expected, rel_tol=1e-9, abs_tol=1e-12
            ):
                issues.append(f"{TELEMETRY_FORMULAS['cache_share']} check failed")
    if _is_number(input_tokens) and _is_number(cache_read) and _is_number(cache_creation):
        if _is_number(uncached):
            expected = input_tokens - cache_read - cache_creation
            if expected < 0 or uncached != expected:
                issues.append(f"{TELEMETRY_FORMULAS['uncached_input']} check failed")
    if _is_number(input_tokens) and _is_number(output_tokens):
        expected_total = input_tokens + output_tokens
        if _is_number(computed_total) and computed_total != expected_total:
            issues.append(f"{TELEMETRY_FORMULAS['total_tokens']} check failed")
    if _is_number(output_tokens) and _is_number(reasoning_tokens) and reasoning_tokens > output_tokens:
        issues.append("reasoning_tokens is a subset of output_tokens")

    per_role = telemetry.get("per_role") if isinstance(telemetry.get("per_role"), list) else []
    per_instance = telemetry.get("per_instance") if isinstance(telemetry.get("per_instance"), list) else []
    source_audit = telemetry.get("source_audit") if isinstance(telemetry.get("source_audit"), dict) else None
    if source_audit is None:
        issues.append("telemetry.source_audit is required")
    else:
        audit_fields = (
            "token_records_encountered", "missing_token_response_id_records",
            "distinct_token_response_ids", "token_response_ids_attributed",
            "unresolved_token_response_ids", "token_records_attributed",
            "unresolved_token_records", "duplicate_token_records",
            "tool_call_records_encountered", "distinct_tool_call_ids",
            "tool_calls_attributed", "unresolved_tool_call_ids",
            "missing_tool_call_id_records", "unresolved_tool_call_records",
            "duplicate_tool_call_records", "completion_unknown_sessions",
        )
        counters: dict[str, int] = {}
        for field in audit_fields:
            value = source_audit.get(field)
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                counters[field] = value
            else:
                issues.append(f"telemetry.source_audit.{field} must be a nonnegative integer")
        if len(counters) == len(audit_fields):
            raw_nonmissing = (
                counters["token_records_encountered"]
                - counters["missing_token_response_id_records"]
            )
            if counters["duplicate_token_records"] != raw_nonmissing - counters["distinct_token_response_ids"]:
                issues.append("source_audit token duplicate/record identity equation failed")
            if (
                counters["token_response_ids_attributed"]
                + counters["unresolved_token_response_ids"]
                != counters["distinct_token_response_ids"]
            ):
                issues.append("source_audit token response-id attribution partition failed")
            if (
                counters["token_records_attributed"]
                + counters["unresolved_token_records"]
                != counters["token_records_encountered"]
            ):
                issues.append("source_audit token raw-record attribution partition failed")
            if counters["duplicate_token_records"] < 0:
                issues.append("source_audit token duplicate partition is negative")
            if (
                counters["distinct_tool_call_ids"]
                + counters["missing_tool_call_id_records"]
                > counters["tool_call_records_encountered"]
            ):
                issues.append("source_audit tool distinct/missing ids exceed encountered records")
            if counters["duplicate_tool_call_records"] != (
                counters["tool_call_records_encountered"]
                - counters["distinct_tool_call_ids"]
                - counters["missing_tool_call_id_records"]
            ):
                issues.append("source_audit tool duplicate-record equation failed")
            if counters["unresolved_tool_call_records"] != (
                counters["unresolved_tool_call_ids"]
                + counters["missing_tool_call_id_records"]
            ):
                issues.append("source_audit unresolved tool-record equation failed")
            if (
                counters["tool_calls_attributed"]
                + counters["unresolved_tool_call_ids"]
                != counters["distinct_tool_call_ids"]
            ):
                issues.append("source_audit tool call-id attribution partition failed")
            if (
                _is_number(totals.get("model_requests"))
                and totals.get("model_requests") != counters["token_response_ids_attributed"]
            ):
                issues.append("canonical model_requests must equal token_response_ids_attributed")
            if (
                _is_number(totals.get("tool_calls"))
                and totals.get("tool_calls") != counters["tool_calls_attributed"]
            ):
                issues.append("canonical tool_calls must equal tool_calls_attributed")

        unresolved_tokens = int(source_audit.get("unresolved_token_records") or 0)
        unresolved_tools = int(source_audit.get("unresolved_tool_call_records") or 0)
        token_total_fields = (
            "model_requests", "input_tokens", "output_tokens", "reasoning_tokens",
            "cache_read_input_tokens", "cache_creation_input_tokens",
            "uncached_input_tokens", "computed_total_tokens", "cache_share",
        )
        token_role_fields = (
            "model_requests", "input_tokens", "output_tokens", "reasoning_tokens",
            "cache_read_input_tokens", "cache_creation_input_tokens",
            "uncached_input_tokens", "computed_total_tokens",
        )
        if unresolved_tokens:
            for field in token_total_fields:
                if totals.get(field) is not None:
                    issues.append(
                        f"unresolved token attribution requires totals.{field} to be null"
                    )
            management = telemetry.get("management_share")
            if isinstance(management, dict):
                for field in ("token_numerator", "token_denominator", "token_share",
                              "request_numerator", "request_denominator", "request_share"):
                    if management.get(field) is not None:
                        issues.append(
                            f"unresolved token attribution requires management_share.{field} to be null"
                        )
            for index, row in enumerate(per_role):
                if not isinstance(row, dict):
                    continue
                for field in token_role_fields:
                    if row.get(field) is not None:
                        issues.append(
                            f"unresolved token attribution requires per_role[{index}].{field} to be null"
                        )
            for index, row in enumerate(per_instance):
                if not isinstance(row, dict):
                    continue
                for field in ("requests", "tokens"):
                    if row.get(field) is not None:
                        issues.append(
                            f"unresolved token attribution requires per_instance[{index}].{field} to be null"
                        )
        if unresolved_tools:
            if totals.get("tool_calls") is not None:
                issues.append("unresolved tool-call ownership requires totals.tool_calls to be null")
            for index, row in enumerate(per_role):
                if isinstance(row, dict) and row.get("tool_calls") is not None:
                    issues.append(
                        f"unresolved tool-call ownership requires per_role[{index}].tool_calls to be null"
                    )
            for index, row in enumerate(per_instance):
                if isinstance(row, dict) and row.get("tool_calls") is not None:
                    issues.append(
                        f"unresolved tool-call ownership requires per_instance[{index}].tool_calls to be null"
                    )
        unknown_completions = int(source_audit.get("completion_unknown_sessions") or 0)
        peak_state = source_audit.get("peak_concurrency_availability")
        if unknown_completions and peak_state != "unknown":
            issues.append("unknown completion endpoints require peak_concurrency_availability=unknown")
        if unknown_completions == 0 and peak_state != "measured":
            issues.append("known completion endpoints require peak_concurrency_availability=measured")

    if availability == "measured":
        if not per_role:
            issues.append("measured telemetry requires non-empty per_role rows")
        for index, row in enumerate(per_role):
            if not isinstance(row, dict):
                issues.append(f"telemetry.per_role[{index}] must be an object")
                continue
            if not isinstance(row.get("instances"), int) or row.get("instances", -1) < 0:
                issues.append(f"telemetry.per_role[{index}].instances must be nonnegative")
            for field in ROLE_NUMERIC_FIELDS:
                if not _is_number(row.get(field)):
                    issues.append(f"measured telemetry.per_role[{index}].{field} must be nonnegative")
        for field in ROLE_NUMERIC_FIELDS:
            if _is_number(totals.get(field)):
                total = sum(int(row.get(field, 0)) for row in per_role if isinstance(row, dict))
                if total != totals.get(field):
                    issues.append(f"per_role sum for {field} does not equal totals.{field}")

        per_instance = telemetry.get("per_instance") if isinstance(telemetry.get("per_instance"), list) else []
        if not per_instance:
            issues.append("measured telemetry requires non-empty per_instance rows")
        for index, row in enumerate(per_instance):
            if not isinstance(row, dict):
                issues.append(f"telemetry.per_instance[{index}] must be an object")
                continue
            for field in ("requests", "tokens", "tool_calls"):
                if not _is_number(row.get(field)):
                    issues.append(
                        f"measured telemetry.per_instance[{index}].{field} must be nonnegative"
                    )
        if per_instance and all(isinstance(row, dict) for row in per_instance):
            if sum(int(row.get("requests", 0)) for row in per_instance) != totals.get("model_requests"):
                issues.append("per_instance request sum does not equal totals.model_requests")
            if sum(int(row.get("tokens", 0)) for row in per_instance) != totals.get("computed_total_tokens"):
                issues.append("per_instance token sum does not equal totals.computed_total_tokens")
            if sum(int(row.get("tool_calls", 0)) for row in per_instance) != totals.get("tool_calls"):
                issues.append("per_instance tool-call sum does not equal totals.tool_calls")

    # Numeric values remain internally reconcilable in partial telemetry too.
    if availability != "measured":
        for field in ROLE_NUMERIC_FIELDS:
            total_value = totals.get(field)
            if not _is_number(total_value):
                continue
            if not per_role or not all(
                isinstance(row, dict) and _is_number(row.get(field)) for row in per_role
            ):
                issues.append(
                    f"partial numeric totals.{field} requires numeric per_role rows"
                )
                continue
            if sum(float(row[field]) for row in per_role) != float(total_value):
                issues.append(f"per_role sum for {field} does not equal totals.{field}")
        if _is_number(totals.get("model_requests")):
            if not per_instance or not all(
                isinstance(row, dict) and _is_number(row.get("requests")) for row in per_instance
            ):
                issues.append("partial numeric model_requests requires numeric per_instance requests")
            elif sum(row["requests"] for row in per_instance) != totals["model_requests"]:
                issues.append("per_instance request sum does not equal totals.model_requests")
        if _is_number(totals.get("computed_total_tokens")):
            if not per_instance or not all(
                isinstance(row, dict) and _is_number(row.get("tokens")) for row in per_instance
            ):
                issues.append("partial numeric token total requires numeric per_instance tokens")
            elif sum(row["tokens"] for row in per_instance) != totals["computed_total_tokens"]:
                issues.append("per_instance token sum does not equal totals.computed_total_tokens")
        if _is_number(totals.get("tool_calls")):
            if not per_instance or not all(
                isinstance(row, dict) and _is_number(row.get("tool_calls")) for row in per_instance
            ):
                issues.append("partial numeric tool_calls requires numeric per_instance tool_calls")
            elif sum(row["tool_calls"] for row in per_instance) != totals["tool_calls"]:
                issues.append("per_instance tool-call sum does not equal totals.tool_calls")

    management = telemetry.get("management_share")
    if isinstance(management, dict):
        role_tokens = {
            row.get("role"): row.get("computed_total_tokens")
            for row in per_role if isinstance(row, dict)
        }
        role_requests = {
            row.get("role"): row.get("model_requests")
            for row in per_role if isinstance(row, dict)
        }
        if all(isinstance(value, (int, float)) for value in role_tokens.values()):
            token_num = sum(role_tokens.get(role, 0) or 0 for role in ("swarm-executive", "swarm-director"))
            token_den = sum(value or 0 for value in role_tokens.values())
            if management.get("token_numerator") != token_num or management.get("token_denominator") != token_den:
                issues.append("management_share token numerator/denominator do not use executive + director")
            if token_den == 0:
                if management.get("token_share") is not None or not str(management.get("reason") or "").strip():
                    issues.append("zero-denominator management token share requires null and a reason")
            elif not _is_number(management.get("token_share")) or not math.isclose(
                float(management.get("token_share")), token_num / token_den,
                rel_tol=1e-9, abs_tol=1e-12,
            ):
                issues.append("management token share does not equal (executive + director) / total")
        if all(isinstance(value, (int, float)) for value in role_requests.values()):
            req_num = sum(role_requests.get(role, 0) or 0 for role in ("swarm-executive", "swarm-director"))
            req_den = sum(value or 0 for value in role_requests.values())
            if management.get("request_numerator") != req_num or management.get("request_denominator") != req_den:
                issues.append("management_share request numerator/denominator do not use executive + director")
            if req_den == 0:
                if management.get("request_share") is not None or not str(management.get("reason") or "").strip():
                    issues.append("zero-denominator management request share requires null and a reason")
            elif not _is_number(management.get("request_share")) or not math.isclose(
                float(management.get("request_share")), req_num / req_den,
                rel_tol=1e-9, abs_tol=1e-12,
            ):
                issues.append("management request share does not equal (executive + director) / total")
    else:
        issues.append("telemetry.management_share must be an object")
    return issues


def validate_report_data(facts: dict[str, Any]) -> list[str]:
    """Semantic checks that JSON Schema cannot express."""
    issues: list[str] = []
    final = facts.get("report_kind") == "final"
    if final:
        if facts.get("validated_output") is not True:
            issues.append("final report requires validated_output=true")
        if facts.get("validation_issues") != []:
            issues.append("final report requires validation_issues=[]")
        if facts.get("diagnostic_non_final") is not False:
            issues.append("final report requires diagnostic_non_final=false")
        if (
            facts.get("validated_output") is False
            or facts.get("diagnostic_non_final") is True
        ):
            issues.append("diagnostic mode is never valid as a final report")
    else:
        if "validated_output" in facts and not isinstance(facts.get("validated_output"), bool):
            issues.append("validated_output must be boolean")
        if "diagnostic_non_final" in facts and not isinstance(facts.get("diagnostic_non_final"), bool):
            issues.append("diagnostic_non_final must be boolean")
        if "validation_issues" in facts and not isinstance(facts.get("validation_issues"), list):
            issues.append("validation_issues must be an array")
    graph = facts.get("agent_graph") if isinstance(facts.get("agent_graph"), dict) else None
    if graph is None:
        return ["final report requires agent_graph"] if final else issues

    status = graph.get("logical_topology_status")
    if final and status != "complete":
        issues.append("final logical topology must be complete")
    nodes = graph.get("nodes") if isinstance(graph.get("nodes"), list) else []
    edges = graph.get("edges") if isinstance(graph.get("edges"), list) else []
    sessions = graph.get("transport_sessions") if isinstance(graph.get("transport_sessions"), list) else []
    policy = graph.get("handle_policy") if isinstance(graph.get("handle_policy"), dict) else {}
    services = facts.get("service_lane") if isinstance(facts.get("service_lane"), list) else []
    language = str(policy.get("input_language") or "unknown")
    nickname_script = str(policy.get("nickname_script") or "unknown")
    expected_script = {"zh": "han", "en": "latin", "unknown": "unknown"}.get(language)
    if expected_script is None:
        issues.append(f"invalid handle policy input_language {language!r}")
    elif nickname_script != expected_script:
        issues.append(
            f"handle_policy.nickname_script {nickname_script!r} is inconsistent with "
            f"input_language {language!r}; expected {expected_script!r}"
        )
    exempt = policy.get("exempt_roles") if isinstance(policy.get("exempt_roles"), list) else []
    if len(exempt) != len(set(map(str, exempt))):
        issues.append("handle_policy.exempt_roles contains duplicates")
    if set(map(str, exempt)) != OFF_CHAIN_ROLES:
        issues.append("handle_policy.exempt_roles must be exactly user-writer and arbiter")

    node_by_instance: dict[str, dict[str, Any]] = {}
    duplicate_nodes: list[str] = []
    for node in nodes:
        if not isinstance(node, dict):
            issues.append("agent_graph.nodes entries must be objects")
            continue
        instance = str(node.get("instance") or "")
        if instance in node_by_instance:
            duplicate_nodes.append(instance)
        node_by_instance[instance] = node
        role = str(node.get("role") or "")
        if role in {"main", "off-chain", *OFF_CHAIN_ROLES}:
            issues.append(f"management graph contains forbidden role {role!r} at {instance!r}")
        if instance == "main" or instance.startswith(("user-writer-", "user-writer#", "arbiter-", "arbiter#")):
            issues.append(f"management graph contains off-chain/main instance {instance!r}")
        if node.get("execution_state") not in EXECUTION_STATES:
            issues.append(f"node {instance!r} has invalid execution_state")
        if node.get("review_state") not in REVIEW_STATES:
            issues.append(f"node {instance!r} has invalid review_state")
        if node.get("product_test_state") not in PRODUCT_TEST_STATES:
            issues.append(f"node {instance!r} has invalid product_test_state")
        if final and language == "unknown":
            issues.append("final report requires a known handle_policy.input_language")
        handle_issue = _handle_issue(instance, role, language)
        if handle_issue:
            issues.append(handle_issue)
    for instance in sorted(set(duplicate_nodes)):
        issues.append(f"duplicate logical management appointment {instance!r}")

    service_ids = {str(service.get("service_id")) for service in services if isinstance(service, dict)}
    for service_id in service_ids & set(node_by_instance):
        issues.append(f"off-chain service {service_id!r} leaked into primary management nodes")

    if final and status == "complete":
        roots = [
            node for node in nodes
            if isinstance(node, dict) and node.get("reporting_parent") is None
        ]
        executive_roots = [node for node in roots if node.get("role") == "swarm-executive"]
        if len(executive_roots) != 1 or len(roots) != 1:
            issues.append("complete management graph requires exactly one swarm-executive root")
        if not edges:
            issues.append("complete final management graph requires reporting edges")

    parent_for: dict[str, str] = {}
    adjacency: dict[str, list[str]] = {instance: [] for instance in node_by_instance}
    seen_edges: set[tuple[str, str]] = set()
    for edge in edges:
        if not isinstance(edge, dict):
            issues.append("agent_graph.edges entries must be objects")
            continue
        if edge.get("kind") != "reporting":
            issues.append("agent_graph.edges is management-only and requires kind='reporting'")
        parent = str(edge.get("from") or "")
        child = str(edge.get("to") or "")
        if (parent, child) in seen_edges:
            issues.append(f"duplicate reporting edge {parent!r}->{child!r}")
        seen_edges.add((parent, child))
        if not parent or not child or parent == child:
            issues.append(f"invalid reporting edge {parent!r}->{child!r}")
            continue
        if parent not in node_by_instance or child not in node_by_instance:
            issues.append(f"reporting edge references unknown management node: {parent!r}->{child!r}")
            continue
        if parent in service_ids or child in service_ids:
            issues.append(f"off-chain service leaked into reporting edge: {parent!r}->{child!r}")
        if child in parent_for:
            issues.append(f"management node {child!r} has more than one reporting parent")
        parent_for[child] = parent
        adjacency[parent].append(child)
        expected_parent = node_by_instance[child].get("reporting_parent")
        if expected_parent is not None and expected_parent != parent:
            issues.append(
                f"node {child!r} reporting_parent {expected_parent!r} disagrees with edge from {parent!r}"
            )
    for instance, node in node_by_instance.items():
        declared = node.get("reporting_parent")
        if declared is not None and parent_for.get(instance) != declared:
            issues.append(f"node {instance!r} reporting_parent has no matching reporting edge")

    roots = [instance for instance, node in node_by_instance.items() if node.get("reporting_parent") is None]
    if final and status == "complete" and len(roots) == 1:
        visited: set[str] = set()
        queue: deque[str] = deque(roots)
        while queue:
            current = queue.popleft()
            if current in visited:
                continue
            visited.add(current)
            queue.extend(adjacency.get(current, []))
        unreachable = sorted(set(node_by_instance) - visited)
        if unreachable:
            issues.append("management graph contains unreachable/cyclic nodes: " + ", ".join(unreachable))

    direction_owners: Counter[str] = Counter()
    for instance, node in node_by_instance.items():
        directions = node.get("direction_ids") if isinstance(node.get("direction_ids"), list) else []
        if node.get("role") == "swarm-lead":
            if len(directions) != 1 or not all(str(x).strip() for x in directions):
                issues.append(f"swarm-lead {instance!r} requires exactly one direction id (one_direction_per_lead)")
            else:
                direction_owners[str(directions[0])] += 1
            expected_parent = node.get("reporting_parent")
            if expected_parent and expected_parent in node_by_instance:
                parent_role = node_by_instance[expected_parent].get("role")
                if parent_role == "swarm-director" and len(directions) != 1:
                    issues.append(f"director child {instance!r} must expose one direction id")
        elif node.get("role") == "swarm-director":
            if len(set(map(str, directions))) < 2:
                issues.append(f"swarm-director {instance!r} requires at least two direction_ids")
    for direction, count in direction_owners.items():
        if count > 1:
            issues.append(f"direction {direction!r} is owned by {count} swarm-lead instances")
    for instance, node in node_by_instance.items():
        if node.get("role") != "swarm-director":
            continue
        declared = set(map(str, node.get("direction_ids") or []))
        direct_lead_directions: Counter[str] = Counter()
        direct_leads = [
            child for child in adjacency.get(instance, [])
            if node_by_instance.get(child, {}).get("role") == "swarm-lead"
        ]
        for child in direct_leads:
            child_ids = node_by_instance[child].get("direction_ids") or []
            if len(child_ids) == 1:
                direct_lead_directions[str(child_ids[0])] += 1
        if (
            len(direct_leads) != len(declared)
            or set(direct_lead_directions) != declared
            or any(count != 1 for count in direct_lead_directions.values())
        ):
            issues.append(
                f"swarm-director {instance!r} direction_ids require exactly one direct "
                "child swarm-lead per declared direction"
            )

    session_refs: set[str] = set()
    session_by_ref: dict[str, dict[str, Any]] = {}
    for index, session in enumerate(sessions):
        if not isinstance(session, dict):
            issues.append(f"transport_sessions[{index}] must be an object")
            continue
        ref = str(session.get("session_ref") or "")
        if not ref or ref in session_refs:
            issues.append(f"transport session_ref missing or duplicated: {ref!r}")
        session_refs.add(ref)
        session_by_ref[ref] = session
        owner_kind = session.get("owner_kind")
        if owner_kind not in {"management", "off_chain", "main", "unmapped"}:
            issues.append(f"transport session {ref!r} has invalid owner_kind")
        if session.get("spawn_reason") not in SPAWN_REASONS:
            issues.append(f"transport session {ref!r} has invalid spawn_reason")
        if session.get("execution_state") not in EXECUTION_STATES:
            issues.append(f"transport session {ref!r} has invalid execution_state")
        if owner_kind == "management" and session.get("instance") not in node_by_instance:
            issues.append(f"management transport {ref!r} references unknown logical instance")
        if owner_kind == "off_chain" and session.get("service_id") not in service_ids:
            issues.append(f"off-chain transport {ref!r} references unknown service id")
        if owner_kind == "unmapped" and final:
            issues.append(f"final report contains unmapped transport session {ref!r}")
    for instance, node in node_by_instance.items():
        refs = node.get("transport_session_refs") if isinstance(node.get("transport_session_refs"), list) else []
        if final and not refs:
            issues.append(
                f"final management appointment {instance!r} requires at least one "
                "management-owned transport_session_refs entry"
            )
        for ref in refs:
            if ref not in session_by_ref:
                issues.append(f"node {instance!r} references missing transport session {ref!r}")
            elif session_by_ref[ref].get("owner_kind") != "management" or session_by_ref[ref].get("instance") != instance:
                issues.append(f"node {instance!r} transport ref {ref!r} is not owned by that management instance")

    service_ids_seen: set[str] = set()
    for index, service in enumerate(services):
        if not isinstance(service, dict):
            issues.append(f"service_lane[{index}] must be an object")
            continue
        service_id = str(service.get("service_id") or "")
        if service_id in service_ids_seen:
            issues.append(f"duplicate off-chain service id {service_id!r}")
        service_ids_seen.add(service_id)
        role = service.get("service_role")
        if role not in OFF_CHAIN_ROLES or not service_id.startswith(role + "#"):
            issues.append(f"service {service_id!r} is not a valid off-chain {role!r} identity")
        summoner = service.get("summoned_by")
        if summoner not in node_by_instance:
            issues.append(f"service {service_id!r} summoned_by unknown management node {summoner!r}")
        ref = service.get("session_ref")
        if ref not in session_by_ref:
            issues.append(f"service {service_id!r} references missing transport session {ref!r}")
        elif session_by_ref[ref].get("owner_kind") != "off_chain" or session_by_ref[ref].get("service_id") != service_id:
            issues.append(f"service {service_id!r} transport session {ref!r} disagrees on off-chain ownership")

    telemetry_window = (
        facts.get("telemetry", {}).get("window")
        if isinstance(facts.get("telemetry"), dict)
        and isinstance(facts.get("telemetry", {}).get("window"), dict)
        else None
    )
    window_start = _parse_datetime((telemetry_window or {}).get("started_at"))
    window_end = _parse_datetime((telemetry_window or {}).get("ended_at"))
    graph_window = graph.get("window") if isinstance(graph.get("window"), dict) else {}
    if telemetry_window and (
        _parse_datetime(graph_window.get("started_at")) != window_start
        or _parse_datetime(graph_window.get("ended_at")) != window_end
    ):
        issues.append("agent_graph.window must equal the caller telemetry statistics window")

    def check_session_end(row: dict[str, Any], label: str) -> None:
        completed = row.get("completed_at")
        evidence = row.get("completion_evidence")
        if completed is None and evidence != "unknown":
            issues.append(f"{label} null completion requires completion_evidence='unknown'")
        if completed is not None and evidence != "task_complete":
            issues.append(
                f"{label} non-null completed_at requires completion_evidence='task_complete'"
            )
        for field in ("launched_at", "completed_at"):
            value = row.get(field)
            if value is None:
                continue
            parsed_value = _parse_datetime(value)
            if parsed_value is None:
                issues.append(f"{label} {field} must be an offset-aware timestamp")
            elif window_start and window_end and not (window_start <= parsed_value <= window_end):
                issues.append(f"{label} {field} falls outside the inclusive statistics window")

    for session in sessions:
        if isinstance(session, dict):
            check_session_end(session, f"transport session {session.get('session_ref')!r}")
    for service in services:
        if isinstance(service, dict):
            check_session_end(service, f"service {service.get('service_id')!r}")

    launches = facts.get("agent_launch_order") if isinstance(facts.get("agent_launch_order"), list) else []
    launch_refs: list[str] = []
    launch_times: list[datetime] = []
    for index, row in enumerate(launches):
        if not isinstance(row, dict):
            issues.append(f"agent_launch_order[{index}] must be an object")
            continue
        ref = str(row.get("session_ref") or "")
        launch_refs.append(ref)
        parsed = _parse_datetime(row.get("launched_at"))
        if parsed is None:
            issues.append(f"agent_launch_order[{index}] lacks an offset-aware launched_at")
        else:
            launch_times.append(parsed)
        session = session_by_ref.get(ref)
        if session is None:
            issues.append(f"launch row references missing transport session {ref!r}")
        else:
            for field in (
                "owner_kind", "instance", "service_id", "execution_state",
                "spawn_reason", "reused_logical_appointment", "completed_at",
                "completion_evidence", "ledger_execution_state",
            ):
                if row.get(field) != session.get(field):
                    issues.append(f"launch row {ref!r} disagrees with session field {field}")
    if final:
        if len(launches) != len(sessions) or Counter(launch_refs) != Counter(session_refs):
            issues.append("launch rows must map one-to-one to measured transport sessions")
        if launch_times and launch_times != sorted(launch_times):
            issues.append("agent launch rows must be sorted by launched_at")

    session_count_for_owner: Counter[str] = Counter()
    for session in sessions:
        if not isinstance(session, dict) or session.get("owner_kind") != "management":
            continue
        instance = str(session.get("instance") or "")
        session_count_for_owner[instance] += 1
        if session_count_for_owner[instance] > 1 and not session.get("reused_logical_appointment"):
            issues.append(
                f"repeat transport session for {instance!r} must be labelled reused_logical_appointment"
            )

    telemetry = facts.get("telemetry") if isinstance(facts.get("telemetry"), dict) else None
    unknown_completions = sum(
        1 for row in sessions
        if isinstance(row, dict) and row.get("completed_at") is None
    )
    if isinstance(telemetry, dict):
        source_audit = telemetry.get("source_audit") if isinstance(telemetry.get("source_audit"), dict) else {}
        reported_unknown = source_audit.get("completion_unknown_sessions")
        if reported_unknown is not None and int(reported_unknown) != unknown_completions:
            issues.append(
                "telemetry.source_audit.completion_unknown_sessions disagrees with transport sessions"
            )
        summary = facts.get("summary") if isinstance(facts.get("summary"), dict) else {}
        peak_value = summary.get("peak_concurrency") if summary else None
        if unknown_completions and summary and peak_value is not None:
            issues.append("unknown completion endpoints forbid a numeric peak_concurrency")
        if (
            unknown_completions == 0
            and sessions
            and summary
            and not _is_number(peak_value)
        ):
            issues.append("known completion endpoints with sessions require numeric peak_concurrency")
    if final and telemetry is None:
        issues.append("final report requires telemetry")
    elif isinstance(telemetry, dict):
        issues.extend(_telemetry_issues(telemetry))
    return issues


class _ActivityMarkerParser(HTMLParser):
    """Collect visible activity markers in document order."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.nodes: list[dict[str, str | None]] = []
        self.edges: list[dict[str, str | None]] = []
        self.services: list[dict[str, str | None]] = []
        self.sessions: list[dict[str, str | None]] = []
        self.transport_parentage: list[dict[str, str | None]] = []
        self.launches: list[dict[str, str | None]] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        values = dict(attrs)
        if "data-agent-node" in values:
            self.nodes.append(values)
        elif "data-agent-edge" in values:
            self.edges.append(values)
        elif "data-agent-service" in values:
            self.services.append(values)
        elif "data-agent-transport-session" in values:
            self.sessions.append(values)
        elif "data-transport-edge" in values:
            self.transport_parentage.append(values)
        elif "data-agent-launch" in values:
            self.launches.append(values)


def _marker_text(attrs: dict[str, str | None], name: str) -> str:
    value = attrs.get(name)
    return "" if value is None else value


def _marker_optional(attrs: dict[str, str | None], name: str) -> str | None:
    value = attrs.get(name)
    return value if value not in (None, "") else None


def _marker_bool(attrs: dict[str, str | None], name: str) -> bool:
    value = _marker_text(attrs, name).lower()
    return value == "true"


def _marker_list(
    attrs: dict[str, str | None], name: str, label: str, issues: list[str]
) -> tuple[str, ...]:
    raw = attrs.get(name)
    if raw in (None, ""):
        return ()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        issues.append(f"{label} has malformed JSON field {name}")
        return ("<invalid>",)
    if not isinstance(value, list):
        issues.append(f"{label} field {name} must encode a JSON array")
        return ("<invalid>",)
    return tuple(str(item) for item in value)


def _rendered_activity_signature(
    html_text: str, issues: list[str]
) -> dict[str, list[tuple[Any, ...]]]:
    parser = _ActivityMarkerParser()
    parser.feed(html_text)
    nodes = [
        (
            _marker_optional(row, "data-instance"),
            _marker_optional(row, "data-role"),
            _marker_optional(row, "data-reporting-parent"),
            _marker_text(row, "data-assigned-work"),
            _marker_list(
                row, "data-direction-ids", f"node[{index}]", issues
            ),
            _marker_optional(row, "data-execution-state"),
            _marker_optional(row, "data-review-state"),
            _marker_optional(row, "data-product-test-state"),
            _marker_optional(row, "data-launched-at"),
            _marker_optional(row, "data-completed-at"),
            tuple(sorted(_marker_list(
                row, "data-transport-session-refs", f"node[{index}]", issues
            ))),
        )
        for index, row in enumerate(parser.nodes)
    ]
    edges = [
        (
            _marker_optional(row, "data-from"),
            _marker_optional(row, "data-to"),
            _marker_optional(row, "data-kind"),
        )
        for row in parser.edges
    ]
    services = [
        (
            _marker_optional(row, "data-service-id"),
            _marker_optional(row, "data-service-role"),
            _marker_optional(row, "data-summoned-by"),
            _marker_optional(row, "data-session-ref"),
            _marker_text(row, "data-assigned-work"),
            _marker_optional(row, "data-execution-state"),
            _marker_optional(row, "data-launched-at"),
            _marker_optional(row, "data-completed-at"),
            _marker_optional(row, "data-completion-evidence"),
        )
        for row in parser.services
    ]
    sessions = [
        (
            _marker_optional(row, "data-session-ref"),
            _marker_optional(row, "data-owner-kind"),
            _marker_optional(row, "data-instance"),
            _marker_optional(row, "data-service-id"),
            _marker_optional(row, "data-role"),
            _marker_optional(row, "data-transport-parent-session-ref"),
            _marker_optional(row, "data-spawn-reason"),
            _marker_bool(row, "data-reused-logical-appointment"),
            _marker_optional(row, "data-launched-at"),
            _marker_optional(row, "data-completed-at"),
            _marker_optional(row, "data-completion-evidence"),
            _marker_optional(row, "data-execution-state"),
            _marker_optional(row, "data-ledger-execution-state"),
        )
        for row in parser.sessions
    ]
    transport_parentage = [
        (
            _marker_optional(row, "data-from"),
            _marker_optional(row, "data-to"),
            _marker_optional(row, "data-kind"),
        )
        for row in parser.transport_parentage
    ]
    launches: list[tuple[Any, ...]] = []
    for index, row in enumerate(parser.launches):
        raw_sequence = _marker_text(row, "data-agent-launch")
        try:
            sequence = int(raw_sequence)
        except ValueError:
            issues.append(f"launch[{index}] has invalid data-agent-launch sequence")
            sequence = -1
        launches.append(
            (
                sequence,
                _marker_optional(row, "data-session-ref"),
                _marker_optional(row, "data-owner-kind"),
                _marker_optional(row, "data-instance"),
                _marker_optional(row, "data-service-id"),
                _marker_optional(row, "data-role"),
                _marker_optional(row, "data-execution-state"),
                _marker_optional(row, "data-launched-at"),
                _marker_optional(row, "data-completed-at"),
                _marker_text(row, "data-assigned-work"),
                _marker_optional(row, "data-spawn-reason"),
                _marker_bool(row, "data-reused-logical-appointment"),
                _marker_optional(row, "data-ledger-execution-state"),
            )
        )
    return {
        "nodes": nodes,
        "edges": edges,
        "services": services,
        "sessions": sessions,
        "transport_parentage": transport_parentage,
        "launches": launches,
    }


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
        if topology_status == "incomplete":
            issues.append("final logical topology is incomplete")
        if not reporting_edges:
            issues.append("final report requires at least one reporting edge")
        if topology_status == "incomplete" and not str(
            graph.get("logical_topology_gap") or ""
        ).strip():
            issues.append("incomplete logical topology must include logical_topology_gap")

        # The richer typed final uses complete marker signatures. Legacy
        # marker-only callers remain covered by the count/order checks above.
        if "handle_policy" in graph:
            rendered_signature = _rendered_activity_signature(html_text, issues)
            expected_signature = sa.activity_signature(facts)
            for category in (
                "nodes", "edges", "services", "sessions",
                "transport_parentage", "launches",
            ):
                rendered_rows = rendered_signature[category]
                expected_rows = expected_signature[category]
                if rendered_rows == expected_rows:
                    continue
                mismatched_index = next(
                    (
                        index for index, pair in enumerate(zip(rendered_rows, expected_rows))
                        if pair[0] != pair[1]
                    ),
                    min(len(rendered_rows), len(expected_rows)),
                )
                issues.append(
                    f"HTML visible {category} markers disagree with report data "
                    f"at ordered index {mismatched_index}"
                )

            # The richer canonical facts are checked for separate off-chain and transport views.
            primary_match = re.search(
                r'<section[^>]*id="agent-topology".*?</section>', html_text, re.S
            )
            if primary_match:
                primary = primary_match.group(0)
                if re.search(r'data-agent-(?:service|transport-session)', primary):
                    issues.append("primary management section contains service or transport markers")
                if re.search(r'data-role="(?:main|user-writer|arbiter)"', primary):
                    issues.append("primary management section contains main/off-chain role")
            service_markers = len(re.findall(r"\bdata-agent-service(?:\s|=|>)", html_text))
            session_markers = len(re.findall(r"\bdata-agent-transport-session(?:\s|=|>)", html_text))
            expected_services = len(facts.get("service_lane") or [])
            sessions = graph.get("transport_sessions") or []
            if service_markers != expected_services:
                issues.append(
                    f"HTML service marker count {service_markers} != report data {expected_services}"
                )
            if session_markers != len(sessions):
                issues.append(
                    f"HTML transport-session marker count {session_markers} != report data {len(sessions)}"
                )
            if 'id="agent-service-lane"' not in html_text and expected_services:
                issues.append("missing #agent-service-lane section")
            if 'id="agent-transport-diagnostic"' not in html_text and sessions:
                issues.append("missing #agent-transport-diagnostic section")
            management_section = re.search(
                r'<section[^>]*id="agent-topology".*?</section>', html_text, re.S
            )
            if management_section:
                management_depths = re.findall(
                    r"<[^>]*\bdata-agent-node(?:\s|=|>)[^>]*\bdata-depth=\"(\d+)\"",
                    management_section.group(0),
                )
                if management_depths and len(set(management_depths)) < 2:
                    issues.append(
                        "management hierarchy depth collapsed into one indistinguishable level; "
                        "use any visual encoding that preserves reporting parentage"
                    )
            transport_section = re.search(
                r'<section[^>]*id="agent-transport-diagnostic".*?</section>',
                html_text,
                re.S,
            )
            if transport_section and sessions:
                transport_node_count = len(
                    re.findall(
                        r"\bdata-transport-node(?:\s|=|>)",
                        transport_section.group(0),
                    )
                )
                if transport_node_count == 0:
                    issues.append(
                        "transport diagnostic must include a relational "
                        "transport-session view"
                    )
                elif transport_node_count != len(sessions):
                    issues.append(
                        f"transport graph node count {transport_node_count} != "
                        f"report data {len(sessions)}"
                    )
            elif sessions:
                issues.append(
                    "transport diagnostic must include a relational transport-session view"
                )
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
    md_text: str | None = None
    if md_path:
        mp = _resolve_path(root, md_path)
        if not mp.exists():
            add("report_md_exists", False, str(mp))
        else:
            md_text = mp.read_text(encoding="utf-8", errors="replace")
            add("report_md_mirror", bool(md_text.strip()) and "{{" not in md_text, "ok" if md_text.strip() else "empty")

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
                semantic_errors = validate_report_data(facts)
                add(
                    "report_data_semantics",
                    not semantic_errors,
                    "; ".join(semantic_errors) if semantic_errors else "ok",
                )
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
        if html_text is not None and isinstance(facts, dict):
            embedded_errors: list[str] = []
            html_facts, html_fact_errors = extract_html_facts(html_text)
            embedded_errors.extend(html_fact_errors)
            if html_facts is not None and html_facts != facts:
                embedded_errors.append("embedded HTML report facts differ from supplied facts")
            if md_text is None:
                embedded_errors.append("final report Markdown mirror is missing")
            else:
                md_facts, md_fact_errors = extract_markdown_facts(md_text)
                embedded_errors.extend(md_fact_errors)
                if md_facts is not None and md_facts != facts:
                    embedded_errors.append("embedded Markdown report facts differ from supplied facts")
                if html_facts is not None and md_facts is not None and html_facts != md_facts:
                    embedded_errors.append("embedded HTML and Markdown report facts differ")
            add(
                "report_structured_facts_match",
                not embedded_errors,
                "; ".join(embedded_errors) if embedded_errors else "ok",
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

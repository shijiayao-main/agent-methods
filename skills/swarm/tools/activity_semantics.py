"""Host-neutral activity projection helpers used by report validation."""
from __future__ import annotations

from typing import Any


def activity_signature(activity: dict[str, Any]) -> dict[str, list[tuple[Any, ...]]]:
    """Return every orchestration field rendered in the activity views."""
    graph = activity.get("agent_graph") or {}
    nodes = [
        (
            node.get("instance"),
            node.get("role"),
            node.get("reporting_parent"),
            node.get("assigned_work") or "",
            tuple(str(item) for item in node.get("direction_ids") or []),
            node.get("execution_state"),
            node.get("review_state"),
            node.get("product_test_state"),
            node.get("launched_at"),
            node.get("completed_at"),
            tuple(sorted(str(item) for item in node.get("transport_session_refs") or [])),
        )
        for node in graph.get("nodes") or []
    ]
    edges = [
        (edge.get("from"), edge.get("to"), edge.get("kind"))
        for edge in graph.get("edges") or []
    ]
    services = [
        (
            row.get("service_id"),
            row.get("service_role"),
            row.get("summoned_by"),
            row.get("session_ref"),
            row.get("assigned_work") or "",
            row.get("execution_state"),
            row.get("launched_at"),
            row.get("completed_at"),
            row.get("completion_evidence"),
        )
        for row in activity.get("service_lane") or []
    ]
    sessions = [
        (
            row.get("session_ref"),
            row.get("owner_kind"),
            row.get("instance"),
            row.get("service_id"),
            row.get("role"),
            row.get("transport_parent_session_ref"),
            row.get("spawn_reason"),
            bool(row.get("reused_logical_appointment")),
            row.get("launched_at"),
            row.get("completed_at"),
            row.get("completion_evidence"),
            row.get("execution_state"),
            row.get("ledger_execution_state"),
        )
        for row in graph.get("transport_sessions") or []
    ]
    transport_parentage = [
        (edge.get("from_session_ref"), edge.get("to_session_ref"), edge.get("kind"))
        for edge in graph.get("transport_parentage") or []
    ]
    launches = [
        (
            row.get("sequence"),
            row.get("session_ref"),
            row.get("owner_kind"),
            row.get("instance"),
            row.get("service_id"),
            row.get("role"),
            row.get("execution_state"),
            row.get("launched_at"),
            row.get("completed_at"),
            row.get("assigned_work") or "",
            row.get("spawn_reason"),
            bool(row.get("reused_logical_appointment")),
            row.get("ledger_execution_state"),
        )
        for row in activity.get("agent_launch_order") or []
    ]
    return {
        "nodes": nodes,
        "edges": edges,
        "services": services,
        "sessions": sessions,
        "transport_parentage": transport_parentage,
        "launches": launches,
    }

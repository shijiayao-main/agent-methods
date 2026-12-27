#!/usr/bin/env python3
"""Provenance computation and verification against the read-only host DB.

The result file is a witness only: report_validate must recompute
unconditionally from the DB and compare, never trust file hashes alone.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from adapters import zcode  # noqa: E402

SCHEMA_VERSION = "1.0"
FAILURE_CODES = {
    None, "DB_UNREADABLE", "MESSAGE_NOT_FOUND", "NOT_REAL_USER", "TURN_AMBIGUOUS",
    "PART_MISSING", "HASH_MISMATCH", "CROSSCHECK_MISMATCH", "PROTOCOL_ERROR",
}


def compute_provenance(db_path: str | Path, session_id: str, message_id: str, sequence: int,
                       run_id: str, user_decision: dict | None = None,
                       tool_commands: list[str] | None = None) -> dict[str, Any]:
    extracted = zcode.extract_user_message(db_path, session_id, message_id, sequence)
    failure_code = extracted.get("failure_code")
    quote = extracted.get("quote") or ""
    if user_decision is not None and extracted.get("ok"):
        if (user_decision.get("session_id") != session_id or
                user_decision.get("message_id") != message_id or
                user_decision.get("sequence") != sequence):
            failure_code = "HASH_MISMATCH"
            extracted["ok"] = False
        else:
            decision_quote = zcode.normalize_text(str(user_decision.get("quote", "")))
            if decision_quote != quote:
                failure_code = "HASH_MISMATCH"
                extracted["ok"] = False
    verified = bool(extracted.get("ok") and failure_code is None)
    if not failure_code and not verified:
        failure_code = "PROTOCOL_ERROR"
    if failure_code is None:
        failure_code = "PROTOCOL_ERROR" if not verified else None
    if failure_code not in FAILURE_CODES:
        failure_code = "PROTOCOL_ERROR"
    ident = extracted.get("source_db_identity")
    if not ident:
        ident = {"adapter_id": zcode.ADAPTER_ID, "db_path_sha256": zcode.sha256_hex("unavailable"), "schema_fingerprint_sha256": zcode.sha256_hex("unavailable")}
    qsha = zcode.sha256_hex(quote) if extracted.get("ok") or quote else zcode.sha256_hex("")
    qdigest = extracted.get("query_digest") or zcode.query_digest(session_id, message_id, sequence)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "source_db_identity": ident,
        "session_id": session_id,
        "message_id": message_id,
        "sequence": sequence,
        "turn_id": extracted.get("turn_id"),
        "quote_sha256": qsha,
        "query_digest": qdigest,
        "verified": verified,
        "failure_code": failure_code,
    }
    output_sha = zcode.sha256_hex(zcode.canonical_json(payload))
    result = dict(payload)
    result["generated_at"] = datetime.now(timezone.utc).isoformat()
    result["tool_commands"] = tool_commands or [f"verify_provenance compute --session-id {session_id} --message-id {message_id} --sequence {sequence}"]
    result["output_sha256"] = output_sha
    return result


def verify_result_file(db_path: str | Path, result_path: str | Path, user_decision_path: str | Path | None = None) -> tuple[bool, list[str], dict]:
    errors: list[str] = []
    try:
        result = json.loads(Path(result_path).read_text(encoding="utf-8"))
    except Exception as exc:
        return False, [f"cannot read provenance result: {exc}"], {}
    decision = None
    if user_decision_path is not None:
        try:
            decision = json.loads(Path(user_decision_path).read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"cannot read user-decision: {exc}")
    if not isinstance(result, dict):
        return False, ["provenance result is not an object"], {}
    for k in ("run_id", "session_id", "message_id", "sequence"):
        if k not in result:
            errors.append(f"provenance result missing {k}")
    if errors:
        return False, errors, {}
    recomputed = compute_provenance(
        db_path, result["session_id"], result["message_id"], int(result["sequence"]), result["run_id"],
        user_decision=decision, tool_commands=result.get("tool_commands"),
    )
    if not recomputed["verified"]:
        errors.append(f"recomputed provenance failed: {recomputed.get('failure_code')}")
    for key in ("quote_sha256", "query_digest", "output_sha256", "verified", "failure_code"):
        if recomputed.get(key) != result.get(key):
            errors.append(f"{key} mismatch: file={result.get(key)!r} recomputed={recomputed.get(key)!r}")
    return (len(errors) == 0), errors, recomputed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="swarm provenance verifier")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("compute")
    p.add_argument("--db", required=True)
    p.add_argument("--session-id", required=True)
    p.add_argument("--message-id", required=True)
    p.add_argument("--sequence", type=int, required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--decision", default=None)
    p.add_argument("--out", default=None)
    p = sub.add_parser("verify-result")
    p.add_argument("--db", required=True)
    p.add_argument("--result", required=True)
    p.add_argument("--decision", default=None)
    args = ap.parse_args(argv)
    if args.cmd == "compute":
        decision = json.loads(Path(args.decision).read_text(encoding="utf-8")) if args.decision else None
        res = compute_provenance(args.db, args.session_id, args.message_id, args.sequence, args.run_id, user_decision=decision)
        text = json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True)
        if args.out:
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text + "\n", encoding="utf-8")
            print(f"wrote {out} verified={res['verified']} failure_code={res['failure_code']}")
        else:
            print(text)
        return 0 if res["verified"] else 1
    if args.cmd == "verify-result":
        ok, errs, _ = verify_result_file(args.db, args.result, args.decision)
        print("SUMMARY: " + ("PASS" if ok else "FAIL"))
        for e in errs:
            print(f"ERROR: {e}")
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())

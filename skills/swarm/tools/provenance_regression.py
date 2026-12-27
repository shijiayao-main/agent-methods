#!/usr/bin/env python3
"""Read-only local DB regression for /goal and /workflow realUser provenance.

Outputs aggregates only; never prints or writes user message text.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from adapters import zcode  # noqa: E402
import verify_provenance as vp  # noqa: E402

DEFAULT_DB = "~/.zcode/cli/db/db.sqlite"
PREFIX_RE = re.compile(r"^/(goal|workflow)(?:\s|$)")


def run_local_db_regression(db_path: str | Path, *, max_strip_depth: int = 3,
                            expect_total: int | None = None,
                            expect_depth0: int | None = None,
                            expect_depth1: int | None = None) -> dict[str, Any]:
    db = Path(db_path).expanduser()
    summary: dict[str, Any] = {
        "adapter_id": zcode.ADAPTER_ID,
        "max_strip_depth": max_strip_depth,
        "db_available": db.exists(),
        "total": 0,
        "depth_counts": {},
        "failure_counts": {},
        "missing_turn_id": 0,
        "multipart_text": 0,
        "non_text_parts": 0,
        "provenance_verified": 0,
        "baseline_match": False,
    }
    if not db.exists():
        return summary
    try:
        conn = zcode.connect_ro(db)
    except Exception:
        summary["failure_counts"]["DB_UNREADABLE"] = 1
        return summary
    try:
        rows = conn.execute(
            "SELECT id, session_id, sequence, data FROM message WHERE data LIKE '%\"origin\":\"realUser\"%'"
        ).fetchall()
        depth_counts: dict[str, int] = {}
        failure_counts: dict[str, int] = {}
        total = verified = missing_turn = multipart = non_text = 0
        for mid, sid, seq, data_raw in rows:
            data = zcode._parse_json(data_raw)
            if data.get("role") != "user" or (data.get("anchor") or {}).get("origin") != "realUser":
                continue
            parts = conn.execute(
                "SELECT sequence, data FROM part WHERE message_id=? ORDER BY sequence ASC", (mid,)
            ).fetchall()
            texts: list[str] = []
            for _, pdata_raw in parts:
                pdata = zcode._parse_json(pdata_raw)
                if pdata.get("type") == "text" and isinstance(pdata.get("text"), str):
                    texts.append(pdata["text"])
                elif pdata.get("type") != "text":
                    non_text += 1
            if not texts:
                continue
            quote = zcode.normalize_text("\n".join(texts))
            if not PREFIX_RE.match(quote):
                continue
            total += 1
            if len(texts) > 1:
                multipart += 1
            if (data.get("anchor") or {}).get("turnId") is None:
                missing_turn += 1
            # mirror adapter crosscheck target: payload first, then inputIntent
            payload_text = None
            for (payload_raw,) in conn.execute(
                "SELECT payload FROM session_input WHERE promoted_message_id=? ORDER BY admitted_sequence ASC",
                (mid,),
            ).fetchall():
                po = zcode._parse_json(payload_raw)
                if isinstance(po.get("text"), str):
                    payload_text = zcode.normalize_text(po["text"])
                    break
            metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
            intent = metadata.get("inputIntent") if isinstance(metadata.get("inputIntent"), dict) else {}
            intent_text = zcode.normalize_text(intent["text"]) if isinstance(intent.get("text"), str) else None
            target = payload_text if payload_text is not None else intent_text
            candidates = zcode.candidate_quotes(quote, max_depth=max_strip_depth)
            if target is None:
                failure_counts["NO_CROSSCHECK_TARGET"] = failure_counts.get("NO_CROSSCHECK_TARGET", 0) + 1
            elif payload_text is not None and intent_text is not None and intent_text != payload_text:
                failure_counts["CROSSCHECK_MISMATCH"] = failure_counts.get("CROSSCHECK_MISMATCH", 0) + 1
            elif target not in candidates:
                failure_counts["CROSSCHECK_MISMATCH"] = failure_counts.get("CROSSCHECK_MISMATCH", 0) + 1
            else:
                depth = candidates.index(target)
                key = str(depth)
                depth_counts[key] = depth_counts.get(key, 0) + 1
            prov = vp.compute_provenance(db, sid, mid, int(seq), "local-db-regression")
            if prov.get("verified"):
                verified += 1
            else:
                code = prov.get("failure_code") or "PROTOCOL_ERROR"
                failure_counts[code] = failure_counts.get(code, 0) + 1
        summary.update({
            "total": total,
            "depth_counts": dict(sorted(depth_counts.items(), key=lambda kv: int(kv[0]))),
            "failure_counts": failure_counts,
            "missing_turn_id": missing_turn,
            "multipart_text": multipart,
            "non_text_parts": non_text,
            "provenance_verified": verified,
        })
    finally:
        conn.close()
    match = (
        not summary["failure_counts"]
        and summary["provenance_verified"] == summary["total"]
        and (expect_total is None or summary["total"] == expect_total)
        and (expect_depth0 is None or summary["depth_counts"].get("0", 0) == expect_depth0)
        and (expect_depth1 is None or summary["depth_counts"].get("1", 0) == expect_depth1)
    )
    summary["baseline_match"] = bool(match)
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="local DB provenance regression (aggregate only)")
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--max-strip-depth", type=int, default=3)
    ap.add_argument("--expect-total", type=int, default=None)
    ap.add_argument("--expect-depth0", type=int, default=None)
    ap.add_argument("--expect-depth1", type=int, default=None)
    args = ap.parse_args(argv)
    summary = run_local_db_regression(
        args.db, max_strip_depth=args.max_strip_depth,
        expect_total=args.expect_total, expect_depth0=args.expect_depth0, expect_depth1=args.expect_depth1,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if summary["baseline_match"] else 1


if __name__ == "__main__":
    sys.exit(main())

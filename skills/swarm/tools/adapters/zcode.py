"""Read-only ZCode SQLite adapter for user-message provenance extraction."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from pathlib import Path
from typing import Any

ADAPTER_ID = "zcode-sqlite-v1"
ADAPTER_VERSION = "1.0"
QUERY_ID = "extract_real_user_message"
SLASH_CMD_RE = re.compile(r"^/[A-Za-z0-9_./-]+\s+")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return unicodedata.normalize("NFC", text)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_hex(data: str | bytes) -> str:
    b = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(b).hexdigest()


def strip_one_cmd(text: str) -> str:
    m = SLASH_CMD_RE.match(text)
    if not m:
        return text
    return text[m.end():]


def candidate_quotes(normalized_quote: str, max_depth: int = 3) -> list[str]:
    candidates = [normalized_quote]
    cur = normalized_quote
    for _ in range(max_depth):
        nxt = strip_one_cmd(cur)
        if nxt == cur or not nxt:
            break
        candidates.append(nxt)
        cur = nxt
    return candidates


def connect_ro(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(str(path))
    uri = f"file:{path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def schema_fingerprint(conn: sqlite3.Connection) -> str:
    tables = {}
    for table in ("message", "part", "session_input"):
        cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        tables[table] = sorted(cols)
    payload = {"adapter_version": ADAPTER_VERSION, "tables": tables}
    return sha256_hex(canonical_json(payload))


def source_db_identity(db_path: str | Path, conn: sqlite3.Connection) -> dict[str, str]:
    path = Path(db_path).expanduser().resolve()
    return {
        "adapter_id": ADAPTER_ID,
        "db_path_sha256": sha256_hex(str(path)),
        "schema_fingerprint_sha256": schema_fingerprint(conn),
    }


def query_digest(session_id: str, message_id: str, sequence: int) -> str:
    return sha256_hex(canonical_json({
        "adapter_id": ADAPTER_ID,
        "query_id": QUERY_ID,
        "bind_params": {"session_id": session_id, "message_id": message_id, "sequence": sequence},
    }))


def _parse_json(text: Any) -> Any:
    if isinstance(text, (bytes, bytearray)):
        text = text.decode("utf-8", errors="replace")
    if not isinstance(text, str):
        return {}
    try:
        return json.loads(text)
    except Exception:
        return {}


def extract_user_message(db_path: str | Path, session_id: str, message_id: str, sequence: int) -> dict[str, Any]:
    """Read-only extraction with failure codes instead of exceptions for data issues."""
    result: dict[str, Any] = {
        "ok": False,
        "failure_code": None,
        "quote": None,
        "turn_id": None,
        "source_db_identity": None,
        "query_digest": query_digest(session_id, message_id, sequence),
    }
    try:
        conn = connect_ro(db_path)
    except Exception:
        result["failure_code"] = "DB_UNREADABLE"
        return result
    try:
        try:
            ident = source_db_identity(db_path, conn)
        except Exception:
            result["failure_code"] = "DB_UNREADABLE"
            return result
        result["source_db_identity"] = ident
        row = conn.execute(
            "SELECT id, session_id, sequence, data FROM message WHERE session_id=? AND id=? AND sequence=?",
            (session_id, message_id, sequence),
        ).fetchone()
        if not row:
            result["failure_code"] = "MESSAGE_NOT_FOUND"
            return result
        data = _parse_json(row[3])
        if data.get("role") != "user":
            result["failure_code"] = "NOT_REAL_USER"
            return result
        anchor = data.get("anchor") or {}
        if anchor.get("origin") != "realUser":
            result["failure_code"] = "NOT_REAL_USER"
            return result
        turn_id = anchor.get("turnId")
        result["turn_id"] = turn_id
        parts = conn.execute(
            "SELECT sequence, data FROM part WHERE message_id=? ORDER BY sequence ASC",
            (message_id,),
        ).fetchall()
        texts: list[str] = []
        for _, pdata_raw in parts:
            pdata = _parse_json(pdata_raw)
            if pdata.get("type") == "text" and isinstance(pdata.get("text"), str):
                texts.append(pdata["text"])
        if not texts:
            result["failure_code"] = "PART_MISSING"
            return result
        quote = normalize_text("\n".join(texts))
        result["quote"] = quote
        # crosscheck with session_input payload when promoted_message_id is present
        candidates = candidate_quotes(quote)
        rows = conn.execute(
            "SELECT payload FROM session_input WHERE promoted_message_id=? ORDER BY admitted_sequence ASC",
            (message_id,),
        ).fetchall()
        payload_text = None
        for (payload_raw,) in rows:
            payload = _parse_json(payload_raw)
            if isinstance(payload.get("text"), str):
                payload_text = normalize_text(payload["text"])
                break
        metadata = data.get("metadata") or {}
        intent = metadata.get("inputIntent") if isinstance(metadata, dict) else None
        intent_text = normalize_text(intent["text"]) if isinstance(intent, dict) and isinstance(intent.get("text"), str) else None
        if payload_text is not None:
            if payload_text not in candidates:
                result["failure_code"] = "CROSSCHECK_MISMATCH"
                return result
            if intent_text is not None and intent_text != payload_text:
                result["failure_code"] = "CROSSCHECK_MISMATCH"
                return result
        elif intent_text is not None:
            if intent_text not in candidates:
                result["failure_code"] = "CROSSCHECK_MISMATCH"
                return result
        result["ok"] = True
        return result
    except sqlite3.Error:
        result["failure_code"] = "DB_UNREADABLE"
        return result
    finally:
        conn.close()

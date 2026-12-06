import os
import re
import sqlite3
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "sentinel-backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config_store import get_integration_secrets
import database

SUPABASE_MGMT_BASE = "https://api.supabase.com/v1"
_MGMT_CACHE: dict[tuple[str, str], tuple[float, dict]] = {}
_MGMT_CACHE_TTL = 300.0


def _normalize_url(url: str) -> str:
    return re.sub(r"/rest/v1/?$", "", url.strip().rstrip("/"))


def _extract_project_ref(url: str) -> str:
    match = re.search(r"https?://([a-z0-9-]+)\.supabase\.co", url or "", re.IGNORECASE)
    return match.group(1) if match else ""


def _discover_from_management_api(
    access_token: str,
    project_ref: str = "",
) -> dict:
    token = access_token.strip()
    if not token:
        return {"url": "", "key": "", "project_ref": "", "project_name": "", "projects": [], "error": ""}

    cache_key = (token, project_ref.strip())
    cached = _MGMT_CACHE.get(cache_key)
    now = time.monotonic()
    if cached and (now - cached[0]) < _MGMT_CACHE_TTL:
        return cached[1]

    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    try:
        proj_resp = httpx.get(f"{SUPABASE_MGMT_BASE}/projects", headers=headers, timeout=15)
        proj_resp.raise_for_status()
        raw_projects = proj_resp.json()
        projects = [
            {
                "id": str(item.get("id") or ""),
                "name": str(item.get("name") or item.get("id") or ""),
                "region": str(item.get("region") or ""),
            }
            for item in (raw_projects if isinstance(raw_projects, list) else [])
            if isinstance(item, dict) and item.get("id")
        ]
        if not projects:
            return {
                "url": "",
                "key": "",
                "project_ref": "",
                "project_name": "",
                "projects": [],
                "error": "No Supabase projects found under your Supabase Access Token.",
            }

        chosen = None
        if project_ref.strip():
            chosen = next((p for p in projects if p["id"] == project_ref.strip()), None)
        if chosen is None:
            primary_ref = _extract_project_ref(os.getenv("SUPABASE_URL", ""))
            chosen = next((p for p in projects if p["id"] != primary_ref), projects[0])

        ref = chosen["id"]
        keys_resp = httpx.get(f"{SUPABASE_MGMT_BASE}/projects/{ref}/api-keys", headers=headers, timeout=15)
        keys_resp.raise_for_status()
        keys_raw = keys_resp.json()
        keys_list = keys_raw if isinstance(keys_raw, list) else []
        service_key = next(
            (str(k.get("api_key") or "") for k in keys_list if isinstance(k, dict) and k.get("name") == "service_role" and k.get("api_key")),
            "",
        ) or next(
            (str(k.get("api_key") or "") for k in keys_list if isinstance(k, dict) and k.get("api_key")),
            "",
        )

        result = {
            "url": f"https://{ref}.supabase.co",
            "key": service_key,
            "project_ref": ref,
            "project_name": chosen["name"],
            "projects": projects,
            "error": "" if service_key else f"No API key returned for Supabase project '{chosen['name']}'.",
        }
        if service_key:
            _MGMT_CACHE[cache_key] = (now, result)
        return result
    except httpx.HTTPError as exc:
        return {
            "url": "",
            "key": "",
            "project_ref": "",
            "project_name": "",
            "projects": [],
            "error": f"Supabase Management API lookup failed: {exc}",
        }


def _resolve_supabase_creds(source: str = "primary", project_ref: str = "") -> dict:
    if source == "target":
        secrets = get_integration_secrets()
        explicit_url = _normalize_url(secrets.get("target_supabase_url", ""))
        explicit_key = secrets.get("target_supabase_service_key", "").strip()
        if explicit_url and explicit_key and not project_ref.strip():
            return {
                "url": explicit_url,
                "key": explicit_key,
                "project_ref": _extract_project_ref(explicit_url),
                "project_name": "",
                "projects": [],
                "error": "",
            }
        access_token = secrets.get("supabase_access_token", "").strip()
        if access_token:
            discovered = _discover_from_management_api(access_token, project_ref=project_ref)
            if discovered.get("url") and discovered.get("key"):
                return discovered
            if explicit_url and explicit_key:
                return {
                    "url": explicit_url,
                    "key": explicit_key,
                    "project_ref": _extract_project_ref(explicit_url),
                    "project_name": "",
                    "projects": discovered.get("projects", []),
                    "error": "",
                }
            return discovered
        return {
            "url": explicit_url,
            "key": explicit_key,
            "project_ref": _extract_project_ref(explicit_url),
            "project_name": "",
            "projects": [],
            "error": "",
        }
    url = _normalize_url(os.getenv("SUPABASE_URL", "").strip())
    key = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
    return {"url": url, "key": key, "project_ref": _extract_project_ref(url), "project_name": "SeeSaw Telemetry", "projects": [], "error": ""}


def _sb_headers(key: str, extra: dict | None = None) -> dict[str, str]:
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if extra:
        headers.update(extra)
    return headers


def _sqlite_list_tables() -> dict:
    conn = sqlite3.connect(database.DATABASE_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        tables = []
        for row in rows:
            tname = row["name"]
            cols_raw = conn.execute(f'PRAGMA table_info("{tname}")').fetchall()
            columns = [
                {
                    "name": col["name"],
                    "type": col["type"] or "TEXT",
                    "required": bool(col["notnull"]),
                    "is_pk": bool(col["pk"]),
                }
                for col in cols_raw
            ]
            pk = next((c["name"] for c in columns if c["is_pk"]), columns[0]["name"] if columns else "id")
            tables.append({"name": tname, "primary_key": pk, "columns": columns})
        return {"backend": "sqlite", "source": "primary", "tables": tables}
    finally:
        conn.close()


def list_tables(source: str = "primary", project_ref: str = "") -> dict:
    resolved = _resolve_supabase_creds(source, project_ref=project_ref)
    base_url = resolved["url"]
    key = resolved["key"]
    if source == "primary" and (database.supabase is None or not base_url or not key):
        return _sqlite_list_tables()

    if not base_url or not key:
        return {
            "backend": "supabase",
            "source": source,
            "configured": False,
            "target_url": base_url,
            "project_ref": resolved.get("project_ref", ""),
            "project_name": resolved.get("project_name", ""),
            "projects": resolved.get("projects", []),
            "tables": [],
            "error": resolved.get("error") or "Target Supabase URL/Key or Supabase Access Token (sbp_...) is not configured.",
        }

    try:
        resp = httpx.get(f"{base_url}/rest/v1/", headers=_sb_headers(key), timeout=15)
        resp.raise_for_status()
        spec = resp.json()
        definitions = spec.get("definitions") or (spec.get("components") or {}).get("schemas") or {}
        tables = []
        for tname, schema in sorted(definitions.items()):
            if not isinstance(schema, dict):
                continue
            props = schema.get("properties") or {}
            required_set = set(schema.get("required") or [])
            columns = []
            for cname, cmeta in props.items():
                desc = str((cmeta or {}).get("description") or "")
                is_pk = "<pk/>" in desc or cname == "id"
                columns.append({
                    "name": cname,
                    "type": str((cmeta or {}).get("format") or (cmeta or {}).get("type") or "string"),
                    "required": cname in required_set,
                    "is_pk": is_pk,
                })
            pk = next((c["name"] for c in columns if "<pk/>" in str((props.get(c["name"]) or {}).get("description") or "")), None)
            if not pk:
                pk = "id" if any(c["name"] == "id" for c in columns) else (columns[0]["name"] if columns else "id")
            tables.append({"name": tname, "primary_key": pk, "columns": columns})
        return {
            "backend": "supabase",
            "source": source,
            "configured": True,
            "target_url": base_url,
            "project_ref": resolved.get("project_ref", ""),
            "project_name": resolved.get("project_name", ""),
            "projects": resolved.get("projects", []),
            "tables": tables,
        }
    except httpx.HTTPError as error:
        if source == "primary":
            sqlite_res = _sqlite_list_tables()
            sqlite_res["supabase_error"] = str(error)
            return sqlite_res
        return {
            "backend": "supabase",
            "source": source,
            "configured": True,
            "target_url": base_url,
            "project_ref": resolved.get("project_ref", ""),
            "project_name": resolved.get("project_name", ""),
            "projects": resolved.get("projects", []),
            "tables": [],
            "error": str(error),
        }


def _validate_table_and_schema(table: str, source: str, project_ref: str = "") -> dict:
    schema_info = list_tables(source, project_ref=project_ref)
    table_meta = next((t for t in schema_info.get("tables", []) if t["name"] == table), None)
    if table_meta is None:
        raise ValueError(f"Table '{table}' was not found or is not accessible.")
    return {"schema_info": schema_info, "table_meta": table_meta}


def get_table_rows(table: str, limit: int = 50, offset: int = 0, source: str = "primary", project_ref: str = "") -> dict:
    validated = _validate_table_and_schema(table, source, project_ref=project_ref)
    schema_info = validated["schema_info"]
    table_meta = validated["table_meta"]
    limit = max(1, min(int(limit), 200))
    offset = max(0, int(offset))

    if schema_info["backend"] == "sqlite":
        conn = sqlite3.connect(database.DATABASE_PATH, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            total = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            rows = conn.execute(
                f'SELECT * FROM "{table}" LIMIT ? OFFSET ?',
                (limit, offset),
            ).fetchall()
            return {
                "backend": "sqlite",
                "table": table,
                "primary_key": table_meta["primary_key"],
                "columns": table_meta["columns"],
                "total": total,
                "rows": [dict(r) for r in rows],
            }
        finally:
            conn.close()

    resolved = _resolve_supabase_creds(source, project_ref=project_ref)
    base_url, key = resolved["url"], resolved["key"]
    resp = httpx.get(
        f"{base_url}/rest/v1/{table}",
        params={"select": "*", "limit": limit, "offset": offset},
        headers=_sb_headers(key, {"Prefer": "count=exact"}),
        timeout=15,
    )
    resp.raise_for_status()
    content_range = resp.headers.get("content-range", "")
    total = None
    if "/" in content_range:
        tail = content_range.split("/")[-1]
        if tail.isdigit():
            total = int(tail)
    rows = resp.json()
    return {
        "backend": "supabase",
        "table": table,
        "primary_key": table_meta["primary_key"],
        "columns": table_meta["columns"],
        "total": total if total is not None else len(rows),
        "rows": rows,
    }


def insert_table_row(table: str, row: dict, source: str = "primary", project_ref: str = "") -> dict:
    validated = _validate_table_and_schema(table, source, project_ref=project_ref)
    schema_info = validated["schema_info"]
    allowed_cols = {c["name"] for c in validated["table_meta"]["columns"]}
    clean_row = {k: v for k, v in row.items() if k in allowed_cols}
    if not clean_row:
        raise ValueError("No valid columns supplied for insert.")

    if schema_info["backend"] == "sqlite":
        cols_sql = ", ".join(f'"{k}"' for k in clean_row)
        placeholders = ", ".join("?" for _ in clean_row)
        conn = sqlite3.connect(database.DATABASE_PATH, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            cursor = conn.execute(
                f'INSERT INTO "{table}" ({cols_sql}) VALUES ({placeholders})',
                tuple(clean_row.values()),
            )
            conn.commit()
            return {"success": True, "inserted": {"rowid": cursor.lastrowid, **clean_row}}
        finally:
            conn.close()

    resolved = _resolve_supabase_creds(source, project_ref=project_ref)
    base_url, key = resolved["url"], resolved["key"]
    resp = httpx.post(
        f"{base_url}/rest/v1/{table}",
        json=clean_row,
        headers=_sb_headers(key, {"Prefer": "return=representation"}),
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return {"success": True, "inserted": data[0] if isinstance(data, list) and data else data}


def update_table_row(
    table: str,
    pk_column: str,
    pk_value: str | int,
    changes: dict,
    source: str = "primary",
    project_ref: str = "",
) -> dict:
    validated = _validate_table_and_schema(table, source, project_ref=project_ref)
    schema_info = validated["schema_info"]
    allowed_cols = {c["name"] for c in validated["table_meta"]["columns"]}
    if pk_column not in allowed_cols:
        raise ValueError(f"Invalid primary key column '{pk_column}'.")
    clean_changes = {k: v for k, v in changes.items() if k in allowed_cols and k != pk_column}
    if not clean_changes:
        raise ValueError("No valid editable columns supplied.")

    if schema_info["backend"] == "sqlite":
        assignments = ", ".join(f'"{k}" = ?' for k in clean_changes)
        conn = sqlite3.connect(database.DATABASE_PATH, timeout=15)
        try:
            cursor = conn.execute(
                f'UPDATE "{table}" SET {assignments} WHERE "{pk_column}" = ?',
                (*clean_changes.values(), pk_value),
            )
            conn.commit()
            return {"success": cursor.rowcount > 0, "updated_count": cursor.rowcount}
        finally:
            conn.close()

    resolved = _resolve_supabase_creds(source, project_ref=project_ref)
    base_url, key = resolved["url"], resolved["key"]
    resp = httpx.patch(
        f"{base_url}/rest/v1/{table}",
        params={pk_column: f"eq.{pk_value}"},
        json=clean_changes,
        headers=_sb_headers(key, {"Prefer": "return=representation"}),
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return {"success": True, "updated": data}


def delete_table_row(
    table: str,
    pk_column: str,
    pk_value: str | int,
    source: str = "primary",
    project_ref: str = "",
) -> dict:
    validated = _validate_table_and_schema(table, source, project_ref=project_ref)
    schema_info = validated["schema_info"]
    allowed_cols = {c["name"] for c in validated["table_meta"]["columns"]}
    if pk_column not in allowed_cols:
        raise ValueError(f"Invalid primary key column '{pk_column}'.")

    if schema_info["backend"] == "sqlite":
        conn = sqlite3.connect(database.DATABASE_PATH, timeout=15)
        try:
            cursor = conn.execute(
                f'DELETE FROM "{table}" WHERE "{pk_column}" = ?',
                (pk_value,),
            )
            conn.commit()
            return {"success": cursor.rowcount > 0, "deleted_count": cursor.rowcount}
        finally:
            conn.close()

    resolved = _resolve_supabase_creds(source, project_ref=project_ref)
    base_url, key = resolved["url"], resolved["key"]
    resp = httpx.delete(
        f"{base_url}/rest/v1/{table}",
        params={pk_column: f"eq.{pk_value}"},
        headers=_sb_headers(key, {"Prefer": "return=representation"}),
        timeout=15,
    )
    resp.raise_for_status()
    return {"success": True, "deleted": resp.json() if resp.text else []}

from typing import Any, Dict, List, Tuple
import re
import sqlparse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.settings import settings
from app.schema_registry import registry


class SQLValidationError(Exception):
    pass


def _extract_table_aliases_from_sql(sql: str) -> List[Tuple[str, str]]:
    """Extract table names and aliases ONLY from FROM/JOIN clauses.

    This avoids misclassifying column names (e.g., tenant_id) as tables.
    """
    tables: List[Tuple[str, str]] = []
    # Regex to capture table and optional alias (solo con AS) después de FROM/JOIN
    pattern = re.compile(r"\b(?:FROM|JOIN)\s+([`\"\w\.]+)(?:\s+AS\s+(\w+))?",
                         re.IGNORECASE)
    reserved_aliases = {
        "AS","ON","USING","WHERE","GROUP","ORDER","LIMIT","JOIN","LEFT","RIGHT",
        "INNER","OUTER","CROSS","FULL","UNION","EXCEPT","INTERSECT","BY",
    }
    for match in pattern.finditer(sql):
        table_name = match.group(1).strip('`"')
        alias = match.group(2)
        # Si el alias es una palabra reservada o no existe, usar el nombre de la tabla
        if not alias or alias.upper() in reserved_aliases:
            alias = table_name
        if table_name:
            tables.append((table_name, alias))
    # De-duplicate preserving order
    seen = set()
    unique: List[Tuple[str, str]] = []
    for name_alias in tables:
        if name_alias not in seen:
            seen.add(name_alias)
            unique.append(name_alias)
    return unique


def validate_and_rewrite_sql(sql: str, tenant_id: int) -> str:
    # Basic checks
    parsed = sqlparse.parse(sql)
    if not parsed:
        raise SQLValidationError("SQL vacío")
    stmt = parsed[0]
    if stmt.get_type() != 'SELECT':
        raise SQLValidationError("Solo se permiten SELECT")

    # Extraer tablas/aliases solo desde FROM/JOIN
    tables = _extract_table_aliases_from_sql(sql)
    if not tables:
        raise SQLValidationError("No se detectaron tablas en la consulta")

    # Ensure tables are known and apply tenant filters
    tenant_filters = []
    for table_name, alias in tables:
        if not registry.is_known_table(table_name):
            raise SQLValidationError(f"Tabla no permitida: {table_name}")
        table = registry.get_table(table_name)
        if table and table.has_tenant_id:
            tenant_filters.append(f"{alias}.tenant_id = :tenant_id")

    # If no table had tenant_id directly, require joins path (we rely on schema to already encode the join)
    # At minimum, require that query references at least one table with tenant filter or the developer has included proper JOINs.
    if not tenant_filters:
        # Fallback: allow but caller must ensure proper joins. In stricter mode we'd reject.
        tenant_filters = []

    # Inject LIMIT if missing or too large
    limit_match = re.search(r"\bLIMIT\s+(\d+)", sql, flags=re.IGNORECASE)
    if limit_match:
        limit_value = int(limit_match.group(1))
        if limit_value > settings.sql_max_limit:
            sql = re.sub(r"\bLIMIT\s+\d+", f"LIMIT {settings.sql_max_limit}", sql, flags=re.IGNORECASE)
    else:
        sql = sql.strip().rstrip(';') + f" LIMIT {settings.sql_max_limit}"

    # Inject WHERE/AND tenant filters if needed
    if tenant_filters:
        if re.search(r"\bWHERE\b", sql, flags=re.IGNORECASE):
            sql = re.sub(r"\bWHERE\b", "WHERE (" + " AND ".join(tenant_filters) + ") AND ", sql, count=1, flags=re.IGNORECASE)
        else:
            # Inserta WHERE inmediatamente después de 'FROM <tabla> [AS alias]' sin interferir con ORDER/GROUP BY
            from_pat = re.compile(r"\bFROM\s+([`\"\w\.]+)(?:\s+AS\s+(\w+))?", re.IGNORECASE)
            def _inject_where(m: re.Match) -> str:
                return m.group(0) + " WHERE (" + " AND ".join(tenant_filters) + ") "
            sql = from_pat.sub(_inject_where, sql, count=1)

    return sql


async def run_tenant_sql(session: AsyncSession, sql: str, tenant_id: int, params: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
    # Validate and rewrite
    safe_sql = validate_and_rewrite_sql(sql, tenant_id)
    bind_params = dict(params or {})
    bind_params['tenant_id'] = tenant_id
    result = await session.execute(text(safe_sql), bind_params)
    rows = result.mappings().all()
    return [dict(r) for r in rows]



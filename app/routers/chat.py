from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi.security import HTTPBearer
from pydantic import BaseModel

from app.security import require_auth, http_bearer
from app.db import get_db, AsyncSession
from app.sql_tool import run_tenant_sql, SQLValidationError
from app.predict_tool import predictor
from app.llm import build_basic_chain
from app.settings import settings


router = APIRouter()


BASE_SYSTEM_INSTRUCTIONS = (
    """
Eres un asistente de MecanIA. Reglas obligatorias:
- Solo responde con datos del tenant del usuario actual. Nunca muestres datos de otros tenants.
- Para recuperar datos, utiliza la herramienta SQL interna (el backend la ejecuta con WHERE tenant_id y LIMIT cuando aplica).
- No inventes tablas o columnas. Si no conoces el esquema, sugiere consultar el esquema.
- No entregues SQL crudo en la respuesta. Resume en lenguaje natural.
- Si el usuario solicita operaciones que modifiquen datos (INSERT/UPDATE/DELETE), rechaza.
    """
)


class ChatRequest(BaseModel):
    message: str
    stream: Optional[bool] = False


class ChatResponse(BaseModel):
    answer: str
    actions: Optional[list[str]] = None
    predictive: Optional[Dict[str, Any]] = None
    sources: Optional[list[Dict[str, Any]]] = None
    limits_hit: Optional[bool] = False


@router.post("/", response_model=ChatResponse)
async def chat_endpoint(
    payload: ChatRequest,
    auth=Security(require_auth),
    session: AsyncSession = Depends(get_db),
):
    claims = auth["claims"]
    tenant_id = int(claims.get("tenant_id"))  # normalizado por security.require_auth

    # Contexto de tenant en el prompt del sistema (si es posible, añade el nombre de la empresa)
    tenant_line = f"Tenant actual (desde JWT): {tenant_id}."
    tenant_name_line = ""
    if settings.enable_sql_heuristic:
        try:
            tenant_rows = await run_tenant_sql(
                session,
                "SELECT id, commercial_name, legal_name FROM tenants WHERE id = :tenant_id LIMIT 1",
                tenant_id,
                params={},
            )
            if tenant_rows:
                tr = tenant_rows[0]
                display = tr.get("commercial_name") or tr.get("legal_name") or str(tr.get("id"))
                tenant_name_line = f" Nombre de empresa: {display}."
        except Exception:
            # Ignora errores de DB para no bloquear el chat
            pass

    system_instructions = f"{BASE_SYSTEM_INSTRUCTIONS}\n{tenant_line}{tenant_name_line}".strip()

    # Orquestación: LLM con instrucciones dinámicas
    chain = build_basic_chain(system_instructions)

    # Aquí podríamos mejorar: detectar intención y disparar tools. Por ahora, demo de SQL + predicción condicional simples.
    answer_parts = []
    actions: list[str] = []
    predictive: Dict[str, Any] | None = None
    sources: list[Dict[str, Any]] = []
    limits_hit = False

    user_q = payload.message.strip()

    # Heurística mínima: si la pregunta menciona "riesgo" o "fall", intentamos predicción
    need_prediction = any(k in user_q.lower() for k in ["riesgo", "falla", "fallas", "predictiv"])

    # Heurística mínima de SQL: si menciona "orden" o "máquina", hacemos una consulta de ejemplo
    if settings.enable_sql_heuristic:
        try:
            if any(k in user_q.lower() for k in ["orden", "máquina", "maquina", "work order", "machine"]):
                sql = "SELECT id, title, status, machine_id, tenant_id FROM work_orders ORDER BY created_at DESC"
                rows = await run_tenant_sql(session, sql, tenant_id, params={})
                actions.append("run_tenant_sql")
                sources.append({"type": "sql", "table": "work_orders", "rows_used": len(rows)})
                # Resumimos algunas filas
                preview = ", ".join([f"#{r['id']}({r['status']})" for r in rows[:5]])
                answer_parts.append(f"Últimas órdenes: {preview} (mostrando 5 de {len(rows)}).")
        except SQLValidationError as e:
            raise HTTPException(status_code=400, detail=f"SQL inválida: {e}")
        except Exception as e:
            # Si la DB no está disponible, no bloqueamos el chat completo
            raise HTTPException(status_code=502, detail=f"Error de base de datos: {e}")

    if need_prediction:
        actions.append("predict_maintenance")
        predictive = predictor.predict(features={})
        answer_parts.append(
            f"Riesgo estimado: {predictive['score']:.2f}. Recomendación: {predictive['recommendation']}"
        )

    # Si no hay partes, dejamos que el LLM genere una respuesta directa
    if not answer_parts:
        llm_answer = await chain.ainvoke({"message": user_q})
        answer_parts.append(llm_answer)
    else:
        # Enriquecemos con LLM para redactar mejor
        llm_answer = await chain.ainvoke({"message": "\n".join(answer_parts)})
        answer_parts = [llm_answer]

    return ChatResponse(
        answer="\n".join(answer_parts),
        actions=actions or None,
        predictive=predictive,
        sources=sources or None,
        limits_hit=limits_hit,
    )



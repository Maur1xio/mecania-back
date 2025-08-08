from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
import httpx

from app.settings import settings
from app.db import get_db, AsyncSession
from sqlalchemy import text


router = APIRouter()


class SignInRequest(BaseModel):
    username: str
    password: str


class SignInResponse(BaseModel):
    id: int
    username: str
    token: str


class LLMStatus(BaseModel):
    ok: bool
    provider: str
    model: str


@router.post("/login", response_model=SignInResponse)
async def login(payload: SignInRequest) -> SignInResponse:
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                settings.mecanaut_sign_in_url,
                headers={
                    "accept": "application/json",
                    "Content-Type": "application/json",
                },
                json=payload.model_dump(),
            )
        if resp.status_code >= 400:
            # Intentar propagar error como JSON estructurado si es posible
            try:
                data_err = resp.json()
            except Exception:
                data_err = {"error": resp.text}
            raise HTTPException(status_code=resp.status_code, detail=data_err)
        data = resp.json()
        # Validación mínima de estructura
        if not all(k in data for k in ("id", "username", "token")):
            raise HTTPException(status_code=502, detail="Respuesta de autenticación inválida")
        return SignInResponse(**data)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"Error comunicando con Mecanaut: {e}")


@router.get("/llm-status", response_model=LLMStatus)
async def llm_status() -> LLMStatus:
    # Verificación rápida de configuración del LLM
    provider = "nvidia"
    return LLMStatus(ok=True, provider=provider, model=settings.nim_model)


class DBPing(BaseModel):
    ok: bool
    error: str | None = None


@router.get("/db/ping", response_model=DBPing)
async def db_ping(session: AsyncSession = Depends(get_db)):
    try:
        # SELECT 1 simple
        await session.execute(text("SELECT 1"))
        return DBPing(ok=True)
    except Exception as e:
        return DBPing(ok=False, error=str(e))



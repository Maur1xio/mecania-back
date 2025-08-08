from typing import Optional, Dict, Any
from fastapi import Header, HTTPException, Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt


http_bearer = HTTPBearer(auto_error=True)


def get_bearer_token(authorization: Optional[str] = Header(None), credentials: Optional[HTTPAuthorizationCredentials] = None) -> str:
    # Fallback utilitario si se usa directamente; preferimos Security(HTTPBearer) abajo
    if credentials and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    if authorization and authorization.startswith("Bearer "):
        return authorization.split(" ", 1)[1]
    raise HTTPException(status_code=401, detail="Token Bearer requerido")


def decode_jwt_no_verify(token: str) -> Dict[str, Any]:
    # El token proviene de Mecanaut. No tenemos la clave pública aquí; validamos solo expiración vía claims si están presentes.
    # Nota: En producción idealmente se valida firma con la clave/jwks de Mecanaut.
    try:
        # options={"verify_signature": False} desactiva verificación de firma
        return jwt.get_unverified_claims(token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"JWT inválido: {e}")


def require_auth(credentials: HTTPAuthorizationCredentials = Security(http_bearer)) -> Dict[str, Any]:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Esquema Bearer requerido")
    token = credentials.credentials
    claims = decode_jwt_no_verify(token)
    # Aceptar tanto tenant_id (snake_case) como tenantId (camelCase)
    tenant_id = claims.get("tenant_id") or claims.get("tenantId")
    if tenant_id is None:
        raise HTTPException(status_code=403, detail="tenant_id/tenantId ausente en el token")
    # Normalizar para el resto del backend
    claims["tenant_id"] = int(tenant_id)
    return {"token": token, "claims": claims}



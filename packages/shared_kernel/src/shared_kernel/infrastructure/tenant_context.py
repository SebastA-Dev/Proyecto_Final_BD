"""
Manejo de Contexto Multi-Tenant concurrente con contextvars.
"""
import contextvars
from typing import Optional

_tenant_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("tenant_id", default=None)
_sede_var: contextvars.ContextVar[Optional[int]] = contextvars.ContextVar("sede_id", default=None)
_user_role_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("user_role", default=None)

def set_current_tenant(tenant_id: str) -> None:
    _tenant_var.set(tenant_id)

def get_current_tenant() -> Optional[str]:
    return _tenant_var.get()

def clear_current_tenant() -> None:
    _tenant_var.set(None)

def set_current_sede(sede_id: int) -> None:
    _sede_var.set(sede_id)

def get_current_sede() -> Optional[int]:
    return _sede_var.get()

def clear_current_sede() -> None:
    _sede_var.set(None)

def set_current_role(role: str) -> None:
    _user_role_var.set(role)

def get_current_role() -> Optional[str]:
    return _user_role_var.get()

def clear_current_role() -> None:
    _user_role_var.set(None)

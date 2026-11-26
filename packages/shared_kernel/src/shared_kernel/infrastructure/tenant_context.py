"""
Manejo de Contexto Multi-Tenant y propagación de token JWT concurrente con contextvars.
"""
import contextvars
from typing import Optional

_tenant_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("tenant_id", default=None)
_sede_var: contextvars.ContextVar[Optional[int]] = contextvars.ContextVar("sede_id", default=None)
_user_role_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("user_role", default=None)
_token_var: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("auth_token", default=None)


def set_current_tenant(tenant_id: Optional[str]) -> None:
    _tenant_var.set(tenant_id)


def get_current_tenant() -> Optional[str]:
    return _tenant_var.get()


def clear_current_tenant() -> None:
    _tenant_var.set(None)


def set_current_sede(sede_id: Optional[int]) -> None:
    _sede_var.set(sede_id)


def get_current_sede() -> Optional[int]:
    return _sede_var.get()


def clear_current_sede() -> None:
    _sede_var.set(None)


def set_current_role(role: Optional[str]) -> None:
    _user_role_var.set(role)


def get_current_role() -> Optional[str]:
    return _user_role_var.get()


def clear_current_role() -> None:
    _user_role_var.set(None)


def set_current_token(token: Optional[str]) -> None:
    _token_var.set(token)


def get_current_token() -> Optional[str]:
    return _token_var.get()


def clear_current_token() -> None:
    _token_var.set(None)

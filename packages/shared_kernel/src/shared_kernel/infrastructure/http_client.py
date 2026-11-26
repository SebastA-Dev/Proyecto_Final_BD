"""
Cliente HTTP síncrono ligero para comunicación inter-microservicio en la red Docker/EC2
usando las variables *_SERVICE_URL.
"""
import json
import os
from typing import Any, Dict, List, Optional, Tuple, Union
from urllib import error, request

from .tenant_context import get_current_tenant, get_current_token


class ServiceHttpClient:
    """Cliente HTTP inter-servicio basado en urllib.request (cero dependencias extra)."""

    def is_configured(self, env_var: str) -> bool:
        return bool(os.environ.get(env_var, "").strip())

    def request(
        self,
        env_var: str,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        timeout: float = 5.0,
    ) -> Tuple[int, Optional[Union[Dict[str, Any], List[Any]]]]:
        base_url = os.environ.get(env_var, "").strip()
        if not base_url:
            raise RuntimeError(f"La variable de entorno {env_var} no está configurada.")

        url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
        headers: Dict[str, str] = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Tenant-ID": get_current_tenant() or "default-tenant",
        }
        token = get_current_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"

        data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = request.Request(url=url, data=data_bytes, headers=headers, method=method.upper())

        try:
            with request.urlopen(req, timeout=timeout) as resp:
                raw_body = resp.read().decode("utf-8")
                parsed = json.loads(raw_body) if raw_body else None
                return resp.status, parsed
        except error.HTTPError as exc:
            raw_err = exc.read().decode("utf-8")
            try:
                parsed_err = json.loads(raw_err) if raw_err else {"error": str(exc)}
            except ValueError:
                parsed_err = {"error": raw_err or str(exc)}
            return exc.code, parsed_err
        except (error.URLError, TimeoutError, OSError) as exc:
            return 503, {"error": str(exc)}

    def get(
        self, env_var: str, path: str, timeout: float = 5.0
    ) -> Tuple[int, Optional[Union[Dict[str, Any], List[Any]]]]:
        return self.request(env_var, "GET", path, payload=None, timeout=timeout)

    def post(
        self, env_var: str, path: str, payload: Dict[str, Any], timeout: float = 5.0
    ) -> Tuple[int, Optional[Union[Dict[str, Any], List[Any]]]]:
        return self.request(env_var, "POST", path, payload=payload, timeout=timeout)

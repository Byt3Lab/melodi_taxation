from __future__ import annotations

from typing import Any

from core.routing import Request, Response
from core.routing.decorator import require_permission
from modules.melodi_taxation.config import TaxationConfig
from modules.melodi_taxation.services import TaxationError, TaxationService


class TaxationAPIController:
    """Contrôleur API REST JSON autonome pour `melodi_taxation`."""

    @staticmethod
    def _get_service(request: Request) -> TaxationService:
        module = getattr(request, "module", None) or request.app.module_manager.modules.get("melodi_taxation")
        if module and getattr(module, "tax_service", None):
            return module.tax_service
        return TaxationService(module)

    @staticmethod
    async def _read_json(request: Request) -> dict[str, Any]:
        if hasattr(request, "get_json"):
            data = request.get_json()
            if hasattr(data, "__await__"):
                data = await data
            return data if isinstance(data, dict) else {}
        data = getattr(request, "json", None)
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _query(request: Request) -> dict[str, Any]:
        return getattr(request, "args", None) or getattr(request, "query", None) or {}

    @staticmethod
    def _parse_pagination(q: dict[str, Any]) -> tuple[int, int]:
        try:
            limit = int(q.get("limit", TaxationConfig.DEFAULT_LIMIT))
        except (TypeError, ValueError):
            limit = TaxationConfig.DEFAULT_LIMIT
        try:
            offset = int(q.get("offset", 0))
        except (TypeError, ValueError):
            offset = 0
        return limit, offset

    @staticmethod
    def _parse_bool(val: Any, default: bool = False) -> bool:
        if val is None:
            return default
        if isinstance(val, bool):
            return val
        return str(val).strip().lower() in {"1", "true", "yes", "on"}

    @staticmethod
    def _error_response(response: Response, exc: Exception):
        if isinstance(exc, TaxationError):
            return response.render_json(
                {"success": False, "error": {"code": exc.code, "message": exc.message, "details": exc.details}},
                status_code=exc.status_code,
            )
        return response.render_json(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(exc)}},
            status_code=500,
        )

    @staticmethod
    @require_permission("melodi_taxation.taxation:read")
    async def stats(request: Request, response: Response):
        try:
            data = await TaxationAPIController._get_service(request).get_stats()
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    # ─── Taxes ─────────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_taxation.taxation:read")
    async def list_taxes(request: Request, response: Response):
        try:
            q = TaxationAPIController._query(request)
            limit, offset = TaxationAPIController._parse_pagination(q)
            res = await TaxationAPIController._get_service(request).list_taxes(
                search=q.get("search") or q.get("q") or None,
                scope=q.get("scope") or None,
                country_code=q.get("country_code") or None,
                source_module=q.get("source_module") or None,
                active_only=TaxationAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_taxation.taxation:read")
    async def get_tax(request: Request, response: Response):
        try:
            raw_id = request.params.get("tax_id") or TaxationAPIController._query(request).get("tax_id")
            code = TaxationAPIController._query(request).get("code")
            data = await TaxationAPIController._get_service(request).get_tax(
                tax_id=int(raw_id) if raw_id else None, code=code
            )
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_taxation.taxation:write")
    async def save_tax(request: Request, response: Response):
        try:
            body = await TaxationAPIController._read_json(request)
            raw_override = request.params.get("tax_id")
            override = int(raw_override) if raw_override is not None else None
            data = await TaxationAPIController._get_service(request).save_tax(body, tax_id_override=override)
            return response.render_json({"success": True, "data": data}, status_code=200 if override else 201)
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_taxation.taxation:write")
    async def delete_tax(request: Request, response: Response):
        try:
            q = TaxationAPIController._query(request)
            raw_id = request.params.get("tax_id") or q.get("tax_id") or q.get("id")
            if not raw_id:
                return response.render_json(
                    {"success": False, "error": {"code": "VALIDATION_FAILED", "message": "tax_id requis"}},
                    status_code=400,
                )
            data = await TaxationAPIController._get_service(request).delete_tax(int(raw_id))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    # ─── Tax Zones ─────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_taxation.taxation:read")
    async def list_zones(request: Request, response: Response):
        try:
            q = TaxationAPIController._query(request)
            limit, offset = TaxationAPIController._parse_pagination(q)
            res = await TaxationAPIController._get_service(request).list_zones(
                search=q.get("search") or q.get("q") or None,
                source_module=q.get("source_module") or None,
                active_only=TaxationAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_taxation.taxation:write")
    async def save_zone(request: Request, response: Response):
        try:
            body = await TaxationAPIController._read_json(request)
            raw_override = request.params.get("zone_id")
            override = int(raw_override) if raw_override is not None else None
            data = await TaxationAPIController._get_service(request).save_zone(body, zone_id_override=override)
            return response.render_json({"success": True, "data": data}, status_code=200 if override else 201)
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_taxation.taxation:write")
    async def delete_zone(request: Request, response: Response):
        try:
            q = TaxationAPIController._query(request)
            raw_id = request.params.get("zone_id") or q.get("zone_id") or q.get("id")
            if not raw_id:
                return response.render_json(
                    {"success": False, "error": {"code": "VALIDATION_FAILED", "message": "zone_id requis"}},
                    status_code=400,
                )
            data = await TaxationAPIController._get_service(request).delete_zone(int(raw_id))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    # ─── Tax Rules ─────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_taxation.taxation:read")
    async def list_rules(request: Request, response: Response):
        try:
            q = TaxationAPIController._query(request)
            limit, offset = TaxationAPIController._parse_pagination(q)
            res = await TaxationAPIController._get_service(request).list_rules(
                tax_zone_id=int(q["tax_zone_id"]) if q.get("tax_zone_id") else None,
                tax_id=int(q["tax_id"]) if q.get("tax_id") else None,
                scope=q.get("scope") or None,
                source_module=q.get("source_module") or None,
                active_only=TaxationAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_taxation.taxation:write")
    async def save_rule(request: Request, response: Response):
        try:
            body = await TaxationAPIController._read_json(request)
            raw_override = request.params.get("rule_id")
            override = int(raw_override) if raw_override is not None else None
            data = await TaxationAPIController._get_service(request).save_rule(body, rule_id_override=override)
            return response.render_json({"success": True, "data": data}, status_code=200 if override else 201)
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_taxation.taxation:write")
    async def delete_rule(request: Request, response: Response):
        try:
            q = TaxationAPIController._query(request)
            raw_id = request.params.get("rule_id") or q.get("rule_id") or q.get("id")
            if not raw_id:
                return response.render_json(
                    {"success": False, "error": {"code": "VALIDATION_FAILED", "message": "rule_id requis"}},
                    status_code=400,
                )
            data = await TaxationAPIController._get_service(request).delete_rule(int(raw_id))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    # ─── Calculate & Seed ──────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_taxation.taxation:read")
    async def calculate(request: Request, response: Response):
        try:
            body = await TaxationAPIController._read_json(request)
            data = await TaxationAPIController._get_service(request).calculate_taxes(body)
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_taxation.taxation:write")
    async def seed_defaults(request: Request, response: Response):
        try:
            data = await TaxationAPIController._get_service(request).seed_defaults()
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return TaxationAPIController._error_response(response, exc)

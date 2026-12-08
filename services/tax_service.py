"""
modules/melodi_taxation/services/tax_service.py
===============================================
Service métier autonome du moteur fiscal MELODI.
- Calcul fiscal exact (`Decimal`) : HT → TTC, TTC → HT, pourcentage & montant fixe, règles par zone/pays/catégorie.
- Suppressions atomiques avec `tax.before_delete`, `tax_zone.before_delete`, `tax_rule.before_delete`.
- Traçabilité `source_module` complète.
"""
from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from modules.melodi_taxation.config import TaxationConfig
from modules.melodi_taxation.repositories.tax_repository import TaxRepository


DEFAULT_TAXES: list[dict[str, Any]] = [
    {"code": "TVA_CMR_1925", "name": "TVA Cameroun (19,25 %)", "description": "TVA 17,5 % + Centimes Additionnels Communaux (10 %)", "rate": Decimal("19.2500"), "tax_type": "percentage", "scope": "both", "country_code": "CMR", "is_default": True},
    {"code": "TVA_18", "name": "TVA Standard (18 %)", "description": "Taux standard zone UEMOA / CEMAC", "rate": Decimal("18.0000"), "tax_type": "percentage", "scope": "both", "country_code": None, "is_default": False},
    {"code": "TVA_20", "name": "TVA Normale (20 %)", "description": "Taux normal Europe (France)", "rate": Decimal("20.0000"), "tax_type": "percentage", "scope": "both", "country_code": "FRA", "is_default": False},
    {"code": "TVA_REDUITE_55", "name": "TVA Réduite (5,5 %)", "description": "Produits de première nécessité / culture", "rate": Decimal("5.5000"), "tax_type": "percentage", "scope": "sales", "country_code": None, "is_default": False},
    {"code": "EXONERE_0", "name": "Exonéré de TVA (0 %)", "description": "Opérations exonérées ou export", "rate": Decimal("0.0000"), "tax_type": "percentage", "scope": "both", "country_code": None, "is_default": False},
    {"code": "TIMBRE_1000", "name": "Droit de timbre fixe (1 000)", "description": "Timbre fiscal fixe par document", "rate": Decimal("1000.0000"), "tax_type": "fixed", "scope": "sales", "country_code": "CMR", "is_default": False},
]

DEFAULT_ZONES: list[dict[str, Any]] = [
    {"code": "CEMAC", "name": "Zone Fiscale CEMAC", "description": "Cameroun, Gabon, Congo, Tchad, RCA, Guinée Équatoriale", "country_codes": ["CMR", "GAB", "COG", "TCD", "CAF", "GNQ"]},
    {"code": "UEMOA", "name": "Zone Fiscale UEMOA", "description": "Côte d'Ivoire, Sénégal, Bénin, Togo", "country_codes": ["CIV", "SEN", "BEN", "TGO"]},
    {"code": "EXPORT", "name": "Export / Hors zone", "description": "Opérations à l'exportation exonérées", "country_codes": ["FRA", "BEL", "CHE", "CAN"]},
]


class TaxationError(Exception):
    status_code = 400
    code = "TAXATION_ERROR"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details or {}


class TaxationValidationError(TaxationError):
    status_code = 400
    code = "VALIDATION_FAILED"


class TaxationNotFoundError(TaxationError):
    status_code = 404
    code = "NOT_FOUND"


class TaxationVetoError(TaxationError):
    status_code = 409
    code = "DELETE_RESTRICTED"


class TaxationService:
    def __init__(self, module: Any) -> None:
        self.module = module
        self.repo = TaxRepository(module)

    async def _emit_event(self, event_name: str, payload: dict[str, Any]) -> None:
        try:
            await self.module.notify_event_listener(event_name, payload)
        except Exception:
            pass
        event_bus = getattr(getattr(self.module, "app", None), "event_bus", None)
        if event_bus and hasattr(event_bus, "publish"):
            try:
                await event_bus.publish(self.module.dirname, event_name, payload)
            except Exception:
                pass

    async def _run_before_delete(self, hook_name: str, entity: Any, entity_id: Any, session: Any) -> None:
        payload = {
            "entity": entity,
            "entity_id": entity_id,
            "session": session,
            "allowed": True,
            "reason": None,
        }
        result = await self.module.execute_filter(hook_name, payload)
        if isinstance(result, dict) and result.get("allowed", True) is False:
            raise TaxationVetoError(
                result.get("reason")
                or "Suppression refusée : cet élément fiscal est référencé par un autre module."
            )

    # ─── Stats ─────────────────────────────────────────────────────────────────

    async def get_stats(self) -> dict[str, int]:
        return await self.repo.get_stats()

    # ─── Taxes CRUD ────────────────────────────────────────────────────────────

    async def list_taxes(
        self,
        *,
        search: str | None = None,
        scope: str | None = None,
        country_code: str | None = None,
        source_module: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_taxes(
            search=search,
            scope=scope,
            country_code=country_code,
            source_module=source_module,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )
        return {"items": [t.to_dict() for t in items], "total": total}

    async def get_tax(self, *, tax_id: int | None = None, code: str | None = None) -> dict[str, Any]:
        obj = None
        if tax_id is not None:
            obj = await self.repo.get_tax(int(tax_id))
        elif code:
            obj = await self.repo.get_tax_by_code(str(code))
        else:
            raise TaxationValidationError("tax_id ou code requis.")
        if not obj:
            raise TaxationNotFoundError("Taxe introuvable.")
        return obj.to_dict()

    async def save_tax(self, payload: dict[str, Any], *, tax_id_override: int | None = None) -> dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise TaxationValidationError("Le nom de la taxe est requis.", details={"name": ["Champ requis"]})

        raw_code = str(payload.get("code") or re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")).strip().upper()
        if not raw_code:
            raise TaxationValidationError("Le code de la taxe est requis.")

        try:
            rate = Decimal(str(payload.get("rate", 0)))
        except (InvalidOperation, TypeError, ValueError):
            raise TaxationValidationError("rate doit être un nombre décimal valide.")
        if rate < 0:
            raise TaxationValidationError("rate ne peut pas être négatif.")

        tax_type = str(payload.get("tax_type") or "percentage").strip().lower()
        if tax_type not in TaxationConfig.VALID_TAX_TYPES:
            raise TaxationValidationError(f"tax_type invalide ({TaxationConfig.VALID_TAX_TYPES}).")

        scope = str(payload.get("scope") or "both").strip().lower()
        if scope not in TaxationConfig.VALID_SCOPES:
            raise TaxationValidationError(f"scope invalide ({TaxationConfig.VALID_SCOPES}).")

        country_code = str(payload.get("country_code") or "").strip().upper() or None
        if country_code and not re.match(r"^[A-Z]{2,3}$", country_code):
            raise TaxationValidationError("country_code doit contenir 2 ou 3 lettres ISO.")

        metadata = payload.get("metadata")
        metadata_json = json.dumps(metadata, ensure_ascii=False) if isinstance(metadata, (dict, list)) else None

        data = {
            "code": raw_code,
            "name": name,
            "description": str(payload.get("description") or "").strip() or None,
            "rate": rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
            "tax_type": tax_type,
            "scope": scope,
            "is_inclusive": bool(payload.get("is_inclusive", False)),
            "is_default": bool(payload.get("is_default", False)),
            "is_active": bool(payload.get("is_active", True)),
            "country_code": country_code,
            "source_module": str(payload.get("source_module") or TaxationConfig.DEFAULT_SOURCE_MODULE).strip(),
            "source_entity_type": str(payload.get("source_entity_type") or "").strip() or None,
            "source_entity_id": str(payload.get("source_entity_id") or "").strip() or None,
            "source_reference": str(payload.get("source_reference") or "").strip() or None,
            "source_url": str(payload.get("source_url") or "").strip() or None,
            "metadata_json": metadata_json,
        }

        target_id = tax_id_override if tax_id_override is not None else payload.get("id")
        if target_id is not None and str(target_id).strip() != "":
            updated = await self.repo.update_tax(int(target_id), data)
            if not updated:
                raise TaxationNotFoundError(f"Taxe introuvable : {target_id}")
            result = updated.to_dict()
            await self._emit_event("tax.updated", result)
            return result

        created = await self.repo.create_tax(data)
        result = created.to_dict()
        await self._emit_event("tax.created", result)
        return result

    async def delete_tax(self, tax_id: int) -> dict[str, Any]:
        tid = int(tax_id)
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_tax(tid, session=session)
                if not entity:
                    raise TaxationNotFoundError(f"Taxe introuvable : {tid}")
                await self._run_before_delete("tax.before_delete", entity, tid, session)
                await self.repo.delete_tax(tid, session=session)
        await self._emit_event("tax.deleted", {"id": tid})
        return {"id": tid, "deleted": True}

    # ─── Tax Zones CRUD ────────────────────────────────────────────────────────

    async def list_zones(
        self,
        *,
        search: str | None = None,
        source_module: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_zones(
            search=search,
            source_module=source_module,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )
        return {"items": [z.to_dict() for z in items], "total": total}

    async def save_zone(self, payload: dict[str, Any], *, zone_id_override: int | None = None) -> dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise TaxationValidationError("Le nom de la zone fiscale est requis.")
        code = str(payload.get("code") or re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")).strip().upper()
        codes_raw = payload.get("country_codes") or []
        if isinstance(codes_raw, str):
            codes = [c.strip().upper() for c in codes_raw.split(",") if c.strip()]
        elif isinstance(codes_raw, list):
            codes = [str(c).strip().upper() for c in codes_raw if str(c).strip()]
        else:
            codes = []

        data = {
            "code": code,
            "name": name,
            "description": str(payload.get("description") or "").strip() or None,
            "country_codes_json": json.dumps(list(dict.fromkeys(codes))),
            "is_active": bool(payload.get("is_active", True)),
            "source_module": str(payload.get("source_module") or TaxationConfig.DEFAULT_SOURCE_MODULE).strip(),
            "source_reference": str(payload.get("source_reference") or "").strip() or None,
        }

        target_id = zone_id_override if zone_id_override is not None else payload.get("id")
        if target_id is not None and str(target_id).strip() != "":
            updated = await self.repo.update_zone(int(target_id), data)
            if not updated:
                raise TaxationNotFoundError(f"Zone fiscale introuvable : {target_id}")
            result = updated.to_dict()
            await self._emit_event("tax_zone.updated", result)
            return result

        created = await self.repo.create_zone(data)
        result = created.to_dict()
        await self._emit_event("tax_zone.created", result)
        return result

    async def delete_zone(self, zone_id: int) -> dict[str, Any]:
        zid = int(zone_id)
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_zone(zid, session=session)
                if not entity:
                    raise TaxationNotFoundError(f"Zone fiscale introuvable : {zid}")
                await self._run_before_delete("tax_zone.before_delete", entity, zid, session)
                await self.repo.delete_zone(zid, session=session)
        await self._emit_event("tax_zone.deleted", {"id": zid})
        return {"id": zid, "deleted": True}

    # ─── Tax Rules CRUD ────────────────────────────────────────────────────────

    async def list_rules(
        self,
        *,
        tax_zone_id: int | None = None,
        tax_id: int | None = None,
        scope: str | None = None,
        source_module: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_rules(
            tax_zone_id=tax_zone_id,
            tax_id=tax_id,
            scope=scope,
            source_module=source_module,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )
        return {"items": [r.to_dict() for r in items], "total": total}

    async def save_rule(self, payload: dict[str, Any], *, rule_id_override: int | None = None) -> dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise TaxationValidationError("Le nom de la règle fiscale est requis.")
        raw_tax_id = payload.get("tax_id")
        if raw_tax_id is None or str(raw_tax_id).strip() == "":
            raise TaxationValidationError("tax_id est requis.")
        tax_id = int(raw_tax_id)
        if not await self.repo.get_tax(tax_id):
            raise TaxationNotFoundError(f"Taxe introuvable : {tax_id}")

        raw_zone = payload.get("tax_zone_id")
        tax_zone_id = int(raw_zone) if raw_zone is not None and str(raw_zone).strip() != "" else None
        if tax_zone_id is not None and not await self.repo.get_zone(tax_zone_id):
            raise TaxationNotFoundError(f"Zone fiscale introuvable : {tax_zone_id}")

        override_rate = None
        if payload.get("override_rate") not in (None, ""):
            try:
                override_rate = Decimal(str(payload["override_rate"])).quantize(Decimal("0.0001"))
            except (InvalidOperation, ValueError):
                raise TaxationValidationError("override_rate invalide.")

        scope = str(payload.get("scope") or "both").strip().lower()
        if scope not in TaxationConfig.VALID_SCOPES:
            scope = "both"

        data = {
            "name": name,
            "tax_id": tax_id,
            "tax_zone_id": tax_zone_id,
            "scope": scope,
            "product_category": str(payload.get("product_category") or "").strip() or None,
            "override_rate": override_rate,
            "is_exempt": bool(payload.get("is_exempt", False)),
            "priority": int(payload.get("priority", 10)),
            "is_active": bool(payload.get("is_active", True)),
            "source_module": str(payload.get("source_module") or TaxationConfig.DEFAULT_SOURCE_MODULE).strip(),
            "source_reference": str(payload.get("source_reference") or "").strip() or None,
        }

        target_id = rule_id_override if rule_id_override is not None else payload.get("id")
        if target_id is not None and str(target_id).strip() != "":
            updated = await self.repo.update_rule(int(target_id), data)
            if not updated:
                raise TaxationNotFoundError(f"Règle fiscale introuvable : {target_id}")
            return updated.to_dict()

        created = await self.repo.create_rule(data)
        return created.to_dict()

    async def delete_rule(self, rule_id: int) -> dict[str, Any]:
        rid = int(rule_id)
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_rule(rid, session=session)
                if not entity:
                    raise TaxationNotFoundError(f"Règle fiscale introuvable : {rid}")
                await self._run_before_delete("tax_rule.before_delete", entity, rid, session)
                await self.repo.delete_rule(rid, session=session)
        return {"id": rid, "deleted": True}

    # ─── Moteur de Calcul Fiscal (Consommé par Invoicing, Product, Asso, Suku) ─

    async def calculate_taxes(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            amount = Decimal(str(payload.get("amount", 0)))
        except (InvalidOperation, TypeError, ValueError):
            raise TaxationValidationError("amount doit être un nombre valide.")

        decimal_places = max(0, min(int(payload.get("decimal_places", 2)), 6))
        quant = Decimal("1") if decimal_places == 0 else Decimal(f"1e-{decimal_places}")
        price_includes_tax = bool(payload.get("price_includes_tax", False))
        scope = str(payload.get("scope") or "sales").strip().lower()
        country_code = str(payload.get("country_code") or "").strip().upper() or None
        product_category = str(payload.get("product_category") or "").strip() or None

        tax_ids = payload.get("tax_ids") or []
        tax_codes = payload.get("tax_codes") or []

        applicable: list[tuple[Any, Decimal]] = []

        if tax_ids or tax_codes:
            rows, _ = await self.repo.list_taxes(
                ids=tax_ids or None,
                codes=tax_codes or None,
                active_only=True,
                limit=50,
            )
            for t in rows:
                applicable.append((t, Decimal(str(t.rate))))
        elif country_code:
            # Résolution par règles fiscales de zone/pays
            zones, _ = await self.repo.list_zones(active_only=True, limit=200)
            matching_zone_ids = [z.id for z in zones if country_code in z.to_dict()["country_codes"]]
            rules, _ = await self.repo.list_rules(scope=scope, active_only=True, limit=200)
            for r in rules:
                if r.tax_zone_id and r.tax_zone_id not in matching_zone_ids:
                    continue
                if r.product_category and product_category and r.product_category.lower() != product_category.lower():
                    continue
                if r.product_category and not product_category:
                    continue
                if r.is_exempt:
                    applicable = []
                    break
                if r.tax and r.tax.is_active:
                    eff_rate = Decimal(str(r.override_rate)) if r.override_rate is not None else Decimal(str(r.tax.rate))
                    applicable.append((r.tax, eff_rate))
            # Fallback : taxes du pays marquées par défaut
            if not applicable:
                rows, _ = await self.repo.list_taxes(country_code=country_code, scope=scope, active_only=True, limit=20)
                defaults = [t for t in rows if t.is_default]
                for t in defaults:
                    applicable.append((t, Decimal(str(t.rate))))

        # Calcul HT / Taxes / TTC
        pct_taxes = [(t, r) for (t, r) in applicable if t.tax_type == "percentage"]
        fixed_taxes = [(t, r) for (t, r) in applicable if t.tax_type == "fixed"]

        if price_includes_tax and pct_taxes:
            total_pct = sum((r for (_, r) in pct_taxes), Decimal("0"))
            fixed_sum = sum((r for (_, r) in fixed_taxes), Decimal("0"))
            divisor = Decimal("1") + (total_pct / Decimal("100"))
            subtotal_ht = ((amount - fixed_sum) / divisor).quantize(quant, rounding=ROUND_HALF_UP)
        else:
            subtotal_ht = amount.quantize(quant, rounding=ROUND_HALF_UP)

        lines: list[dict[str, Any]] = []
        total_tax = Decimal("0")

        for tax, eff_rate in pct_taxes:
            tax_amt = (subtotal_ht * eff_rate / Decimal("100")).quantize(quant, rounding=ROUND_HALF_UP)
            total_tax += tax_amt
            lines.append(
                {
                    "tax_id": tax.id,
                    "code": tax.code,
                    "name": tax.name,
                    "tax_type": "percentage",
                    "rate": float(eff_rate),
                    "base_amount": float(subtotal_ht),
                    "tax_amount": float(tax_amt),
                }
            )

        for tax, eff_rate in fixed_taxes:
            tax_amt = eff_rate.quantize(quant, rounding=ROUND_HALF_UP)
            total_tax += tax_amt
            lines.append(
                {
                    "tax_id": tax.id,
                    "code": tax.code,
                    "name": tax.name,
                    "tax_type": "fixed",
                    "rate": float(eff_rate),
                    "base_amount": float(subtotal_ht),
                    "tax_amount": float(tax_amt),
                }
            )

        total_ttc = (subtotal_ht + total_tax).quantize(quant, rounding=ROUND_HALF_UP)
        return {
            "subtotal_ht": float(subtotal_ht),
            "total_tax": float(total_tax),
            "total_ttc": float(total_ttc),
            "price_includes_tax": price_includes_tax,
            "lines": lines,
        }

    # ─── Seeder idempotent ─────────────────────────────────────────────────────

    async def seed_defaults(self) -> dict[str, int]:
        created = {"taxes": 0, "zones": 0, "rules": 0}
        for item in DEFAULT_TAXES:
            if not await self.repo.get_tax_by_code(item["code"]):
                await self.repo.create_tax(
                    {
                        **item,
                        "source_module": TaxationConfig.DEFAULT_SOURCE_MODULE,
                        "source_reference": "seed_defaults",
                    }
                )
                created["taxes"] += 1

        for item in DEFAULT_ZONES:
            if not await self.repo.get_zone_by_code(item["code"]):
                await self.repo.create_zone(
                    {
                        "code": item["code"],
                        "name": item["name"],
                        "description": item["description"],
                        "country_codes_json": json.dumps(item["country_codes"]),
                        "is_active": True,
                        "source_module": TaxationConfig.DEFAULT_SOURCE_MODULE,
                        "source_reference": "seed_defaults",
                    }
                )
                created["zones"] += 1

        # Règle par défaut EXPORT -> Exonéré
        export_zone = await self.repo.get_zone_by_code("EXPORT")
        exempt_tax = await self.repo.get_tax_by_code("EXONERE_0")
        if export_zone and exempt_tax:
            existing_rules, _ = await self.repo.list_rules(tax_zone_id=export_zone.id, tax_id=exempt_tax.id)
            if not existing_rules:
                await self.repo.create_rule(
                    {
                        "name": "Exonération Export",
                        "tax_id": exempt_tax.id,
                        "tax_zone_id": export_zone.id,
                        "scope": "sales",
                        "is_exempt": True,
                        "priority": 1,
                        "is_active": True,
                        "source_module": TaxationConfig.DEFAULT_SOURCE_MODULE,
                        "source_reference": "seed_defaults",
                    }
                )
                created["rules"] += 1

        return created

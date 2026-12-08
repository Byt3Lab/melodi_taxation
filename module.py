from __future__ import annotations

from typing import Any

from core.module import ApplicationModule, Permission
from modules.melodi_taxation.config import TaxationTables
from modules.melodi_taxation.controllers.api import TaxationAPIController
from modules.melodi_taxation.controllers.web import TaxationWebController
from modules.melodi_taxation.services import TaxationService


class TaxationModule(ApplicationModule):
    """Module de base autonome du moteur fiscal MELODI."""

    def __init__(self) -> None:
        super().__init__(name="melodi_taxation", router_name="melodi_taxation")
        self.tax_service: TaxationService | None = None

    def _get_permissions(self) -> list[Permission]:
        return [
            Permission(self, "taxation:read", description="Consulter les taxes, zones, règles et calculer les taxes"),
            Permission(self, "taxation:write", description="Créer, modifier et supprimer les taxes, zones et règles"),
        ]

    async def run_dev_migrations(self) -> None:
        from modules.melodi_taxation.models import TaxModel, TaxRuleModel, TaxZoneModel

        await self.app.db.create_all([TaxModel, TaxZoneModel, TaxRuleModel])

    def _register_actions(self) -> None:
        self.add_action("taxation.taxes.list", self.action_list_taxes)
        self.add_action("taxation.tax.get", self.action_get_tax)
        self.add_action("taxation.tax.save", self.action_save_tax)
        self.add_action("taxation.zones.list", self.action_list_zones)
        self.add_action("taxation.rules.list", self.action_list_rules)
        self.add_action("taxation.calculate", self.action_calculate)
        self.add_action("taxation.seed", self.action_seed)

    def _register_routes(self) -> None:
        for router in (self.api_router, self.api_admin_router):
            router.add_route("/stats", TaxationAPIController.stats, methods=["GET"])

            router.add_route("/taxes", TaxationAPIController.list_taxes, methods=["GET"])
            router.add_route("/taxes", TaxationAPIController.save_tax, methods=["POST"])
            router.add_route("/taxes/<tax_id>", TaxationAPIController.get_tax, methods=["GET"])
            router.add_route("/taxes/<tax_id>", TaxationAPIController.save_tax, methods=["PUT"])
            router.add_route("/taxes/<tax_id>", TaxationAPIController.delete_tax, methods=["DELETE"])

            router.add_route("/zones", TaxationAPIController.list_zones, methods=["GET"])
            router.add_route("/zones", TaxationAPIController.save_zone, methods=["POST"])
            router.add_route("/zones/<zone_id>", TaxationAPIController.save_zone, methods=["PUT"])
            router.add_route("/zones/<zone_id>", TaxationAPIController.delete_zone, methods=["DELETE"])

            router.add_route("/rules", TaxationAPIController.list_rules, methods=["GET"])
            router.add_route("/rules", TaxationAPIController.save_rule, methods=["POST"])
            router.add_route("/rules/<rule_id>", TaxationAPIController.save_rule, methods=["PUT"])
            router.add_route("/rules/<rule_id>", TaxationAPIController.delete_rule, methods=["DELETE"])

            router.add_route("/calculate", TaxationAPIController.calculate, methods=["POST"])
            router.add_route("/seed", TaxationAPIController.seed_defaults, methods=["POST"])

        self.admin_router.add_route("", TaxationWebController.index, methods=["GET"])
        self.admin_router.add_route("/", TaxationWebController.index, methods=["GET"])

    def _register_navigation(self) -> None:
        perm_read = "melodi_taxation.taxation:read"
        self.register_navigation(
            id="melodi_taxation_root",
            label="Fiscalité",
            icon="name=percent&fill=white",
            url="/admin/melodi_taxation/#/taxes",
            priority=34,
            required_permission=perm_read,
            children=[
                {
                    "id": "melodi_taxation_taxes",
                    "label": "Taxes & TVA",
                    "icon": "name=receipt&fill=white",
                    "url": "/admin/melodi_taxation/#/taxes",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_taxation_zones",
                    "label": "Zones fiscales",
                    "icon": "name=public&fill=white",
                    "url": "/admin/melodi_taxation/#/zones",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_taxation_rules",
                    "label": "Règles fiscales",
                    "icon": "name=rule&fill=white",
                    "url": "/admin/melodi_taxation/#/rules",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_taxation_simulator",
                    "label": "Simulateur",
                    "icon": "name=calculate&fill=white",
                    "url": "/admin/melodi_taxation/#/simulator",
                    "required_permission": perm_read,
                },
            ],
        )

    async def _integrate_with_geo(self) -> None:
        """Intégration optionnelle avec melodi_geo : détache country_code si un pays est supprimé."""
        await self.register_virtual_fk(
            target_module="melodi_geo",
            hook_name="country.before_delete",
            source_table=TaxationTables.TAXES,
            source_column="country_code",
            target_table="ml_melodi_geo_countries",
            target_column="code_iso",
            on_delete="SET_NULL",
            description="Détache le code pays d'une taxe si le pays est supprimé dans melodi_geo.",
        )

    async def load(self) -> None:
        self.permissions = self._get_permissions()
        self.tax_service = TaxationService(self)

        if getattr(getattr(self.app, "server", None), "app", None) and self.app.server.app.debug:
            await self.run_dev_migrations()

        self._register_actions()
        self._register_routes()
        self._register_navigation()

        # Intégration 100% optionnelle avec melodi_geo (le module fonctionne seul sans melodi_geo)
        await self.integration_with_module("melodi_geo", self._integrate_with_geo)

    # ─── Handlers d'Actions Inter-Modules ──────────────────────────────────────

    async def action_list_taxes(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.tax_service is not None
        return await self.tax_service.list_taxes(
            search=p.get("search"),
            scope=p.get("scope"),
            country_code=p.get("country_code"),
            source_module=p.get("source_module"),
            active_only=bool(p.get("active_only", False)),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_get_tax(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        p = payload or {}
        assert self.tax_service is not None
        try:
            return await self.tax_service.get_tax(
                tax_id=p.get("tax_id") or p.get("id"),
                code=p.get("code"),
            )
        except Exception:
            return None

    async def action_save_tax(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.tax_service is not None
        return await self.tax_service.save_tax(payload or {})

    async def action_list_zones(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.tax_service is not None
        return await self.tax_service.list_zones(
            search=p.get("search"),
            source_module=p.get("source_module"),
            active_only=bool(p.get("active_only", False)),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_list_rules(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.tax_service is not None
        return await self.tax_service.list_rules(
            tax_zone_id=p.get("tax_zone_id"),
            tax_id=p.get("tax_id"),
            scope=p.get("scope"),
            source_module=p.get("source_module"),
            active_only=bool(p.get("active_only", False)),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_calculate(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.tax_service is not None
        return await self.tax_service.calculate_taxes(payload or {})

    async def action_seed(self, payload: dict[str, Any] | None = None) -> dict[str, int]:
        assert self.tax_service is not None
        return await self.tax_service.seed_defaults()


module = TaxationModule()

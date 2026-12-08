import json
import os
import unittest
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.module.module_manager import ModuleManager
from modules.melodi_taxation.config import MODULE_NAME, PREFIX_TABLE, TaxationTables
from modules.melodi_taxation.models import TaxModel, TaxRuleModel, TaxZoneModel
from modules.melodi_taxation.module import TaxationModule
from modules.melodi_taxation.services import TaxationService, TaxationValidationError, TaxationVetoError


class _InMemoryDB:
    def __init__(self) -> None:
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def create_tables(self) -> None:
        tables = [TaxModel.__table__, TaxZoneModel.__table__, TaxRuleModel.__table__]
        async with self.engine.begin() as conn:
            await conn.run_sync(lambda sc: TaxModel.metadata.create_all(sc, tables=tables))

    @asynccontextmanager
    async def get_session(self):
        async with self.session_factory() as session:
            yield session

    async def close(self) -> None:
        await self.engine.dispose()


class TestMelodiTaxationModule(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = _InMemoryDB()
        await self.db.create_tables()
        self.filters: dict[str, list] = {}
        self.events: list[tuple[str, dict]] = []

        self.app = MagicMock()
        self.app.db = self.db
        self.app.server = MagicMock()
        self.app.server.app = MagicMock()
        self.app.server.app.debug = False
        self.app.event_bus = None

        self.mod = TaxationModule()
        self.mod.app = self.app
        self.mod.dirname = MODULE_NAME
        self.mod.t = lambda key, default=None, context=None: default or key

        async def _exec_filter(hook_name, payload=None):
            current = payload
            for fn in self.filters.get(hook_name, []):
                current = await fn(current)
            return current

        async def _notify_event(event_name, data=None):
            self.events.append((event_name, data))

        self.mod.execute_filter = _exec_filter
        self.mod.notify_event_listener = _notify_event
        self.service = TaxationService(self.mod)
        self.mod.tax_service = self.service

    async def asyncTearDown(self):
        await self.db.close()

    def test_01_standalone_manifest_prefix_and_no_inter_module_fks(self):
        mm = ModuleManager.__new__(ModuleManager)
        self.assertTrue(mm.is_valid_module_name("melodi_taxation"))
        self.assertIn("melodi_taxation", PREFIX_TABLE)
        self.assertTrue(TaxationTables.TAXES.startswith(PREFIX_TABLE))

        with open("modules/melodi_taxation/infos.json", encoding="utf-8") as fh:
            info = json.load(fh)
        self.assertEqual(info["depends"], ["base"])

        own_tables = {TaxationTables.TAXES, TaxationTables.TAX_ZONES, TaxationTables.TAX_RULES}
        for model in (TaxModel, TaxZoneModel, TaxRuleModel):
            for fk in model.__table__.foreign_keys:
                self.assertIn(fk.column.table.name, own_tables)

    async def test_02_module_load_rbac_nav_and_optional_geo_integration(self):
        mod = TaxationModule()
        mod.app = self.app
        mod.api_router = MagicMock()
        mod.api_admin_router = MagicMock()
        mod.admin_router = MagicMock()
        mod.add_action = MagicMock()
        mod.register_navigation = MagicMock()
        mod.integration_with_module = AsyncMock()

        await mod.load()

        mod.integration_with_module.assert_awaited_once()
        nav_kwargs = mod.register_navigation.call_args.kwargs
        self.assertEqual(nav_kwargs["required_permission"], "melodi_taxation.taxation:read")
        for child in nav_kwargs["children"]:
            self.assertEqual(child["required_permission"], "melodi_taxation.taxation:read")

        for lang in ("fr", "en"):
            self.assertTrue(os.path.exists(f"modules/melodi_taxation/langs/{lang}/messages.json"))

    async def test_03_calculation_ht_ttc_fixed_and_source_traceability(self):
        await self.service.seed_defaults()

        # Création d'une taxe par un module vertical (traçabilité source_module)
        custom = await self.service.save_tax(
            {
                "code": "COTIS_ASSO",
                "name": "Contribution associative (5 %)",
                "rate": "5",
                "tax_type": "percentage",
                "scope": "sales",
                "source_module": "byt3lab_asso",
                "source_entity_type": "contribution_rule",
                "source_entity_id": "rule_1",
                "source_reference": "ASSO-2026",
            }
        )
        self.assertEqual(custom["source_module"], "byt3lab_asso")
        filtered = await self.service.list_taxes(source_module="byt3lab_asso")
        self.assertEqual(filtered["total"], 1)

        # Calcul HT -> TTC avec TVA Cameroun 19.25 % + Timbre fixe 1000
        res = await self.service.calculate_taxes(
            {"amount": 10000, "tax_codes": ["TVA_CMR_1925", "TIMBRE_1000"], "decimal_places": 2}
        )
        self.assertEqual(res["subtotal_ht"], 10000.0)
        self.assertEqual(res["total_tax"], 2925.0)
        self.assertEqual(res["total_ttc"], 12925.0)

        # Calcul inverse TTC -> HT (11925 TTC avec TVA 19.25 % => 10000 HT)
        inv = await self.service.calculate_taxes(
            {"amount": 11925, "tax_codes": ["TVA_CMR_1925"], "price_includes_tax": True, "decimal_places": 2}
        )
        self.assertEqual(inv["subtotal_ht"], 10000.0)
        self.assertEqual(inv["total_tax"], 1925.0)

        # Règle d'exonération EXPORT (FRA est dans zone EXPORT)
        exp = await self.service.calculate_taxes({"amount": 50000, "country_code": "FRA", "scope": "sales"})
        self.assertEqual(exp["total_tax"], 0.0)
        self.assertEqual(exp["total_ttc"], 50000.0)

        with self.assertRaises(TaxationValidationError):
            await self.service.save_tax({"code": "BAD", "name": "Bad", "rate": -5})

    async def test_04_before_delete_virtual_fk_veto(self):
        t = await self.service.save_tax({"code": "TVA_TEST", "name": "TVA Test", "rate": 10})

        async def veto_tax(payload):
            if payload["entity_id"] == t["id"]:
                payload["allowed"] = False
                payload["reason"] = "Taxe utilisée sur des factures melodi_invoicing"
            return payload

        self.filters["tax.before_delete"] = [veto_tax]
        with self.assertRaises(TaxationVetoError):
            await self.service.delete_tax(t["id"])

        self.filters.clear()
        deleted = await self.service.delete_tax(t["id"])
        self.assertTrue(deleted["deleted"])


if __name__ == "__main__":
    unittest.main()

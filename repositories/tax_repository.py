from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy import delete as sqla_delete, func, or_, select

from modules.melodi_taxation.config import TaxationConfig
from modules.melodi_taxation.models.tax_model import TaxModel, TaxRuleModel, TaxZoneModel


class TaxRepository:
    def __init__(self, module: Any) -> None:
        self.module = module

    def _clamp_pagination(self, limit: int | None, offset: int | None) -> tuple[int, int]:
        lim = TaxationConfig.DEFAULT_LIMIT if limit is None else max(1, min(int(limit), TaxationConfig.MAX_LIMIT))
        off = 0 if offset is None else max(0, int(offset))
        return lim, off

    async def get_stats(self) -> dict[str, int]:
        async with self.module.app.db.get_session() as session:
            taxes = int((await session.execute(select(func.count(TaxModel.id)))).scalar() or 0)
            active_taxes = int(
                (await session.execute(select(func.count(TaxModel.id)).where(TaxModel.is_active.is_(True)))).scalar()
                or 0
            )
            zones = int((await session.execute(select(func.count(TaxZoneModel.id)))).scalar() or 0)
            rules = int((await session.execute(select(func.count(TaxRuleModel.id)))).scalar() or 0)
            return {"taxes": taxes, "active_taxes": active_taxes, "zones": zones, "rules": rules}

    # ─── Taxes ─────────────────────────────────────────────────────────────────

    async def list_taxes(
        self,
        *,
        search: str | None = None,
        scope: str | None = None,
        country_code: str | None = None,
        source_module: str | None = None,
        active_only: bool = False,
        ids: Sequence[int] | None = None,
        codes: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[TaxModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(TaxModel)
            if active_only:
                stmt = stmt.where(TaxModel.is_active.is_(True))
            if scope and scope in ("sales", "purchases"):
                stmt = stmt.where(TaxModel.scope.in_([scope, "both"]))
            elif scope == "both":
                stmt = stmt.where(TaxModel.scope == "both")
            if country_code:
                stmt = stmt.where(TaxModel.country_code == country_code.strip().upper())
            if source_module:
                stmt = stmt.where(TaxModel.source_module == source_module.strip())
            if ids:
                norm_ids = [int(i) for i in ids if i is not None]
                if norm_ids:
                    stmt = stmt.where(TaxModel.id.in_(norm_ids))
            if codes:
                norm_codes = [str(c).strip().upper() for c in codes if c]
                if norm_codes:
                    stmt = stmt.where(TaxModel.code.in_(norm_codes))
            if search:
                q = search.strip().lower()
                stmt = stmt.where(
                    or_(
                        func.lower(TaxModel.code).contains(q),
                        func.lower(TaxModel.name).contains(q),
                        func.lower(func.coalesce(TaxModel.description, "")).contains(q),
                    )
                )

            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(
                    stmt.order_by(TaxModel.is_default.desc(), TaxModel.name.asc()).limit(lim).offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_tax(self, tax_id: int, session: Any = None) -> TaxModel | None:
        if session is not None:
            return (await session.execute(select(TaxModel).where(TaxModel.id == int(tax_id)))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(TaxModel).where(TaxModel.id == int(tax_id)))).scalar_one_or_none()

    async def get_tax_by_code(self, code: str, session: Any = None) -> TaxModel | None:
        norm = code.strip().upper()
        if session is not None:
            return (await session.execute(select(TaxModel).where(TaxModel.code == norm))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(TaxModel).where(TaxModel.code == norm))).scalar_one_or_none()

    async def create_tax(self, data: dict[str, Any], session: Any = None) -> TaxModel:
        if session is not None:
            obj = TaxModel(**data)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own:
            obj = TaxModel(**data)
            own.add(obj)
            await own.commit()
            await own.refresh(obj)
            return obj

    async def update_tax(self, tax_id: int, data: dict[str, Any], session: Any = None) -> TaxModel | None:
        if session is not None:
            obj = await self.get_tax(tax_id, session=session)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own:
            obj = await self.get_tax(tax_id, session=own)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await own.commit()
            await own.refresh(obj)
            return obj

    async def delete_tax(self, tax_id: int, session: Any) -> None:
        await session.execute(sqla_delete(TaxModel).where(TaxModel.id == int(tax_id)))

    # ─── Tax Zones ─────────────────────────────────────────────────────────────

    async def list_zones(
        self,
        *,
        search: str | None = None,
        source_module: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[TaxZoneModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(TaxZoneModel)
            if active_only:
                stmt = stmt.where(TaxZoneModel.is_active.is_(True))
            if source_module:
                stmt = stmt.where(TaxZoneModel.source_module == source_module.strip())
            if search:
                q = search.strip().lower()
                stmt = stmt.where(
                    or_(
                        func.lower(TaxZoneModel.code).contains(q),
                        func.lower(TaxZoneModel.name).contains(q),
                    )
                )
            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(stmt.order_by(TaxZoneModel.name.asc()).limit(lim).offset(off))
            ).scalars().all()
            return list(rows), total

    async def get_zone(self, zone_id: int, session: Any = None) -> TaxZoneModel | None:
        if session is not None:
            return (await session.execute(select(TaxZoneModel).where(TaxZoneModel.id == int(zone_id)))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(TaxZoneModel).where(TaxZoneModel.id == int(zone_id)))).scalar_one_or_none()

    async def get_zone_by_code(self, code: str, session: Any = None) -> TaxZoneModel | None:
        norm = code.strip().upper()
        if session is not None:
            return (await session.execute(select(TaxZoneModel).where(TaxZoneModel.code == norm))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(TaxZoneModel).where(TaxZoneModel.code == norm))).scalar_one_or_none()

    async def create_zone(self, data: dict[str, Any]) -> TaxZoneModel:
        async with self.module.app.db.get_session() as session:
            obj = TaxZoneModel(**data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def update_zone(self, zone_id: int, data: dict[str, Any]) -> TaxZoneModel | None:
        async with self.module.app.db.get_session() as session:
            obj = await self.get_zone(zone_id, session=session)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def delete_zone(self, zone_id: int, session: Any) -> None:
        await session.execute(sqla_delete(TaxZoneModel).where(TaxZoneModel.id == int(zone_id)))

    # ─── Tax Rules ─────────────────────────────────────────────────────────────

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
    ) -> tuple[list[TaxRuleModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(TaxRuleModel)
            if active_only:
                stmt = stmt.where(TaxRuleModel.is_active.is_(True))
            if tax_zone_id is not None:
                stmt = stmt.where(TaxRuleModel.tax_zone_id == int(tax_zone_id))
            if tax_id is not None:
                stmt = stmt.where(TaxRuleModel.tax_id == int(tax_id))
            if scope and scope in ("sales", "purchases"):
                stmt = stmt.where(TaxRuleModel.scope.in_([scope, "both"]))
            if source_module:
                stmt = stmt.where(TaxRuleModel.source_module == source_module.strip())

            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(
                    stmt.order_by(TaxRuleModel.priority.asc(), TaxRuleModel.id.asc()).limit(lim).offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_rule(self, rule_id: int, session: Any = None) -> TaxRuleModel | None:
        if session is not None:
            return (await session.execute(select(TaxRuleModel).where(TaxRuleModel.id == int(rule_id)))).scalar_one_or_none()
        async with self.module.app.db.get_session() as own:
            return (await own.execute(select(TaxRuleModel).where(TaxRuleModel.id == int(rule_id)))).scalar_one_or_none()

    async def create_rule(self, data: dict[str, Any]) -> TaxRuleModel:
        async with self.module.app.db.get_session() as session:
            obj = TaxRuleModel(**data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def update_rule(self, rule_id: int, data: dict[str, Any]) -> TaxRuleModel | None:
        async with self.module.app.db.get_session() as session:
            obj = await self.get_rule(rule_id, session=session)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def delete_rule(self, rule_id: int, session: Any) -> None:
        await session.execute(sqla_delete(TaxRuleModel).where(TaxRuleModel.id == int(rule_id)))

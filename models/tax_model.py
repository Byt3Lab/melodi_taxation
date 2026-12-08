"""
modules/melodi_taxation/models/tax_model.py
===========================================
Modèles autonomes du moteur fiscal : Taxes, Zones fiscales et Règles fiscales.
- Zéro FK SQL physique inter-modules (`country_code` est un identifiant logique optionnel).
- Traçabilité d'origine complète (`source_module`, `source_entity_type`, `source_entity_id`, `source_reference`, `source_url`, `metadata_json`).
- Toutes les contraintes/index sont dynamiquement préfixés via `TaxationTables`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, UniqueConstraint
from core.orm.model import (
    BaseModel,
    Boolean,
    DateTime,
    Integer,
    Mapped,
    String,
    Text,
    mapped_column,
    relationship,
)
from modules.melodi_taxation.config import TaxationConfig, TaxationTables


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _loads_json(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


class TaxModel(BaseModel):
    """Taxe unitaire (TVA, CAC, timbre fiscal, taxe de séjour, retenue, etc.)."""

    __tablename__ = TaxationTables.TAXES
    __table_args__ = (
        UniqueConstraint("code", name=f"uq_{TaxationTables.TAXES}_code"),
        CheckConstraint("rate >= 0", name=f"ck_{TaxationTables.TAXES}_rate_non_negative"),
        Index(f"ix_{TaxationTables.TAXES}_scope_active", "scope", "is_active"),
        Index(f"ix_{TaxationTables.TAXES}_country_code", "country_code"),
        Index(f"ix_{TaxationTables.TAXES}_source_module", "source_module"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=Decimal("0"), nullable=False)
    tax_type: Mapped[str] = mapped_column(String(20), default="percentage", nullable=False)  # percentage | fixed
    scope: Mapped[str] = mapped_column(String(20), default="both", nullable=False)  # sales | purchases | both
    is_inclusive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Identifiant logique optionnel vers melodi_geo (aucune FK SQL physique)
    country_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)

    # Traçabilité d'origine inter-modules
    source_module: Mapped[str] = mapped_column(
        String(80), default=TaxationConfig.DEFAULT_SOURCE_MODULE, nullable=False
    )
    source_entity_type: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    source_entity_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "rate": float(self.rate),
            "rate_str": str(self.rate),
            "tax_type": self.tax_type,
            "scope": self.scope,
            "is_inclusive": bool(self.is_inclusive),
            "is_default": bool(self.is_default),
            "is_active": bool(self.is_active),
            "country_code": self.country_code,
            "source_module": self.source_module,
            "source_entity_type": self.source_entity_type,
            "source_entity_id": self.source_entity_id,
            "source_reference": self.source_reference,
            "source_url": self.source_url,
            "metadata": _loads_json(self.metadata_json, {}),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class TaxZoneModel(BaseModel):
    """Zone fiscale regroupant un ensemble de codes pays ISO (ex: CEMAC, UEMOA, EXPORT)."""

    __tablename__ = TaxationTables.TAX_ZONES
    __table_args__ = (
        UniqueConstraint("code", name=f"uq_{TaxationTables.TAX_ZONES}_code"),
        UniqueConstraint("name", name=f"uq_{TaxationTables.TAX_ZONES}_name"),
        Index(f"ix_{TaxationTables.TAX_ZONES}_active", "is_active"),
        Index(f"ix_{TaxationTables.TAX_ZONES}_source_module", "source_module"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Liste JSON de codes pays ISO-3 (ex: ["CMR", "GAB", "COG"]) — aucune dépendance dure sur melodi_geo
    country_codes_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    source_module: Mapped[str] = mapped_column(
        String(80), default=TaxationConfig.DEFAULT_SOURCE_MODULE, nullable=False
    )
    source_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "country_codes": _loads_json(self.country_codes_json, []),
            "is_active": bool(self.is_active),
            "source_module": self.source_module,
            "source_reference": self.source_reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class TaxRuleModel(BaseModel):
    """Règle d'application fiscale liant une zone fiscale, une taxe et éventuellement une catégorie."""

    __tablename__ = TaxationTables.TAX_RULES
    __table_args__ = (
        Index(f"ix_{TaxationTables.TAX_RULES}_zone_priority", "tax_zone_id", "priority"),
        Index(f"ix_{TaxationTables.TAX_RULES}_source_module", "source_module"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    tax_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            f"{TaxationTables.TAXES}.id",
            name=f"fk_{TaxationTables.TAX_RULES}_tax_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    tax_zone_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey(
            f"{TaxationTables.TAX_ZONES}.id",
            name=f"fk_{TaxationTables.TAX_RULES}_tax_zone_id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    scope: Mapped[str] = mapped_column(String(20), default="both", nullable=False)
    product_category: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    override_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 4), nullable=True)
    is_exempt: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    source_module: Mapped[str] = mapped_column(
        String(80), default=TaxationConfig.DEFAULT_SOURCE_MODULE, nullable=False
    )
    source_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    tax: Mapped["TaxModel"] = relationship("TaxModel", lazy="selectin")
    tax_zone: Mapped[Optional["TaxZoneModel"]] = relationship("TaxZoneModel", lazy="selectin")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "tax_id": self.tax_id,
            "tax_code": self.tax.code if getattr(self, "tax", None) else None,
            "tax_name": self.tax.name if getattr(self, "tax", None) else None,
            "tax_zone_id": self.tax_zone_id,
            "tax_zone_code": self.tax_zone.code if getattr(self, "tax_zone", None) else None,
            "tax_zone_name": self.tax_zone.name if getattr(self, "tax_zone", None) else None,
            "scope": self.scope,
            "product_category": self.product_category,
            "override_rate": float(self.override_rate) if self.override_rate is not None else None,
            "is_exempt": bool(self.is_exempt),
            "priority": int(self.priority),
            "is_active": bool(self.is_active),
            "source_module": self.source_module,
            "source_reference": self.source_reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

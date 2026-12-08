from __future__ import annotations

from core import get_prefix_table
from core.db.base_module_tables import BaseModuleTables

MODULE_NAME = "melodi_taxation"
PREFIX_TABLE = get_prefix_table(MODULE_NAME)


class TaxationTables(BaseModuleTables):
    """Tables SQL dynamiquement préfixées pour melodi_taxation."""

    TAXES = f"{PREFIX_TABLE}taxes"
    TAX_ZONES = f"{PREFIX_TABLE}tax_zones"
    TAX_RULES = f"{PREFIX_TABLE}tax_rules"


class TaxationConfig:
    DEFAULT_LIMIT = 50
    MAX_LIMIT = 500
    DEFAULT_SOURCE_MODULE = "melodi_taxation"
    VALID_TAX_TYPES = ("percentage", "fixed")
    VALID_SCOPES = ("sales", "purchases", "both")

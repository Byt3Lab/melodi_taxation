from __future__ import annotations

from typing import Any, List, Optional, TypedDict


class ListTaxesPayload(TypedDict, total=False):
    search: str
    scope: str
    country_code: str
    source_module: str
    active_only: bool
    limit: int
    offset: int


class CalculateTaxPayload(TypedDict, total=False):
    amount: float | str
    tax_ids: List[int]
    tax_codes: List[str]
    country_code: str
    scope: str
    product_category: str
    price_includes_tax: bool
    decimal_places: int


class BeforeDeleteFilterPayload(TypedDict, total=False):
    entity: Any
    entity_id: Any
    session: Any
    allowed: bool
    reason: Optional[str]

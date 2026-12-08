from __future__ import annotations

from core.page_builder import Component, Page
from core.routing import Request, Response
from core.routing.decorator import require_permission
from base.components import admin_layout


class TaxationWebController:
    """Contrôleur Web SPA pour MELODI Fiscalité (/admin/melodi_taxation/). Zéro requête DB."""

    @staticmethod
    @require_permission("melodi_taxation.taxation:read")
    async def index(request: Request, response: Response):
        content = Component(module_name="melodi_taxation", name="taxation_shell")
        content.add_template("spa/taxation_shell.html")
        page = Page("MELODI Fiscalité", admin_layout(content))
        return await response.render_page(page)

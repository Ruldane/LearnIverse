"""Every action of the product, by name. Each process that offers actions builds this same catalog."""

from learniverse.actions.catalog import Catalog
from learniverse.modules.learners.actions.profile_get import profile_get
from learniverse.modules.learners.public import Profiles, StartingPaces
from learniverse.modules.lessons.actions.first_activity_get import first_activity_get
from learniverse.modules.lessons.adapters.statements import WrittenStatements


def create_catalog(profiles: Profiles, paces: StartingPaces) -> Catalog:
    return Catalog([profile_get(profiles), first_activity_get(paces, WrittenStatements())])

"""Every action of the product, by name. Each process that offers actions builds this same catalog."""

from learniverse.actions.catalog import Catalog
from learniverse.modules.learners.actions.profile_get import profile_get
from learniverse.modules.learners.public import Profiles


def create_catalog(profiles: Profiles) -> Catalog:
    return Catalog([profile_get(profiles)])

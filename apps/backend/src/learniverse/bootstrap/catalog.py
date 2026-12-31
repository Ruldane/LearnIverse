"""Every action of the product, by name. Each process that offers actions builds this same catalog."""

from learniverse.actions.catalog import Catalog
from learniverse.modules.learners.actions.profile_get import profile_get
from learniverse.modules.learners.public import Profiles, StartingPaces
from learniverse.modules.lessons.actions.first_activity_get import first_activity_get
from learniverse.modules.lessons.adapters.statements import WrittenStatements
from learniverse.modules.teachers.actions.teacher_choose import teacher_choose
from learniverse.modules.teachers.actions.teacher_list import teacher_list
from learniverse.modules.teachers.adapters.written import WrittenTeachers
from learniverse.modules.teachers.public import ChosenTeachers


def create_catalog(profiles: Profiles, paces: StartingPaces, chosen: ChosenTeachers) -> Catalog:
    return Catalog(
        [
            profile_get(profiles),
            first_activity_get(paces, WrittenStatements()),
            teacher_list(WrittenTeachers(), chosen),
            teacher_choose(chosen),
        ]
    )

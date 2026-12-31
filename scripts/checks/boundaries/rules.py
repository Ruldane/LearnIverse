"""Which layer may import what. Mirrors docs/architecture/dependency-rules.md."""

import sys
from dataclasses import dataclass, field

ROOT = "learniverse"
VENDORS = {
    "anthropic": "adapters.providers",
    "openai": "adapters.providers",
    "deepagents": "adapters.deepagents",
}


@dataclass(frozen=True)
class Place:
    """Position of a file or an import target inside the package."""

    layer: str
    module: str = ""


@dataclass(frozen=True)
class Rule:
    own_layers: frozenset[str] = frozenset()
    shared: frozenset[str] = frozenset({"kernel"})
    other_public: bool = False
    libraries: frozenset[str] | None = field(default_factory=frozenset)  # None allows any library


PYDANTIC = frozenset({"pydantic"})
MODULE_RULES = {
    "domain": Rule(frozenset({"domain"})),
    "ports": Rule(frozenset({"domain", "ports"}), libraries=PYDANTIC),
    "public": Rule(frozenset({"domain", "ports", "application"}), libraries=PYDANTIC),
    "application": Rule(frozenset({"domain", "ports", "application"}), other_public=True, libraries=PYDANTIC),
    "actions": Rule(
        frozenset({"domain", "ports", "application", "actions"}),
        frozenset({"kernel", "actions"}),
        other_public=True,
        libraries=PYDANTIC,
    ),
    "adapters": Rule(frozenset({"domain", "ports", "application", "adapters"}), libraries=None),
}
SHARED_RULES = {
    "kernel": Rule(),
    "actions": Rule(shared=frozenset({"kernel", "actions"}), libraries=PYDANTIC),
    "ai": Rule(shared=frozenset({"kernel", "actions", "ai"}), other_public=True, libraries=PYDANTIC),
    "adapters": Rule(shared=frozenset({"kernel", "adapters", "ai"}), other_public=True, libraries=None),
    "transports": Rule(
        shared=frozenset({"kernel", "actions", "transports"}), other_public=True, libraries=None
    ),
}
ASSEMBLY = frozenset({"bootstrap", "entrypoints"})


def locate(dotted: str) -> Place | None:
    """Return the place of a dotted name under the package, or None for an unknown layer."""
    parts = dotted.split(".")[1:]
    if not parts:
        return Place("")
    if parts[0] == "modules":
        return Place(parts[2] if len(parts) > 2 else "", parts[1] if len(parts) > 1 else "")
    return Place(parts[0]) if parts[0] in SHARED_RULES or parts[0] in ASSEMBLY else None


def violation(importer: str, target: str) -> str | None:
    """Explain why `importer` may not import `target`, or return None."""
    library = target.partition(".")[0]
    if library in VENDORS and not importer.startswith(f"{ROOT}.{VENDORS[library]}."):
        return f"{library} may only be imported under {VENDORS[library].replace('.', '/')}"
    place = locate(importer)
    if place is None or place.layer in ASSEMBLY or place.layer == "":
        return None
    rule = (MODULE_RULES if place.module else SHARED_RULES).get(place.layer)
    if rule is None:
        return None
    if library != ROOT:
        return _library_violation(place, rule, library)
    return _internal_violation(place, rule, target)


def _library_violation(place: Place, rule: Rule, library: str) -> str | None:
    if rule.libraries is None or library in rule.libraries or library in sys.stdlib_module_names:
        return None
    return f"{place.layer} may not import the library {library}"


def _internal_violation(place: Place, rule: Rule, target: str) -> str | None:
    goal = locate(target)
    if goal is None:
        return f"unknown layer in {target}"
    if not goal.module:
        return None if goal.layer in rule.shared else f"{place.layer} may not import {goal.layer or target}"
    if goal.module == place.module:
        return (
            None if goal.layer in rule.own_layers else f"{place.layer} may not import {goal.layer or target}"
        )
    if goal.layer == "public" and rule.other_public:
        return None
    return f"{place.layer} may not reach module {goal.module} through {goal.layer or 'its root'}"

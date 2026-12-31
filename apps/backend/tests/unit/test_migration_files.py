"""Rules on the migration files that need no database."""

import re

from alembic.script import ScriptDirectory

from learniverse.adapters.postgres.migrations import MIGRATIONS, latest_revision


def test_revisions_are_numbered_without_gap_or_branch() -> None:
    # Readiness compares revisions as text: "0002" is newer than "0001".
    history = [script.revision for script in ScriptDirectory(str(MIGRATIONS)).walk_revisions()]

    assert sorted(history) == [f"{number:04}" for number in range(1, len(history) + 1)]
    assert latest_revision() == max(history)


def test_file_names_start_with_their_revision() -> None:
    for path in (MIGRATIONS / "versions").glob("*.py"):
        revision = re.search(r'^revision = "(\d{4})"$', path.read_text(encoding="utf-8"), re.M)
        assert revision, path.name
        assert path.name.startswith(f"r{revision[1]}_")

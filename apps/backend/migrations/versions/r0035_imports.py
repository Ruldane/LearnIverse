"""The door of a family to the web, and where a document comes from, see ADR 0058."""

from alembic import op

revision = "0035"
down_revision = "0034"

# An adult of the family. Repeated in the functions: they run as the owner of the tables.
ADULT = "(SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL"
# The address of this job, for who asked and as long as they have access.
ASKED = f"""
    imports.workspace_id = jobs.workspace_id AND imports.job_id = jobs.id
    AND jobs.id = $1 AND jobs.workspace_id = {ADULT} AND jobs.user_id = (SELECT iam.actor())
"""
WORKER = "learniverse_worker"


def upgrade() -> None:
    _door()
    _imports()
    _opening()
    _keeping()


def _door() -> None:
    # Never changed or erased by somebody: the last line is how the door stands, the others say who and when.
    op.execute("""
        CREATE TABLE content.web_choices (
            workspace_id uuid NOT NULL REFERENCES iam.workspaces ON DELETE CASCADE,
            id uuid NOT NULL DEFAULT uuidv7(),
            opens text NOT NULL CHECK (opens IN ('closed', 'given')),
            chosen_by uuid DEFAULT iam.actor() REFERENCES iam.users ON DELETE SET NULL,
            chosen_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, id)
        )
    """)
    op.execute("CREATE INDEX web_choices_user ON content.web_choices (chosen_by)")
    op.execute("ALTER TABLE content.web_choices ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.web_choices FORCE ROW LEVEL SECURITY")
    for name in (
        "adults_only ON content.web_choices TO learniverse_app",
        "finding ON content.web_choices FOR SELECT TO learniverse_owner",
    ):
        op.execute(f"CREATE POLICY {name} USING (workspace_id = {ADULT})")
    op.execute("GRANT SELECT, INSERT (workspace_id, opens) ON content.web_choices TO learniverse_app")
    # Not a privileged function: the policies apply to whoever asks. Who chose nothing is closed.
    op.execute("""
        CREATE FUNCTION content.web_opens(space uuid) RETURNS text
        LANGUAGE sql STABLE SET search_path = '' AS $$
            SELECT coalesce((SELECT opens FROM content.web_choices WHERE workspace_id = $1
                             ORDER BY id DESC LIMIT 1), 'closed')
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION content.web_opens(uuid) TO learniverse_app")


def _imports() -> None:
    # address: as it was given. opened_address: the one that answered, after every move.
    op.execute("""
        CREATE TABLE content.imports (
            workspace_id uuid NOT NULL,
            id uuid NOT NULL,
            profile_id uuid NOT NULL,
            address text NOT NULL CHECK (length(address) BETWEEN 1 AND 2000),
            job_id uuid,
            asked_at timestamptz NOT NULL DEFAULT now(),
            document_id uuid,
            opened_address text CHECK (length(opened_address) BETWEEN 1 AND 2000),
            opened_at timestamptz,
            PRIMARY KEY (workspace_id, id),
            CONSTRAINT all_or_nothing CHECK (num_nonnulls(document_id, opened_address, opened_at) IN (0, 3)),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, document_id) REFERENCES content.documents ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, job_id) REFERENCES ops.jobs ON DELETE SET NULL (job_id)
        )
    """)
    for columns in ("profile_id, id DESC", "document_id", "job_id"):
        name = columns.split("_")[0]
        op.execute(f"CREATE INDEX imports_{name} ON content.imports (workspace_id, {columns})")
    op.execute("ALTER TABLE content.imports ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.imports FORCE ROW LEVEL SECURITY")
    for name, rule in (
        ("adults_only ON content.imports TO learniverse_app", "USING"),
        ("finding ON content.imports FOR SELECT TO learniverse_owner", "USING"),
        ("writing ON content.imports FOR UPDATE TO learniverse_owner", "USING"),
        ("keeping ON content.documents FOR INSERT TO learniverse_owner", "WITH CHECK"),
    ):
        op.execute(f"CREATE POLICY {name} {rule} (workspace_id = {ADULT})")
    # A document never loses where it comes from: its address goes with it, and not before.
    op.execute("""
        CREATE POLICY not_before_its_document ON content.imports AS RESTRICTIVE FOR DELETE TO learniverse_app
        USING (document_id IS NULL)
    """)
    op.execute("""
        GRANT SELECT, DELETE, INSERT (workspace_id, id, profile_id, address, job_id)
            ON content.imports TO learniverse_app
    """)


def _opening() -> None:
    # The door is read here, just before the address leaves.
    op.execute(f"""
        CREATE FUNCTION content.open_import(job uuid, attempt integer)
        RETURNS TABLE (address text, opens text)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT imports.address, content.web_opens(imports.workspace_id)
            FROM content.imports, ops.jobs
            WHERE {ASKED} AND jobs.state = 'running' AND jobs.attempts = $2
        $$
    """)
    op.execute(f"GRANT EXECUTE ON FUNCTION content.open_import(uuid, integer) TO {WORKER}")


def _keeping() -> None:
    # In the transaction that completes the job, so a completed job without a document is this one.
    # The same lock as the page that adds a document: two of one family are counted one after the other.
    op.execute(f"""
        CREATE FUNCTION content.keep_import(
            job uuid, opened text, digest text, kind text, width integer, height integer, content bytea,
            most_bytes bigint, most_documents integer
        ) RETURNS text
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
            #variable_conflict use_column
            DECLARE
                mine content.imports;
                kept uuid;
            BEGIN
                SELECT imports.* INTO mine FROM content.imports, ops.jobs
                WHERE {ASKED} AND jobs.state = 'completed' AND imports.document_id IS NULL
                FOR UPDATE OF imports;
                IF NOT FOUND THEN RETURN 'import_gone'; END IF;
                IF content.web_opens(mine.workspace_id) = 'closed' THEN RETURN 'web_closed'; END IF;
                PERFORM pg_advisory_xact_lock(hashtextextended('content.documents ' || mine.workspace_id, 0));
                SELECT id INTO kept FROM content.documents
                WHERE workspace_id = mine.workspace_id AND profile_id = mine.profile_id AND digest = $3;
                IF kept IS NULL THEN
                    IF (SELECT count(*) >= $9 OR coalesce(sum(size), 0) + octet_length($7) > $8
                        FROM content.documents WHERE workspace_id = mine.workspace_id)
                    THEN RETURN 'no_room'; END IF;
                    INSERT INTO content.documents
                        (workspace_id, profile_id, digest, kind, width, height, content)
                    VALUES (mine.workspace_id, mine.profile_id, $3, $4, $5, $6, $7)
                    RETURNING id INTO kept;
                END IF;
                UPDATE content.imports SET document_id = kept, opened_address = $2, opened_at = now()
                WHERE workspace_id = mine.workspace_id AND id = mine.id;
                RETURN 'kept';
            END
        $$
    """)
    op.execute(f"""
        GRANT EXECUTE ON FUNCTION
            content.keep_import(uuid, text, text, text, integer, integer, bytea, bigint, integer) TO {WORKER}
    """)

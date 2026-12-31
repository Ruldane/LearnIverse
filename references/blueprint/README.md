# Blueprint cards

`v1/` is the owner's master plan, edition 1.0 of 2026-12-31, split into one card per section. It is written in French and
is a snapshot: **never edit a card**. A design change is an ADR. A new edition becomes `v2/`.

| | |
|---|---|
| Source | `LEARNIVERSE_MASTER_PLAN.md`, 2,207 lines, kept by the owner outside Git |
| SHA-256 | `40cbd159a3afacb1a00372221ac02d76cba837524b8ca2e45a8c756905256fbd` |
| Result | 28 cards and [INDEX.md](v1/INDEX.md) |
| Tool | `scripts/bootstrap/split_guide.py` |

The non-empty lines of the cards were compared with the source on 2026-12-31: identical, except for the internal links.

## Load only what the work needs

| Work | Cards |
|---|---|
| Start as an agent | [s01](v1/s01.md), [s05](v1/s05.md), [s23](v1/s23.md) |
| Split and coordinate | [s04](v1/s04.md), [s06](v1/s06.md), [s21c](v1/s21c.md) |
| Docker, new computer, keys | [s19](v1/s19.md), [s13](v1/s13.md) |
| Data and migrations | [s07](v1/s07.md), [s18](v1/s18.md) |
| New action, HTTP or MCP | [s08](v1/s08.md), [s08b](v1/s08b.md), [s18](v1/s18.md) |
| Countries, programs, sources | [s09](v1/s09.md), [s10](v1/s10.md) |
| Import and OCR | [s11](v1/s11.md) |
| Search and context | [s12](v1/s12.md) |
| Learning brief in a model call | [s12](v1/s12.md), [s14](v1/s14.md), [s21a](v1/s21a.md) |
| Deep Agent | [s21b](v1/s21b.md), [s21c](v1/s21c.md) |
| Screens, labs, voice, print | [s15](v1/s15.md), [s16](v1/s16.md) |
| Family, class, marketplace | [s17](v1/s17.md) |
| Tests, evaluation, delivery | [s20](v1/s20.md), [s21](v1/s21.md), [s22](v1/s22.md) |

## Import a new edition

```bash
docker compose run --rm --entrypoint python tools -m scripts.bootstrap.split_guide LEARNIVERSE_MASTER_PLAN.md references/blueprint/v2
```

The tool refuses to write into an existing folder.

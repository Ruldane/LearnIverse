"""A worksheet for whoever is signed in, and its answer key for an adult only. To read, or as a file."""

from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.exports.public import Exports, Page, Paper
from learniverse.modules.identity.public import SignIn
from learniverse.modules.learners.public import ChosenWorlds
from learniverse.modules.lessons.public import AnswerKey, AskedWorld, Worksheet, Worksheets, sheet_for
from learniverse.transports.http.access import adult, anybody
from learniverse.transports.http.errors import NO_STORE

type Name = Literal["unit_fractions"]


def create_router(
    sign_in: SignIn, worksheets: Worksheets, chosen: ChosenWorlds, exports: Exports
) -> APIRouter:
    router = APIRouter(prefix="/worksheets", tags=["lessons"])

    @router.get("/{name}")
    async def to_print(
        name: Name,
        locale: Language,
        actor: Annotated[Actor, Depends(anybody(sign_in))],
        world: AskedWorld = "mat",
    ) -> Worksheet:
        return worksheets.worksheet(locale, await sheet_for(chosen, actor, world))

    @router.get("/{name}/answers")
    async def answer_key(
        name: Name, locale: Language, _: Annotated[Actor, Depends(adult(sign_in))]
    ) -> AnswerKey:
        return worksheets.answers(locale)

    @router.get("/{name}/pdf")
    async def worksheet_file(
        name: Name,
        locale: Language,
        paper: Paper,
        actor: Annotated[Actor, Depends(anybody(sign_in))],
        world: AskedWorld = "mat",
    ) -> Response:
        sheet = worksheets.worksheet(locale, await sheet_for(chosen, actor, world))
        return await _file(exports, actor, "worksheet", locale, paper, sheet)

    @router.get("/{name}/answers/pdf")
    async def answer_key_file(
        name: Name, locale: Language, paper: Paper, actor: Annotated[Actor, Depends(adult(sign_in))]
    ) -> Response:
        return await _file(exports, actor, "answers", locale, paper, worksheets.answers(locale))

    return router


async def _file(
    exports: Exports,
    actor: Actor,
    page: Page,
    language: Language,
    paper: Paper,
    document: Worksheet | AnswerKey,
) -> Response:
    made = await exports.pdf(actor, page, language, paper, asdict(document))
    drawn = (
        f"{page}-{document.world}" if isinstance(document, Worksheet) and document.world != "mat" else page
    )
    name = f"learniverse-{drawn}-{document.version}-{language}-{paper}.pdf"
    headers = {**NO_STORE, "Content-Disposition": f'attachment; filename="{name}"'}
    return Response(made, media_type="application/pdf", headers=headers)

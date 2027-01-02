"""HTTP process of the application."""

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from typing import NamedTuple

import httpx2
from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy.engine import URL

from learniverse.actions.dispatcher import Dispatcher
from learniverse.adapters.oidc.provider import OidcProvider
from learniverse.adapters.oidc.settings import OidcSettings, oidc_settings
from learniverse.adapters.postgres.connection import async_engine, database_url
from learniverse.adapters.postgres.readiness import schema_is_ready
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.bootstrap.catalog import postgres_catalog
from learniverse.modules.assessment.adapters.given_answers import PostgresGivenAnswers
from learniverse.modules.assessment.adapters.given_problem_answers import PostgresGivenProblemAnswers
from learniverse.modules.curriculum.adapters.written import WrittenGrades, WrittenPassages
from learniverse.modules.curriculum.public import Grades, Programs
from learniverse.modules.exports.adapters.files import PostgresFiles
from learniverse.modules.exports.adapters.renderer import HttpRenderer
from learniverse.modules.exports.public import Exports, Renderer
from learniverse.modules.identity.adapters.assistants import PostgresAssistants
from learniverse.modules.identity.adapters.repository import PostgresSessions
from learniverse.modules.identity.adapters.workspaces import PostgresWorkspaces
from learniverse.modules.identity.public import SignIn
from learniverse.modules.ingest.adapters.imports import PostgresDoors, PostgresImports
from learniverse.modules.ingest.adapters.invented_engine import InventedEngine
from learniverse.modules.ingest.adapters.readings import PostgresReadings
from learniverse.modules.ingest.adapters.searches import PostgresSearchDesk
from learniverse.modules.ingest.adapters.shelf import PostgresShelf
from learniverse.modules.ingest.adapters.written_words import WrittenWords
from learniverse.modules.ingest.public import Engine, WebSearch
from learniverse.modules.labs.adapters.written import WrittenScenes
from learniverse.modules.learners.adapters.briefs import PostgresBriefs
from learniverse.modules.learners.adapters.chosen_worlds import PostgresChosenWorlds
from learniverse.modules.learners.adapters.followed_programs import PostgresFollowedPrograms
from learniverse.modules.learners.adapters.microphones import PostgresMicrophones
from learniverse.modules.learners.adapters.profiles import PostgresProfiles
from learniverse.modules.learners.adapters.starting_paces import PostgresStartingPaces
from learniverse.modules.learners.public import Profiles
from learniverse.modules.lessons.adapters.accepted import PostgresAcceptedLessons
from learniverse.modules.lessons.adapters.agreed_pages import PostgresAgreedPages
from learniverse.modules.lessons.adapters.drafts import PostgresDrafts
from learniverse.modules.lessons.adapters.facts import WrittenFacts
from learniverse.modules.lessons.adapters.problems import WrittenProblems
from learniverse.modules.lessons.adapters.questions import WrittenQuestions
from learniverse.modules.lessons.adapters.usual_questions import WrittenUsualQuestions
from learniverse.modules.lessons.adapters.worksheets import WrittenWorksheets
from learniverse.modules.lessons.public import DraftReading, Worksheets
from learniverse.modules.media.adapters.listener import HttpListener
from learniverse.modules.media.adapters.speaker import HttpSpeaker
from learniverse.modules.media.public import Listener, Speaker, SpokenAnswers
from learniverse.modules.operations.adapters.job_events import PostgresJobEvents
from learniverse.modules.operations.adapters.receipts import PostgresReceipts
from learniverse.modules.operations.adapters.refusals import PostgresRefusals
from learniverse.modules.retrieval.adapters.encoder import HttpEncoder
from learniverse.modules.retrieval.adapters.search import PostgresSearch
from learniverse.modules.retrieval.public import Encoder, Finder
from learniverse.modules.safeguarding.adapters.alerts import PostgresAlertBook, PostgresAlerts
from learniverse.modules.safeguarding.adapters.written import WrittenSigns, written_sense
from learniverse.modules.safeguarding.public import Guard
from learniverse.modules.sources.adapters.looks import PostgresLooks
from learniverse.modules.sources.adapters.written import WrittenSources
from learniverse.modules.sources.public import Sources
from learniverse.modules.tutoring.adapters.past_sessions import PostgresPastSessions
from learniverse.modules.tutoring.adapters.troubles import PostgresTroubles
from learniverse.modules.tutoring.public import (
    LessonRecords,
    ProblemRecords,
    Questions,
    SkillMemory,
    Starts,
    TodayForAdults,
)
from learniverse.transports.http import (
    actions,
    agreed_pages,
    alerts,
    assistant,
    auth,
    briefs,
    documents,
    errors,
    followed_programs,
    health,
    imports,
    jobs,
    lesson_drafts,
    lessons,
    me,
    microphones,
    profiles,
    programs,
    questions,
    readings,
    search,
    searches,
    sources,
    speech,
    spoken_answers,
    studio,
    worksheets,
    workspaces,
)


class Voices(NamedTuple):
    """Ours, that reads a passage, and who understands the one of a child."""

    speaker: Speaker
    listener: Listener


def create_app(is_ready: health.Probe) -> FastAPI:
    # The schema is generated into contracts/, never served by the running process.
    app = FastAPI(title="Learniverse API", openapi_url=None)
    errors.install(app)
    app.include_router(health.create_router(is_ready))
    return app


def _voices(sign_in: SignIn, microphones: PostgresMicrophones, voices: Voices) -> APIRouter:
    router = speech.create_router(sign_in, voices.speaker)
    scenes = WrittenScenes()
    answers = SpokenAnswers(microphones, voices.listener)
    router.include_router(spoken_answers.create_router(sign_in, answers, scenes))
    router.include_router(studio.create_router(sign_in, scenes))
    return router


def _worksheets(sign_in: SignIn, begin: Transactions, renderer: Renderer) -> APIRouter:
    exports = Exports(PostgresFiles(begin), renderer)
    return worksheets.create_router(
        sign_in, Worksheets(WrittenWorksheets()), PostgresChosenWorlds(begin), exports
    )


def _written_lessons(sign_in: SignIn, children: Profiles, begin: Transactions, recipient: str) -> APIRouter:
    router = APIRouter()
    drafts = DraftReading(PostgresDrafts(begin, recipient), WrittenFacts(), WrittenQuestions())
    router.include_router(lesson_drafts.create_router(sign_in, children, drafts))
    agreed = PostgresAgreedPages(begin, recipient)
    router.include_router(agreed_pages.create_router(sign_in, children, agreed, recipient))
    return router


def _questions(sign_in: SignIn, begin: Transactions, encoder: Encoder) -> APIRouter:
    guard = Guard(WrittenSigns().all(), encoder, written_sense())
    return questions.create_router(sign_in, Questions(guard, PostgresAlerts(begin), WrittenUsualQuestions()))


def build(
    database: URL,
    oidc: OidcSettings,
    renderer: Renderer,
    encoder: Encoder,
    voices: Voices,
    recipient: str,
    search_by: Engine,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> FastAPI:
    """Starts even when everything that it calls is down, and recovers alone.

    `recipient` is the provider that the gateway asks: an adult reads its name before they agree.
    """
    engine = async_engine(database)
    provider = OidcProvider(oidc, transport)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await provider.aclose()
        await engine.dispose()

    app = create_app(lambda: schema_is_ready(engine))
    app.router.lifespan_context = lifespan
    business = APIRouter(prefix="/api/v1", dependencies=[Depends(errors.business_rules(oidc.public_url))])
    begin = Transactions(engine)
    sign_in = SignIn(provider, PostgresSessions(begin))
    business.include_router(auth.create_router(sign_in, oidc.public_url))
    spaces, children = PostgresWorkspaces(begin), PostgresProfiles(begin)
    business.include_router(me.create_router(sign_in, spaces, children))
    business.include_router(workspaces.create_router(sign_in, spaces))
    business.include_router(profiles.create_router(sign_in, children, oidc.public_url))
    allowed = PostgresMicrophones(begin)
    business.include_router(microphones.create_router(sign_in, allowed))
    business.include_router(_voices(sign_in, allowed, voices))
    business.include_router(briefs.create_router(sign_in, children, PostgresBriefs(begin)))
    business.include_router(documents.create_router(sign_in, children, PostgresShelf(begin)))
    given_addresses = imports.create_router(sign_in, children, PostgresDoors(begin), PostgresImports(begin))
    business.include_router(given_addresses)
    business.include_router(readings.create_router(sign_in, children, PostgresReadings(begin)))
    finder = Finder(PostgresSearch(begin), encoder)
    business.include_router(search.create_router(sign_in, children, finder))
    past, given = PostgresPastSessions(begin), PostgresGivenAnswers(begin)
    records = LessonRecords(past, given, PostgresTroubles(begin))
    problem_records = ProblemRecords(PostgresGivenProblemAnswers(begin), WrittenProblems())
    memory = SkillMemory(past, given)
    starts = Starts(PostgresStartingPaces(begin), memory, PostgresAcceptedLessons(begin))
    today = TodayForAdults(starts, PostgresBriefs(begin), memory, past)
    business.include_router(lessons.create_router(sign_in, children, records, problem_records, today))
    business.include_router(_written_lessons(sign_in, children, begin, recipient))
    business.include_router(_worksheets(sign_in, begin, renderer))
    registry = Sources(WrittenSources(), PostgresLooks(begin))
    business.include_router(sources.create_router(sign_in, registry))
    business.include_router(programs.create_router(sign_in, Programs(WrittenPassages(), registry)))
    grades, followed = Grades(WrittenGrades(), registry), PostgresFollowedPrograms(begin)
    web_search = WebSearch(WrittenWords(), grades, PostgresSearchDesk(begin), search_by)
    business.include_router(searches.create_router(sign_in, web_search))
    business.include_router(followed_programs.create_router(sign_in, children, grades, followed))
    business.include_router(assistant.create_router(sign_in, children, PostgresAssistants(begin)))
    dispatcher = Dispatcher(
        postgres_catalog(begin, oidc.public_url), PostgresRefusals(begin), PostgresReceipts(begin)
    )
    business.include_router(actions.create_router(sign_in, dispatcher))
    business.include_router(_questions(sign_in, begin, encoder))
    business.include_router(alerts.create_router(sign_in, PostgresAlertBook(begin)))
    business.include_router(jobs.create_router(sign_in, PostgresJobEvents(begin)))
    app.include_router(business)
    return app


def search_engine(environment: Mapping[str, str]) -> Engine:
    """A name that is not known stops the process: a real one is the decision of the owner, see ADR 0062."""
    name = environment.get("SEARCH_ENGINE", "")
    if name != "fixture":
        raise SystemExit(f"SEARCH_ENGINE is {name!r}, see docs/data/web-search.md.")
    return InventedEngine()


def from_environment() -> FastAPI:
    renderer = HttpRenderer(os.environ["RENDERER_ORIGIN"])
    encoder = HttpEncoder(os.environ["ENCODER_ORIGIN"])
    voices = Voices(HttpSpeaker(os.environ["SPEAKER_ORIGIN"]), HttpListener(os.environ["LISTENER_ORIGIN"]))
    return build(
        database_url(os.environ),
        oidc_settings(os.environ),
        renderer,
        encoder,
        voices,
        os.environ["AI_PROVIDER"],
        search_engine(os.environ),
    )

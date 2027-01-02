"""Every action of the product, by name. Each process that offers actions builds this same catalog."""

from learniverse.actions.catalog import Catalog
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.modules.assessment.adapters.attempts import PostgresAttempts
from learniverse.modules.assessment.adapters.given_answers import PostgresGivenAnswers
from learniverse.modules.assessment.adapters.problem_answers import PostgresProblemAnswers
from learniverse.modules.assessment.public import Attempts, ProblemAnswers
from learniverse.modules.learners.actions.profile_get import profile_get
from learniverse.modules.learners.actions.view_choose import view_choose
from learniverse.modules.learners.actions.view_get import view_get
from learniverse.modules.learners.actions.world_choose import world_choose
from learniverse.modules.learners.actions.world_get import world_get
from learniverse.modules.learners.adapters.chosen_views import PostgresChosenViews
from learniverse.modules.learners.adapters.chosen_worlds import PostgresChosenWorlds
from learniverse.modules.learners.adapters.profiles import PostgresProfiles
from learniverse.modules.learners.adapters.starting_paces import PostgresStartingPaces
from learniverse.modules.learners.public import ChosenViews, ChosenWorlds, Profiles, StartingPaces
from learniverse.modules.lessons.actions.first_activity_get import first_activity_get
from learniverse.modules.lessons.actions.worksheet_get import worksheet_get
from learniverse.modules.lessons.adapters.accepted import PostgresAcceptedLessons
from learniverse.modules.lessons.adapters.problems import WrittenProblems
from learniverse.modules.lessons.adapters.questions import WrittenQuestions
from learniverse.modules.lessons.adapters.statements import WrittenStatements
from learniverse.modules.lessons.adapters.worksheets import WrittenWorksheets
from learniverse.modules.lessons.public import AcceptedLessons, Worksheets
from learniverse.modules.safeguarding.actions.alert_raise import alert_raise
from learniverse.modules.safeguarding.adapters.alerts import PostgresAlerts
from learniverse.modules.safeguarding.public import Alerts
from learniverse.modules.teachers.actions.teacher_choose import teacher_choose
from learniverse.modules.teachers.actions.teacher_list import teacher_list
from learniverse.modules.teachers.adapters.chosen import PostgresChosenTeachers
from learniverse.modules.teachers.adapters.written import WrittenTeachers
from learniverse.modules.teachers.public import ChosenTeachers
from learniverse.modules.tutoring.actions.attempt_submit import attempt_submit
from learniverse.modules.tutoring.actions.explanation_submit import explanation_submit
from learniverse.modules.tutoring.actions.hint_request import hint_request
from learniverse.modules.tutoring.actions.lesson_get import lesson_get
from learniverse.modules.tutoring.actions.lesson_start import lesson_start
from learniverse.modules.tutoring.actions.problem_get import problem_get
from learniverse.modules.tutoring.actions.problem_submit import problem_submit
from learniverse.modules.tutoring.actions.today_get import today_get
from learniverse.modules.tutoring.actions.trouble_report import trouble_report
from learniverse.modules.tutoring.adapters.past_sessions import PostgresPastSessions
from learniverse.modules.tutoring.adapters.sessions import PostgresSessions
from learniverse.modules.tutoring.adapters.troubles import PostgresTroubles
from learniverse.modules.tutoring.public import (
    PastSessions,
    Problems,
    Sessions,
    SkillMemory,
    Starts,
    Today,
    Troubles,
)


def postgres_catalog(begin: Transactions, public_url: str) -> Catalog:
    past = PostgresPastSessions(begin)
    return create_catalog(
        PostgresProfiles(begin),
        PostgresStartingPaces(begin),
        PostgresChosenTeachers(begin),
        PostgresChosenWorlds(begin),
        PostgresChosenViews(begin),
        PostgresSessions(begin),
        PostgresAttempts(begin),
        PostgresProblemAnswers(begin),
        PostgresAcceptedLessons(begin),
        PostgresAlerts(begin),
        PostgresTroubles(begin),
        past,
        SkillMemory(past, PostgresGivenAnswers(begin)),
        public_url,
    )


def create_catalog(
    profiles: Profiles,
    paces: StartingPaces,
    chosen: ChosenTeachers,
    worlds: ChosenWorlds,
    views: ChosenViews,
    sessions: Sessions,
    attempts: Attempts,
    problem_answers: ProblemAnswers,
    accepted: AcceptedLessons,
    alerts: Alerts,
    troubles: Troubles,
    past: PastSessions,
    memory: SkillMemory,
    public_url: str,
) -> Catalog:
    questions, starts = WrittenQuestions(), Starts(paces, memory, accepted)
    problems, problem_texts = Problems(paces, problem_answers), WrittenProblems()
    return Catalog(
        [
            profile_get(profiles),
            first_activity_get(paces, WrittenStatements()),
            worksheet_get(Worksheets(WrittenWorksheets()), f"{public_url}/print"),
            teacher_list(WrittenTeachers(), chosen),
            teacher_choose(chosen),
            world_get(worlds),
            world_choose(worlds),
            view_get(views),
            view_choose(views),
            alert_raise(alerts),
            lesson_get(sessions, attempts, accepted, questions, memory),
            lesson_start(sessions, attempts, accepted, questions, starts),
            today_get(Today(starts, memory, past)),
            hint_request(sessions, attempts, accepted, questions),
            attempt_submit(sessions, attempts, accepted, questions, memory),
            explanation_submit(sessions, attempts, accepted, questions),
            trouble_report(sessions, attempts, accepted, troubles),
            problem_get(problems, problem_texts),
            problem_submit(problems, problem_answers, problem_texts),
        ]
    )

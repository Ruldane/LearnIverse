<p align="center">
  <img src="docs/images/cover.webp" width="100%" alt="A school sheet on a cutting mat with Learniverse written by hand, next to the start page in English and in French.">
</p>

<p align="center">
  <b>The goal: a child photographs a worksheet. A teacher they chose explains it,<br>proposes an activity, watches the answer and adapts.</b>
</p>

<p align="center">
  <a href="#start-it">Start it</a> ·
  <a href="#what-works-today">What works today</a> ·
  <a href="#how-it-is-built">How it is built</a> ·
  <a href="#rules-that-protect-learners">Protection of learners</a> ·
  <a href="#the-road-ahead">Road ahead</a> ·
  <a href="docs/INDEX.md">Documentation</a>
</p>

<p align="center">
  <a href="https://github.com/Ruldane/LearnIverse/actions/workflows/checks.yml"><img alt="Result of the checks on main" src="https://github.com/Ruldane/LearnIverse/actions/workflows/checks.yml/badge.svg?branch=main"></a>
  <img alt="Under construction" src="https://img.shields.io/badge/state-under_construction-c2185b">
  <img alt="Python 3.13" src="https://img.shields.io/badge/Python-3.13-23306b">
  <img alt="React 19" src="https://img.shields.io/badge/React-19-23306b">
  <img alt="TypeScript 6" src="https://img.shields.io/badge/TypeScript-6-23306b">
  <img alt="PostgreSQL 18" src="https://img.shields.io/badge/PostgreSQL-18-23306b">
  <img alt="Keycloak 26.8" src="https://img.shields.io/badge/Keycloak-26.8-23306b">
  <img alt="Only Docker is needed" src="https://img.shields.io/badge/you_need-only_Docker-1f46c7">
</p>

> [!IMPORTANT]
> **There is one short lesson here, on fractions.** You can start the application, sign in with a fictional account, open a
> family space and give each child a profile, where the lesson waits. Code checks each answer. No teacher has reviewed it, and
> no AI model is connected. Never enter real information about anyone.

## The idea

A wrong answer in math is not always a math problem. Sometimes the child did not understand the sentence.
Learniverse is designed to tell the two apart, and to change the way it explains instead of repeating itself louder.

| Who | What Learniverse is meant to do for them |
|---|---|
| **A family** | Photograph the worksheet, choose a teacher, and get an activity that fits the child, not the average |
| **A teacher** | See every objective, its source and its answer key, then publish a version to a class |
| **An adult** | Learn with the same tools, without any school |

This is the goal. The next section is the truth.

## What works today

<p align="center">
  <img src="docs/images/sign-in.webp" width="720" alt="Animation: the start page writes its answers by hand, a fictional parent signs in, and the page then answers: yes, you are.">
</p>

<p align="center"><sub>Recorded in the real application. The page looks like a school sheet, and answers by hand.</sub></p>

| | State |
|---|---|
| Start page in English and French, usable with a keyboard and on a small phone | ✅ Works |
| Sign in and sign out, with fictional accounts | ✅ Works |
| Database with one restricted role per process, and migrations | ✅ Works |
| Private family spaces: the database itself refuses the rows of another family | ✅ Works |
| A profile per child: the database refuses the work of a brother or a sister | ✅ Works, still empty |
| An adult says how a lesson should start for each child, and only adults can read it | ✅ Works |
| Two children get two different first maths problems, chosen from what the adult said | ✅ Works, three problems |
| The child answers that problem one question at a time. Code judges a number or a choice, and a smaller question follows a difficulty | ✅ Works, no teacher has reviewed the questions |
| A child chooses one of three written teachers, drawn like things of a pencil case | ✅ Works, one sentence each, no conversation |
| A child compares unit fractions, gets paper strips after a difficulty or when they ask, stops and finds the lesson again | ✅ Works, eight questions, no teacher has reviewed them |
| A child listens to the lesson, and the words that are heard are marked. The voice is one of their device, or one of ours that runs on this computer. They hear three speeds, and choose | ✅ Works in English and in French. Nothing goes to the Internet |
| An adult opens the microphone for one child, who tries it and sees a bar move. The adult takes it back in the middle, and it closes at once. | ✅ Works. The sound stays in the page |
| A child writes a question in the lesson. What looks like a danger is read first: the help numbers appear and the person in charge is told. A usual question gets a written answer | ✅ Works in English and in French, on invented sentences. Some dangers will be missed. The words stay on this computer and are not kept |
| When an adult agrees, a child holds a button and says their answer. They read what was understood and say yes before it counts | ✅ Works in English and in French, with synthetic voices. No child has tried it. The sound stays on this computer and is thrown away |
| A child rehearses a conversation with a puppet: they choose one of three lines, play a difficult passage again, and can say the line aloud when an adult agrees. Two role cards can be printed | ✅ Works, three conversations in English and in French. No line is wrong and nothing is kept. No teacher has reviewed them |
| An adult reads what each child did in the lesson and in the problem, as facts, and the child is told | ✅ Works, no level and no advice |
| The child and the adult each read what is used today. The adult reads why, the child never does | ✅ Works |
| When lessons on several days do not agree with what the adult wrote, a change is proposed with its facts. Only the adult changes it | ✅ Works, two cases, no teacher has reviewed them |
| One worksheet to print or download as a PDF, on A4 or Letter, drawn apart for each of the three places, and its answer key for an adult only | ✅ Works, no teacher has reviewed them |
| An adult keeps photos and PDFs from school for one child, has their text read on this computer, and corrects it line by line | ✅ Works, no backup yet, so fictional documents only |
| An adult finds a page of one child by its words, or perhaps by its meaning, and the text opens at the line | ✅ Works, weaker in Arabic |
| An adult asks for a lesson, reads it with its answers, and accepts it before the child sees it | ✅ Works. Claude wrote one in a trial with an invented child. The usual start uses an invented lesson |
| A child finds who to call when something is wrong in their life, and tells the owner of the application with one touch. The owner reads it on a page that no family can open | ✅ Works. No e-mail leaves before [a mail account](docs/runbooks/alert-mail.md) is given, and no person of child protection has read the words |
| An adult reads the exact words of a school page before they can leave with a lesson, and takes the yes back at any time | ✅ Works, and today nothing leaves |
| An adult sees where four official programs ask for what the lesson teaches | ✅ Works, no teacher has reviewed it |
| Other lessons and worksheets | ⬜ Not written |

[docs/status.md](docs/status.md) is the only place that says "done", always with evidence that can be replayed.

## Start it

You need Git and Docker with Compose v2. No Python, no Node, no provider key.

```bash
git clone https://github.com/Ruldane/LearnIverse.git learniverse
cd learniverse
docker compose -f infra/compose/bootstrap.yaml run --rm bootstrap init
docker compose up --detach --wait --build
```

Open <http://127.0.0.1:8080>. The first answer should be "Yes, it answers."

With an AI agent, open the folder and say "I just cloned this". [AGENTS.md](AGENTS.md#someone-just-cloned-this) tells it what to do.

`bootstrap init` makes the settings and passwords of your computer. They stay in `.env` and `.secrets/`, which Git ignores.

**Sign in** as `demo-parent` or `demo-teacher`. Their password was made on your computer. Copy it without showing it:

| System | Command |
|---|---|
| Windows, in PowerShell | `Get-Content .secrets/identity_demo_password \| Set-Clipboard` |
| macOS | `pbcopy < .secrets/identity_demo_password` |
| Linux | `xclip -selection clipboard < .secrets/identity_demo_password` |

**Stop** with `docker compose stop`. Your data stays.

Port 8080 busy? Change `EDGE_PORT` in `.env`, then start again. Any other problem:
[known problems](docs/runbooks/fresh-clone.md#known-problems).

## How it is built

This is what runs today. One door is open, on your computer only.

<img src="docs/images/architecture.webp" width="100%" alt="The browser reaches edge, the only open port. Edge leads to web, api and identity. Api and identity use PostgreSQL, which has no way out. Api calls identity. Migrate runs once on PostgreSQL.">

Not drawn yet: `mcp`, a second door behind `edge` for the applications that an adult connects, see
[how to connect one](docs/mcp/connect.md).

- **One application, clear modules.** A module reaches another one through its public file only. A test refuses the rest.
- **One catalog of actions.** The website and MCP clients go through the same door, with the same rights. The tutor will too.
- **The model proposes, the server decides.** No text written by a model will choose a right, a budget or a tool.

The first two rules are checked today. The third shapes the code to come.
See the [target design](docs/architecture/context.md) and [why each choice was made](docs/adr/README.md).

## Rules that protect learners

Learniverse is designed for children too, so protection comes before features.

| Already enforced | Comes with the feature that needs it |
|---|---|
| The database checks the family and the child before it shows a row | Answer keys never sent to a learner |
| A child leaves their profile only with the password of the adult | An adult chooses what a tutor may keep and send |
| Sign-in keeps an opaque identifier, no name and no email | Every AI action goes through one common list of allowed actions |
| No token is stored in the browser, and scripts cannot read the session | Provider keys readable by one process only |
| Every process reads its own passwords only, and the database has no way out to the Internet | Documents and web pages treated as data, never as orders |

A child in distress or danger finds help numbers and can tell the owner. No person of child protection has read these words yet,
and that comes before any real child. It is the first line of the [open risks](docs/architecture/risks.md).

## How a step becomes "done"

1. A test fails first, for the expected reason.
2. The smallest change makes it pass.
3. Protections are removed one at a time in a copy, to see whether a test notices.
4. The result is started again from a new clone.
5. GitHub runs the same checks after every push.
6. The ticket says what was proven, **and what was not tested**.

For sign-in, twenty protections were removed that way. Nineteen were noticed at once. The twentieth showed a weak test, which
was then made stronger. The whole story is in [ticket T02-b](docs/tickets/T02/T02-b.md).

<details>
<summary><b>Run every check yourself</b></summary>

```bash
docker compose build checks
docker compose run --rm checks all
docker compose run --rm --build backend-checks
docker compose run --rm --build web-checks
docker compose -f infra/compose/integration.yaml up --build --exit-code-from integration
docker compose -f infra/compose/integration.yaml down
```

With the application running, the tests in a real browser:

```bash
docker compose run --rm --build e2e --grep @up
```

[What each check proves](docs/quality/checks.md)

</details>

## The road ahead

<img src="docs/images/road.webp" width="100%" alt="Five steps. 1, foundations, T00 to T02, we are here. 2, first lesson on fractions, T03 to T07. 3, your documents and lessons with AI, T08 to T13. 4, voice, family and classroom, T14 to T22. 5, pilot then marketplace, T23 and T24.">

The picture was drawn in the first step. We are now in the third. The first lesson works without any AI key. There is no date: a step ends when it is proven.
The full order is in the [roadmap](docs/tickets/roadmap.md).

## Find your way

| Folder | What is inside |
|---|---|
| [`apps/web`](apps/web) | The page, in React |
| [`apps/backend`](apps/backend) | The API, the worker and the database migrations, in Python |
| [`apps/extractor`](apps/extractor) | Opens the documents that people send, in a process with nothing to lose |
| [`apps/fetcher`](apps/fetcher) | Opens an address of the web when an adult gives one, and looks at the official sources again. Closed in the usual installation |
| [`apps/encoder`](apps/encoder) | Reads the meaning of a page with a local model, without network |
| [`apps/speaker`](apps/speaker) | Reads a lesson aloud where the device has no voice, without network |
| [`apps/listener`](apps/listener) | Finds which answer or which written line a child said, without network, and keeps nothing |
| [`infra`](infra) | The proxy, the database roles, the sign-in service |
| [`docs`](docs/INDEX.md) | Decisions, tickets, evidence, design |
| [`references/blueprint`](references/INDEX.md) | The original plan, in short cards, in French |
| [`.claude`](.claude) | Skills and roles for the coding agents that work here |

People and coding agents follow the same contract: [AGENTS.md](AGENTS.md). To contribute, start with
[CONTRIBUTING.md](CONTRIBUTING.md). To report a vulnerability, read [SECURITY.md](SECURITY.md) first, and open no public issue.

**License:** none has been chosen yet. Until then, the code can be read here, but no permission to reuse it is given.

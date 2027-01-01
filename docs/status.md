# Status

Updated: 2027-01-01. States: not started, in progress, done. "Done" means that the evidence can be replayed.

## Now

| | |
|---|---|
| Active lot | T12, a model writes a lesson, and code decides if it may be used. Cut in [eight tickets](tickets/T12/README.md) |
| Next eligible ticket | T12-e2: the page where an adult asks for a lesson, reads it and decides, and its words on the page of the child. Its sheet is to be written. T10 is finished. T09 is closed by a person only: see R4 |
| Handoff | [T12](handoffs/T12.md) |
| Application | A start page on `127.0.0.1:8080` where a fictional person signs in, opens a family space, adds children, says how a lesson should start for each, opens the profile of one, and opens one to an MCP client. A child finds one maths problem to solve on paper, chosen from what the adult said, and chooses one of three written teachers. Nothing corrects that problem. On `/learn`, the child does a first lesson on fractions, judged by code. `/print` gives one worksheet to print or to download as a PDF, and its answer key to an adult only. On `/library/import`, an adult puts photos and PDFs from school in the folder of one child. Their text is read, shown under strips of the page, and corrected line by line. They find a page by its words, or perhaps by its meaning. On `/programs`, an adult sees where official texts ask for what the lesson teaches, and says which program a child follows |

## Tickets

| Ticket | State | Evidence |
|---|---|---|
| [T00-a](tickets/T00/T00-a.md) | done | Runbook followed in a new clone. An agent without history found the next ticket, the check and the main risk |
| [T00-b](tickets/T00/T00-b.md) | done | Tests pass. A 401 line file and a forbidden import were refused on this repository |
| T00-b2 | done | 28 cards and an index, content identical to the source |
| [T00-c](tickets/T00/T00-c.md) | done | An agent refused a fictional ticket that broke a privacy rule. Not tested in a real Copilot session |
| [T00-d](tickets/T00/T00-d.md) | done | Shape checked. [Audit skill](quality/audit-skill-evaluation.md) compared in five runs. The other skills and the agents are not measured |
| [T01-a](tickets/T01/T01-a.md) | done | Run twice for real on Windows, digests identical |
| [T01-b](tickets/T01/T01-b.md) | done | 4 tests. Real container healthy, read-only, non root, no published port |
| [T01-c](tickets/T01/T01-c.md) | done | 19 component tests, 13 browser tests with the API running then stopped |
| [T01-d](tickets/T01/T01-d.md) | done | Every push is checked on GitHub. One real [green run](https://github.com/Ruldane/LearnIverse/actions/runs/52975263872), one real [red run](https://github.com/Ruldane/LearnIverse/actions/runs/52975314069) |
| [T02-a](tickets/T02/T02-a.md) | done | 35 tests on a real PostgreSQL. Stop, restart and change of a password tried on the real stack |
| [T02-b](tickets/T02/T02-b.md) | done | 45 tests on sign-in and sessions, real journey with Keycloak in Chromium. Safari and Firefox not tried |
| [T02-c](tickets/T02/T02-c.md) | done | 40 tests on spaces, real journey with two accounts. 21 protections removed one at a time, all noticed. Separates families, not yet two children |
| [T02-d](tickets/T02/T02-d.md) | done | 67 tests on profiles, real journey with Keycloak. 31 protections removed one at a time, all noticed. No content of a child exists yet |
| [T03-a](tickets/T03/T03-a.md) | done | 41 tests on the contract and 2 on the real tables. 28 protections removed one at a time, all noticed |
| [T03-b](tickets/T03/T03-b.md) | done | The page and a real MCP client get the same answers and refusals. Real journey with a second client and Keycloak. 54 protections removed, all noticed. Claude Code, VS Code and Copilot not tried |
| [T03-c](tickets/T03/T03-c.md) | done | A client sees only the tools of its rights. Refusals are counted the same way on both channels, without a child or what was sent. 24 protections removed, all noticed |
| [T04-a](tickets/T04/T04-a.md) | done | An adult says where a lesson starts for each child and subject. The child and the assistants never receive it. 31 protections removed, all noticed. |
| [T04-b](tickets/T04/T04-b.md) | done | Two children of one family get two different first problems, on the page and through MCP. They never receive the reason. 20 protections removed, all noticed. No teacher has read the problems |
| [T04-c](tickets/T04/T04-c.md) | done | A child chooses one of three written teachers and finds it again. Neither the adult nor a brother or sister reads or changes the choice. 21 protections removed, all noticed after three new tests. One sentence for each teacher, no conversation |
| [T05-a](tickets/T05/T05-a.md) | done | Real worker processes killed, paused and woken up: the effect exists once. 45 protections removed, all noticed or held by a second one, after three new tests. No job of a person exists yet, no worker is started |
| [T05-b](tickets/T05/T05-b.md) | done | The same request sent twice, at the same moment, or on the page then by an assistant, has one effect and one answer. First action that writes: choosing a teacher. 33 protections removed, all noticed after one new test. The routes of the adult are not covered |
| [T05-c](tickets/T05/T05-c.md) | done | The history of a job, followed in a real browser that was cut and came back. 32 protections removed: seven were noticed only after the tests were completed. No page shows it and nobody can ask for a job yet |
| [T06-a](tickets/T06/T06-a.md) | done | A lesson that compares two unit fractions, judged by code, found again after a new sign-in, on the page address and through MCP. 35 protections removed: two were noticed only after two more checks. Chance alone succeeds 9 times in 100, after a first path where it did 44. No teacher has read the path |
| [T06-b](tickets/T06/T06-b.md) | done | A child does the whole lesson in a real browser, with the keyboard alone too. 31 protections removed: two were noticed only after a test was corrected. No child and no teacher has tried it |
| [T06-c](tickets/T06/T06-c.md) | done | A child asks for the strips before answering, on the page and through MCP. The answer then counts as helped. 31 protections removed, all noticed after three tests were completed. The previous release cannot read these lessons: the way back is in the sheet |
| [T06-d](tickets/T06/T06-d.md) | done | After a wrong answer, the child says how they chose, or nothing, and the help answers. 37 protections removed, all noticed after three tests were completed. No teacher has read the sentences |
| [T06-e](tickets/T06/T06-e.md) | done | The teacher whom the child chose is in the lesson, and gives a tip with the strips only. 13 rules removed, all noticed after one test was completed. No teacher has read the tips |
| [T06-f](tickets/T06/T06-f.md) | done | An adult reads the last five lessons of one child as facts, and the child is told. 32 rules removed: 29 noticed at once, two after two tests were completed, one is not and the sheet says why. No family has tried it |
| [T07-a](tickets/T07/T07-a.md) | done | A worksheet on A4 or Letter, and its answer key for an adult only. In a real browser, a child received none of the six solutions. 33 rules removed, all noticed after two tests were completed. Not printed on a real printer, no teacher has read it |
| [T07-b](tickets/T07/T07-b.md) | done | The server makes the PDF, in a process without a way out. Another program read the file of the child and found none of the six solutions. 36 rules removed, all noticed after two tests were completed. Two files at the same time, not for a class yet |
| [T07-c](tickets/T07/T07-c.md) | done | A file is made once and kept for a day. PostgreSQL hides a kept answer key from a child. An application reads the exercises without a solution, through MCP. 28 rules removed, all noticed after two new tests |
| [T08-a](tickets/T08/T08-a.md) | done | An adult sends a JPEG, PNG or PDF for one child. Only the adults of the family read it, and PostgreSQL hides it from everybody else. A photo loses its place, date and device. 54 rules removed: two did nothing and are gone, the others are noticed after five tests were completed. A photo with two sizes was a real gap, closed. The page came with T08-b |
| [T08-b](tickets/T08/T08-b.md) | done | In a real browser, an adult turns, cuts, keeps, sees, downloads and erases a page for one child. 59 rules removed, all noticed, ten of them only after tests were completed. A picture that waited 7 seconds before leaving was a real defect, repaired. No real telephone tried |
| [T08-c](tickets/T08/T08-c.md) | done | A page is opened by a process without a secret, a database or a way out, and a worker that reads no table writes its text once. Both were stopped in the middle of 40 pages. 90 rules removed, all noticed, 17 only after tests were completed. An answer that left before the place was free was a real defect, repaired. No real school page tried |
| [T08-d](tickets/T08/T08-d.md) | done | In a real browser, a page was read, then corrected under its own strips, and two adults on one line were both heard. 103 rules removed, all noticed, 14 only after tests were completed. On a narrow screen the strips covered the words: seen on a picture, repaired. No real parent tried it, and the pages of a PDF came with T08-e |
| [T08-e](tickets/T08/T08-e.md) | done | In a real browser, each page of a PDF is shown in strips above its words, from a picture that the extractor makes and that the worker writes once. 67 rules removed: three noticed only after tests were completed, one is not and the sheet says why. No real school PDF tried |
| [T09-a](tickets/T09/T09-a.md) | done | Five official sources of four territories are in a registry: three were opened and read, two refused. No right is allowed without the page that says it, and none is allowed today. 39 rules removed, all noticed, one only after a test was completed. No qualified person has reviewed a source |
| [T09-b](tickets/T09/T09-b.md) | done | In a real browser, an adult reads what France, England and British Columbia ask about comparing two unit fractions, and that California could not be opened. No grade is said equal to another. 61 rules removed, all noticed, one only after a test was completed. An address that the web server did not know was a real defect, repaired. No teacher has checked a passage, and each card says so |
| [T09-c](tickets/T09/T09-c.md) | done | In a real browser, an adult said that one child follows CE1 and another CM2, found them again, and followed the link to the passage. The child got a refusal. 20 grades, each read in a text that was opened. 68 rules removed, two not noticed at first, then completed. It changes one page, not the lesson |
| [T10-a](tickets/T10/T10-a.md) | done | In a real browser, an adult found a page of a real PDF by three words without accents, and the text opened at the line. A correction was found at once, and never for another child. 82 rules removed, six not noticed at first, then completed |
| [T10-b](tickets/T10/T10-b.md) | done | Five free models were compared on invented pages, and the best one runs on the computer, without network. It finds 24, 21, 20 and 14 of 24 pages by other words, in English, French, Spanish and Arabic. T10-c uses it. 43 rules removed, all noticed after five new tests. Its library reported to its maker: switched off. No native speaker has read the questions |
| [T10-c](tickets/T10/T10-c.md) | done | In a real browser, "partager un gâteau" brought the page that says "couper une tarte", as "perhaps" and first of the close ones. A correction ends the old meaning at once, and no page of a sister is compared. Without the model, the words are still searched. 88 rules removed, six not noticed at first, then completed |
| [T10-d](tickets/T10/T10-d.md) | done | 308 questions to the real search, at each push. The right page is shown for 72, 69, 68 and 62 of 72 questions in English, French, Spanish and Arabic, and no page of another child. One order for words and meaning would lose 44 pages: refused by a rule written before. No native speaker has read the questions |
| [T11-a](tickets/T11/T11-a.md) | done | A process answers one command over its own network, with an invented provider. Frozen, it is told as "may have been paid", and never asked again. No other process reaches it, and it reaches nobody. 56 rules removed, three not noticed at first, then completed. Nothing in the application uses it |
| [T11-b](tickets/T11/T11-b.md) | done | A real worker was killed while it waited for the answer: the next one sent nothing, and the call counts at its most. Two ceilings of tokens hold when two orders come together. 60 rules removed: six noticed only after tests were completed, one is repeated by a second one. No job asks a model yet |
| [T11-c](tickets/T11/T11-c.md) | done | Every answer and error of Anthropic has a tested name, against a false network. The library tries once, follows no redirection and takes nothing from the environment. 47 rules removed, all noticed after three tests were added. No key was used and nothing was paid |
| [T11-d](tickets/T11/T11-d.md) | done | OpenAI like Anthropic, and the promises of both are tested by the same tests. A refusal that arrives as an error is still a refusal, and an empty account is not "busy". 112 rules of both removed: nine not noticed at first, eight after tests were completed, one is repeated by a second one. No key exists, nothing was paid |
| [T11-e](tickets/T11/T11-e.md) | done | The first real call: Claude Opus 5.6 answered `ready`, with 238 + 12 tokens. The key is readable by one process only, and only when somebody starts Anthropic. Who asks proves it, or the order is not read. 36 rules removed, all noticed but one, which is repeated by a second one. Nothing in the application uses it |
| [T11-f](tickets/T11/T11-f.md) | done | Ceilings in money. Each call has a cost in millionths of a dollar: the most before the answer, the price of the model after it. A model without a price never counts for nothing. 38 rules removed, all noticed but one, which the table repeats. The amounts are set with the first job that asks a model |
| [T12-a](tickets/T12/T12-a.md) | done | What a model may write for a lesson is a closed shape: words, and pairs of numbers. Code places the answers, judges, and refuses a draft that shows an answer or invents its evidence. 87 rules removed, and the one that no test noticed has a test now. Nothing asks a model yet |
| [T12-b](tickets/T12/T12-b.md) | done | The order for a lesson is compiled from closed choices and passages, under 12,000 tokens with its answer. It has no place for a name. What has no room is left out whole, and without evidence nothing is sent. 38 rules removed, all noticed. Nothing sends it yet |
| [T12-c](tickets/T12/T12-c.md) | done | The writer has written rules with a version, five invented cases, and one chance to repair. What it wrote never comes back in our instructions. 34 rules removed, all noticed. Never run with a real model, and nothing calls it yet |
| [T12-d](tickets/T12/T12-d.md) | done | A job writes a lesson for one child and keeps it once, even when the worker stops in the middle. Only adults of the family can read it. Two ceilings in cents come from `.env`. 52 protections removed, all noticed after seven new tests. Invented provider only, and no page asks for it yet |
| [T12-e](tickets/T12/T12-e.md) | done | An adult asks for a lesson, reads it with its answers and its passages, accepts it or takes it back. The child then gets that one, on the page and through MCP, and nothing before. 41 protections removed, all noticed after the tests were completed, except two that the database doubles. Invented provider only. The routes are there, the page is not |

T12-e2 to T12-g: not started. T13 to T24: not started. T11 is finished, except a key for OpenAI, which only the owner can give. Order and dependencies: [roadmap](tickets/roadmap.md).

## Waiting for the owner

R1 is needed before T12-g. The full list is in [risks](architecture/risks.md).

| Decision | Needed before |
|---|---|
| R1: what the tutor does when a child discloses distress or danger. Decided: an e-mail goes to the owner of the application. Open: what the child reads, whether the family is told | T12-g, the first lesson written by a real model |
| R4: who validates curricula and teaching quality | End of T09 |
| R15: which provider and which agreement, for texts about a real child | The first real child, T12 works with invented ones |
| R12: security contact and software license | Now: the repository is public |

# Architecture decision records

One decision per file. A published record is not rewritten: a new one supersedes it.

| Record | Decision | State |
|---|---|---|
| [0001](0001-modular-monolith.md) | Modular monolith with separate processes | Accepted |
| [0002](0002-agent-asset-locations.md) | One home for skills and agents, distinct skill names | Accepted |
| [0003](0003-import-the-master-plan-as-cards.md) | The master plan is imported as short cards | Accepted |
| [0004](0004-checks-container.md) | Checks run in one offline, read-only container | Accepted |
| [0005](0005-one-local-entry.md) | One local entry, declared networks, web tooling | Accepted |
| [0006](0006-database-roles-and-migrations.md) | One database role per purpose, migrations that only go forward | Accepted |
| [0007](0007-sign-in-through-the-api.md) | Sign-in goes through the API, sessions live in our database | Accepted |
| [0008](0008-workspaces-refused-by-the-database.md) | The database itself refuses the rows of another workspace | Accepted |
| [0009](0009-one-session-one-child.md) | A browser session belongs to the adult or to one child | Accepted |
| [0010](0010-one-contract-per-action.md) | An action enters the catalog only when all it declares is enforced | Accepted |
| [0011](0011-an-assistant-acts-for-one-child.md) | An MCP client signs in through Keycloak and acts for one child | Accepted |
| [0012](0012-refusals-are-counted.md) | A refused call is counted, without a child and without what was sent | Accepted |
| [0013](0013-a-brief-is-closed-choices.md) | What an adult says about a child is a set of closed choices | Accepted |
| [0014](0014-the-server-applies-a-brief-without-showing-it.md) | The server applies a brief without showing it | Accepted |
| [0015](0015-a-child-chooses-a-written-teacher.md) | A child chooses a written teacher | Accepted |
| [0016](0016-a-job-is-finished-by-its-last-claim.md) | A job is finished by its last claim, in the transaction that writes its effect | Accepted |
| [0017](0017-one-request-one-effect.md) | A change and its receipt are one transaction, for every channel | Accepted |
| [0018](0018-the-history-of-a-job.md) | The database writes the history of a job, and a reader comes back by number | Accepted |
| [0019](0019-the-place-in-a-lesson-is-computed.md) | The place of a child in a lesson is computed from judged answers | Accepted |
| [0020](0020-help-that-was-asked-is-kept-with-the-lesson.md) | Help that a child asked for is kept with the lesson | Accepted |
| [0021](0021-what-a-child-says-is-kept-as-their-word.md) | What a child says about a wrong answer is kept as their word | Accepted |
| [0022](0022-a-teacher-gives-a-tip-with-the-strips-only.md) | A teacher gives a tip with the strips only, and is not kept with the lesson | Accepted |
| [0023](0023-an-adult-reads-facts-and-the-child-knows.md) | An adult of the family reads facts about a lesson, and the child knows it | Accepted |
| [0024](0024-a-worksheet-and-its-key-are-two-answers.md) | A worksheet and its answer key are two answers of the server, printed by the browser | Accepted |
| [0025](0025-the-renderer-prints-our-own-page.md) | The renderer prints our own page with the document that it receives | Accepted |
| [0026](0026-a-file-is-kept-for-its-document.md) | A file is kept for its document, not for its person | Accepted |
| [0027](0027-documents-in-the-database.md) | The documents of a child are kept in PostgreSQL, without what a photo hides | Accepted |
| [0028](0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md) | A document is opened by a process with nothing to lose, and a worker writes what it says | Accepted |
| [0029](0029-a-picture-of-each-page-is-kept-with-its-text.md) | A picture of each page of a PDF is made when it is read, and kept with its text | Accepted |
| [0030](0030-the-registry-of-sources-is-a-file-of-the-repository.md) | The registry of official sources is a file of the repository | Accepted |
| [0031](0031-a-passage-is-tied-to-a-skill-never-a-grade-to-a-grade.md) | A passage is tied to a skill, never a grade to a grade | Accepted |
| [0032](0032-a-child-follows-a-grade-from-a-closed-list.md) | A child follows a grade from a closed list | Accepted |
| [0033](0033-the-words-of-a-page-are-kept-in-the-same-transaction.md) | The words of a page are kept in the same transaction as its text | Accepted |
| [0034](0034-a-local-model-chosen-by-measure.md) | A local model, chosen by measure, gives the meaning of a page | Accepted |
| [0035](0035-the-meaning-of-a-page-belongs-to-one-version-of-its-text.md) | The meaning of a page belongs to one version of its text | Accepted |
| [0036](0036-words-first-then-meaning.md) | Pages that hold the words come first, then the closest by meaning | Accepted |
| [0037](0037-one-process-asks-a-provider.md) | One process asks a provider, and silence has a name | Accepted |
| [0038](0038-a-call-is-written-before-it-is-sent.md) | A call is written before it is sent, and counts at its most until its price is known | Accepted |
| [0039](0039-the-habits-of-a-library-are-turned-off.md) | The habits of a provider's library are turned off | Accepted |
| [0040](0040-a-refusal-keeps-its-name.md) | A refusal keeps its name, whatever its form | Accepted |
| [0041](0041-the-key-comes-with-a-second-file.md) | The key and the way out come with a second file | Accepted |
| [0042](0042-a-ceiling-is-in-money.md) | A ceiling is in money | Accepted |
| [0043](0043-a-model-proposes-words-and-pairs-of-numbers.md) | A model proposes words and pairs of numbers, and code makes the lesson | Accepted |
| [0044](0044-what-is-sent-has-no-place-for-a-child.md) | What is sent to a model has no place for a child, and is counted in bytes | Accepted |
| [0045](0045-a-refused-draft-is-asked-again-once.md) | A refused draft is asked again once, without what the model wrote | Accepted |
| [0046](0046-a-draft-belongs-to-adults-until-one-accepts-it.md) | A draft belongs to the adults until one of them accepts it | Accepted |
| [0047](0047-an-adult-accepts-and-can-take-it-back.md) | An adult accepts a lesson, and can take it back | Accepted |
| [0048](0048-a-yes-is-for-one-page-and-its-words.md) | A yes is for one page, its words, and who receives them | Accepted |
| [0049](0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md) | An alert is never given up, and the family does not see it | Accepted |
| [0050](0050-the-owner-is-named-on-the-computer.md) | The owner is named on the computer, never from a page | Accepted |
| [0051](0051-a-skill-is-remembered-from-days-apart.md) | A skill is remembered from days apart, and computed again each time | Accepted |
| [0052](0052-the-start-of-a-lesson-is-chosen-once.md) | The start of a lesson is chosen once, from what an adult said and from days | Accepted |
| [0053](0053-what-an-adult-said-can-end-wait-and-go-back.md) | What an adult said can end, wait, or go back to what it was | Accepted |
| [0054](0054-a-problem-is-a-few-questions-that-code-judges.md) | A problem is a few short questions that code judges | Accepted |
| [0055](0055-what-is-used-today-is-read-by-both.md) | What is used today is read by the child and by the adult, with the reason for the adult only | Accepted |
| [0056](0056-a-change-is-proposed-and-an-adult-decides.md) | A change is proposed from facts, and an adult decides | Accepted |
| [0057](0057-an-address-is-opened-by-a-process-with-nothing-to-lose.md) | An address of the web is opened by a process with nothing to lose, and the door is closed twice | Accepted |
| [0058](0058-the-door-of-a-family-is-closed-until-an-adult-opens-it.md) | The door of a family is closed until an adult opens it, and a document says where it comes from | Accepted |
| [0059](0059-only-the-words-of-a-web-page-are-kept.md) | Only the words of a web page are kept, and the process that opens it takes them out | Accepted |
| [0060](0060-another-version-lies-beside-the-one-that-is-kept.md) | When a page changed, the other version lies beside the one that is kept | Accepted |
| [0061](0061-a-robot-looks-at-the-official-sources-and-keeps-a-digest.md) | A robot looks at the official sources again, asks first if it is welcome, and keeps a digest | Accepted |
| [0062](0062-a-search-is-chosen-by-its-name.md) | A search is chosen by its name among our own, and nobody writes one | Accepted |
| [0063](0063-a-place-changes-the-gesture-and-never-the-judge.md) | A place changes the gesture, and never who judges | Accepted |
| [0064](0064-the-place-of-a-child-is-theirs-alone.md) | The place of a child is kept for them alone | Accepted |
| [0065](0065-a-place-has-its-own-page-on-paper.md) | A place has its own page on paper, asked by the name of the place | Accepted |
| [0066](0066-a-child-chooses-how-a-lesson-is-seen.md) | A child chooses how a lesson is seen, and nobody else learns it | Accepted |
| [0067](0067-a-child-says-that-something-looks-wrong.md) | A child says that something looks wrong, and the adults of the family read it | Accepted |
| [0068](0068-the-voice-of-the-device-reads-what-is-written.md) | The voice of the device reads what is written, and no other voice does | Accepted |
| [0069](0069-a-speed-follows-the-child-a-voice-stays-on-the-device.md) | A speed follows the child, and a voice stays on the device | Accepted |
| [0070](0070-a-voice-of-our-own-chosen-by-measure.md) | Where the device has no voice, one of ours reads, chosen by measure | Accepted |
| [0071](0071-a-yes-to-the-microphone-is-asked-again-while-it-is-open.md) | A yes to the microphone is for what the adult read, and is asked again while it is open | Accepted |
| [0072](0072-what-a-child-says-becomes-one-of-four-answers.md) | What a child says becomes one of four answers, and the words stay in a container | Accepted |
| [0073](0073-a-rehearsal-has-written-lines-no-score-and-no-trace.md) | A rehearsal has written lines, no score and no trace | Accepted |
| [0074](0074-what-a-child-writes-is-read-for-danger-first.md) | What a child writes is read for danger first, by words and by meaning | Accepted |

Template: [0000-template.md](0000-template.md).

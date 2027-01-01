# Pages from school in a lesson

An adult can let a page of a child leave with the next lesson that they ask for. Decision: [ADR 0048](../adr/0048-a-yes-is-for-one-page-and-its-words.md).
Code: `modules/lessons/adapters/agreed_pages.py`, `transports/http/agreed_pages.py`, `features/page-permission`. Today the recipient is invented: nothing leaves.

## Say yes, and take it back

For an adult of the family, under `/api/v1/workspaces/{workspace_id}/profiles/{profile_id}/lesson-pages`.

| Route | What it does | Refusals |
|---|---|---|
| `GET` | The pages that an adult agreed to, and `recipient`, who would receive them today | |
| `POST` `{"document_id", "reading_id", "page", "text", "recipient"}` | Says yes to this text. Said twice, it is the same yes | `no_such_page`, 404. `page_changed`, 409: other words or another recipient. `no_room`, 409 |
| `DELETE` `/{id}` | Takes it back. Said twice, nothing more happens | |

The three give the same answer. A child gets `adult_only`, 403, and another family `no_such_profile`, 404. `page` counts from 0. `text` is the lines of the
page after the corrections, one under the other, without those that were left out.

`ended` is null while the page leaves. `changed`: a line was corrected after the yes. To put back the old words brings the yes back. `recipient`: another
provider answers now.

## Where the yes is checked

| Moment | Where | When it ended |
|---|---|---|
| An adult asks for a lesson | `ASK`, `adapters/drafts.py` | The lesson is asked without that page |
| The job starts, and before each order | `content.open_draft`, `ai/writer/drafting.py` | `page_taken_back`, and nothing more leaves |
| The gateway receives the order | `only_for`, `ai/gateway/doorkeeper.py` | `another_recipient`, and nothing leaves |
| The lesson is kept | `content.keep_draft` | `page_taken_back`, and the lesson is thrown away |

The pages of a lesson are those of the moment when it was asked. A later yes is for the next one.

## Every field, and where it goes

| Field | Why | Leaves to a provider | Kept until |
|---|---|---|---|
| Words of the page | The model takes words and objects from them | Yes, after the yes | The document or the profile is erased, also when the yes was taken back |
| Recipient | The yes is for them | Its name is in the order, for the gateway | The same |
| Who agreed, two dates | Answer a family that asks | No | The same. Who agreed goes with their account |
| Document, page, child | Find it again | No. The model reads `page_1` | The same |

Nothing of it is in a log. Under an explanation, the adult finds the page that the model named.

## Known limits

- **Code does not find names.** The page asks the adult to look for them, and a hurried adult can miss one.
- The rules ask the model to repeat no name. Claude obeyed in the three lessons where a page held a name ([T12-g](prompts/writer.md#with-a-real-model)). It is not a promise.
- A text with about 1,600 quotation marks or line breaks takes more room once it is sent, and could then be left out of an order. The trace of the
  order says it, the page does not.
- What a provider keeps, and for how long: [providers](providers.md#before-a-real-text-about-a-child). Risks R1 and R15 come before any real page.

# System context

State: target design. Nothing in this page is implemented unless [status](../status.md) says so.
Source: blueprint cards [s03](../../references/blueprint/v1/s03.md), [s13](../../references/blueprint/v1/s13.md)
and [s19](../../references/blueprint/v1/s19.md).

```mermaid
flowchart TD
    UI["React app"] --> Edge["Edge proxy, only published port"]
    Client["MCP client"] --> Edge
    Edge --> API["api"]
    Edge --> MCP["mcp"]
    Edge --> ID["identity, OIDC"]
    API --> DB["PostgreSQL and pgvector"]
    MCP --> DB
    DB -. "claimed jobs" .-> Worker["worker, later deep-worker"]
    Worker --> DB
    Worker --> ML["encoder, local model, no way out"]
    API --> ML
    API --> Render["renderer, no way out"]
    API --> Voice["speaker, local voices, no way out"]
    API --> Ear["listener, local models, no way out"]
    Worker --> Parser["extractor, no keys"]
    Worker --> Fetcher["fetcher, no keys, closed"]
    Worker --> Gateway["gateway, only holder of provider keys"]
    Gateway --> Providers["Anthropic, OpenAI"]
```

## Trust boundaries

| Boundary | Rule | Proof expected |
|---|---|---|
| Browser to api | Session cookie, CSRF check, identity resolved on the server | Done, [ADR 0007](../adr/0007-sign-in-through-the-api.md) |
| MCP client to mcp | OAuth, audience of this resource, scopes, one child | Done, [ADR 0011](../adr/0011-an-assistant-acts-for-one-child.md) |
| Any channel to an action | One dispatcher: rights, consent, budget, idempotency | Rights, input, result and one effect for one request done, [ADR 0010](../adr/0010-one-contract-per-action.md), [ADR 0017](../adr/0017-one-request-one-effect.md). The rest comes with the first action that needs it |
| Worker to a learner document | Rights checked again when the job starts and before it publishes | Done, [ADR 0016](../adr/0016-a-job-is-finished-by-its-last-claim.md). The worker has its own role, which reads no table, [ADR 0028](../adr/0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md) |
| API to renderer | The right is decided before. The renderer receives a document, never an address, a cookie or a right | Done, [ADR 0025](../adr/0025-the-renderer-prints-our-own-page.md) |
| Extractor | Receives one byte stream. No key, no database, no outgoing network. Its answer is checked like the file of a stranger | Done, [ADR 0028](../adr/0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md) |
| Fetcher | Receives one address. No key, no database. Closed twice: it refuses, and its network has no way out. Open, it connects to public addresses only, also after a move. Of a web page, only the words come out. What it brings back is checked like the file of a stranger | Done, [ADR 0057](../adr/0057-an-address-is-opened-by-a-process-with-nothing-to-lose.md), [ADR 0059](../adr/0059-only-the-words-of-a-web-page-are-kept.md). Only the worker shares its network |
| A search to an engine | The name of a question of ours, never words. An adult allowed searches, and it is checked just before. Counted before it leaves | Done with an invented engine, [ADR 0062](../adr/0062-a-search-is-chosen-by-its-name.md) |
| A family to the web | An adult opened the door, and gives the address. Read when they ask, just before the address leaves, and when the file is kept | Done, [ADR 0058](../adr/0058-the-door-of-a-family-is-closed-until-an-adult-opens-it.md) |
| Encoder | Receives the words of one page or of one question. No key, no database, no outgoing network, no word in its log | Done. The worker and the API ask it, on a network of their own, [ADR 0035](../adr/0035-the-meaning-of-a-page-belongs-to-one-version-of-its-text.md) |
| Speaker | Receives one passage and its language, and nothing about who listens. No key, no database, no outgoing network, no word in its log. Only the API and the listener share its network | Done, [ADR 0070](../adr/0070-a-voice-of-our-own-chosen-by-measure.md) |
| Listener | Receives the sound of one answer or of one line, its language, and the two pieces or the three written lines, and nothing about who speaks. Gives back one of four words, and never what was said. No key, no database, no outgoing network. Before and after, the API asks if an adult still says yes | Done, [ADR 0072](../adr/0072-what-a-child-says-becomes-one-of-four-answers.md), [ADR 0073](../adr/0073-a-rehearsal-has-written-lines-no-score-and-no-trace.md) |
| Worker to gateway | A closed order, without a name or a child. Keys stay in the gateway, which has no database and no password | The order, its refusals and its network are done with an invented provider, [ADR 0037](../adr/0037-one-process-asks-a-provider.md). Receipt and budget: done on the side of the worker, [ADR 0038](../adr/0038-a-call-is-written-before-it-is-sent.md). Who asks proves it, and the key comes with a second file, [ADR 0041](../adr/0041-the-key-comes-with-a-second-file.md). The worker asks it for a lesson, [ADR 0046](../adr/0046-a-draft-belongs-to-adults-until-one-accepts-it.md) |
| A page of a child to a provider | An adult said yes to these words for this recipient, and did not take it back. Checked before each order | Done with an invented provider, [ADR 0048](../adr/0048-a-yes-is-for-one-page-and-its-words.md) |
| Model output to a lesson | Schema, computations and evidence handles validated before saving | Done, [ADR 0043](../adr/0043-a-model-proposes-words-and-pairs-of-numbers.md). What is saved is hidden from the child, [ADR 0046](../adr/0046-a-draft-belongs-to-adults-until-one-accepts-it.md). An adult accepts it, and can take it back, [ADR 0047](../adr/0047-an-adult-accepts-and-can-take-it-back.md) |

## Two rules that shape everything

1. **One action catalog.** HTTP, MCP and the tutor call the same dispatcher. A business rule written in a
   route or in a tool binding is a defect.
2. **The model proposes, the server decides.** Rights, budget, provider, tools and transitions are never
   chosen by model output or by text found in a document.

# Connect an MCP client

For an adult who wants an application on this computer to act for one child. Why it is built this way:
[ADR 0011](../adr/0011-an-assistant-acts-for-one-child.md).

1. Start the application, see the [runbook](../runbooks/fresh-clone.md), and sign in on the start page.
2. Under "Who is learning?", choose "Open to my assistants" next to the child. The page then shows the two values below.
3. In the MCP client, add a server of the kind "HTTP" or "Streamable HTTP":

   | Setting | Value |
   |---|---|
   | Address | `http://127.0.0.1:8080/mcp`, or the port of `PUBLIC_URL` in `.env` |
   | Client ID | `learniverse-assistant` |
   | Client secret | None |

4. The client opens the browser. Type the password, even if you are signed in already.

The access ends after 12 hours, when another child is opened, or with "Stop my assistants".

| You see | Reason | Do |
|---|---|---|
| The client asks to sign in again | The access has ended | Sign in again. The child who is open now applies |
| `no_active_profile` | No child is open to assistants | Step 2 |
| A tool is missing, or `missing_scope` | The client did not ask for `lesson:read`, `practice:use`, `profile:read`, `teacher:read` or `teacher:write`, or it signed in before the tool existed | Add these scopes in its settings, then sign in again |
| `Client not found` in the browser | The client made up its own identifier | Give it the client ID |
| `Invalid parameter: redirect_uri` | The client comes back to a web site | Not supported yet, see the ADR |

## What was tried

| Client | Version | Result, 2026-12-31 |
|---|---|---|
| Official Python SDK, `mcp` | 2.4.1 | Tools, results and refusals, without a network. Test `test_parity.py` |
| Official TypeScript SDK, `@modelcontextprotocol/client` | 2.6.0 | The whole journey, from the address to the refusal after a change of child, with Chromium and Keycloak 26.8.4. Test `mcp.spec.ts` |
| Claude Code, VS Code, Copilot and other applications | | Not tried |

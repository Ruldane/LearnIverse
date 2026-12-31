# MCP scope

State: no MCP server exists. The first tool is `profile_get`, delivered by T03.
Source: blueprint card [s08b](../../references/blueprint/v1/s08b.md).

## Parity rule

Every action the tutor can call has an MCP tool with the same name, schema, rights, consent, budget, result and
refusal. A merge is blocked when an action marked `agent_callable` has no tool or no parity test.

## Deliberately excluded from every channel

| Operation | Reason |
|---|---|
| Read a provider key or any secret | Held by the gateway and the operator only |
| Change one's own rights or scopes | Privilege escalation |
| Grant an approval on behalf of a human | An approval is a human act |
| Obtain a shell, a file system path or a database query | Not an educational action |
| Call development agents or repository tools | Different team, different trust boundary |

An action that exists in the product and is not callable by the tutor is added here with its reason.

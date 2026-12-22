# MCP's Python SDK: what we learned building on it

Checked: 21 Dec 2026

`mcp` 2.4.0, protocol 2026-07-28. Found by reading the package's code and trying it, not only from its [documentation](https://github.com/modelcontextprotocol/python-sdk).

**In short:** good enough to build the whole order agent on without a framework. Asking the customer in the middle of a call works, if the question is made by a resolver and the yes is tied to its exact text.

| Fact | What we do with it |
|---|---|
| A tool argument `Annotated[ElicitationResult[Yes], Resolve(fn)]` runs `fn` first. When it returns `Elicit(text, Model)`, the client is asked | Every changing tool gets its confirmation this way. The model never sees that argument |
| Those types must be plain assignments (`Said = ...`). With `type Said = ...` the answer always read as "no" | `test_tools.py` confirms for real, so it would notice |
| `ToolError` reaches the client as `Error executing tool X: <text>`; any other crash as exactly `Error executing tool X` | That is how the agent tells "the shop says no" from "the tool is broken", and only the second is tried again |
| `call_tool(..., meta=...)` arrives in `ctx.request_context.meta` | The unique key travels there, out of the model's sight |
| A server started over stdio gets a short list of environment variables and what `env=` adds, nothing else | The tool servers never have the model's key |
| An exception raised inside `async with Client(...)` comes out wrapped in nested exception groups | We catch model errors inside and raise them again outside |
| `Client(server)` also takes a server object and skips the process | Tests and the replay check use it: the same messages in milliseconds |
| Starting a server process takes 0.3 to 0.9 seconds on the Mac | Accepted: one for each message, two when it needs research |

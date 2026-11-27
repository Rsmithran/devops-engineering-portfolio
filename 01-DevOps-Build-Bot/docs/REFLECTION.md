# Challenge Reflection

## What AI genuinely helps with
- Converts natural-language build intent into structured repository/branch/artifact fields when the request is not already explicit.
- Provides a natural-language interface while deterministic validation remains in application code.

## Where AI should not be trusted
- Repository allowlisting, Jenkins job selection, branch authorization, and execution safety remain application responsibilities.
- Missing required fields must result in a clarification/error rather than a guessed value.

## Production improvements
- Replace local polling threads with a durable worker/queue.
- Use stronger request-to-Jenkins correlation identifiers.
- Add authentication/authorization around the chat UI and audit logs.
- Move artifacts to a managed object store or approved SFTP service.
- Add metrics and structured logs.

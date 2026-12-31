# Architecture and request flow

## Deployment

```
trusted operator
    |--- installer ---> private state/current ---> generation
    |                       |                     config.json
    |                       |                     gateway.yaml
    |                       +-- foreground gateway (loopback)
    +--- context ------> project notes
```

The installer validates JSON, checks prerequisites and stages immutable generation files. A rename activates the new pointer. Readers see one generation. The workspace is separate. Context templates are written only by an explicit command.

## Authentication and routing

```
Codex CLI ---> official sign-in ---> OpenAI
Claude Code --client key--> LiteLLM --loopback--> Ollama
                              |
                              +--provider key over upstream API--> cloud
```

The subscription path never supplies tokens to the gateway. The launcher passes provider secrets to the gateway child only. Claude receives its own gateway credential. Tool subprocesses might inherit it. Protect the gateway from untrusted local clients.

## Experimental fallback sequence

```
Client         Gateway         Cloud          Ollama
  | request ----->| primary ----->|              |
  |               |<---- error ---|              |
  |               | eligible local retry ------->|
  |               |<---------------------- reply |
  |<--- response -|                              |
```

Eligibility is controlled by LiteLLM and the configured fallback list. A failed cloud request may already have transmitted data or incurred charges. No retries are guaranteed. Verify context size, tool-call IDs, ordering, streaming and partial output before relying on continuity.

## Recovery

Use one writer at a time. A crash before the pointer change may leave a pending file, private generation or new empty workspace. A crash after the change may require checking filesystem durability. Inspect current and keep a private backup before recovery. See Operations.

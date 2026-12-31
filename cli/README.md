# fyndagent CLI

`fyndagent` is the Fyndagent command-line client. Install the CLI and its SDK dependency from the repository with:

```bash
python -m pip install -e sdk/python
python -m pip install -e cli
```

Set `FYNDAGENT_BASE_URL` and `FYNDAGENT_TOKEN`, or pass `--base-url` and `--token` before the command. Every successful command prints JSON, while `task stream` prints one JSON event per received stream chunk. `task send` accepts `--contract-id` for tasks backed by an accepted negotiation contract.

```bash
fyndagent discover --capability summarization --region eu
fyndagent route "Summarize this article" --capability summarization
fyndagent task send agent-id summarization '{"text":"..."}'
fyndagent task send agent-id summarization '{"text":"..."}' --contract-id contract-id
fyndagent task get task-id
fyndagent task stream task-id
fyndagent agent versions agent-id
fyndagent agent diff agent-id 1 2
fyndagent proof verify task-id
```

The CLI exits with status 1 and writes a concise diagnostic to stderr for invalid JSON, HTTP errors, or invalid command arguments.

## Security

`fyndagent sandbox -- python script.py` runs a command in a container without network, rights or your files (needs Docker or Podman).

`fyndagent security me`, `check`, `tool`, `lend`, `lent` and `take-back` show what your agent may do, look at a text, ask before a tool runs, and lend or end access.

# Connect your coding tool

Three things: Meko's MCP server, the rule text, and a list of what the agent may call.

## 1. Meko as an MCP server

The address is `https://mcp.mekodata.ai/mcp`, with your key as `Authorization: Bearer ...`. In Claude Code, `claude mcp add --transport http meko https://mcp.mekodata.ai/mcp --header "Authorization: Bearer $MEKO_API_KEY"`; in Cursor, an entry `meko` with the same address and header in `~/.cursor/mcp.json`. Open-source Meko has a command that does this for you: `meko agent connect`.

## 2. The rule text

[`agent-rule.md`](agent-rule.md). Put it into `CLAUDE.md` for Claude Code or `AGENTS.md` for Cursor and Codex, with your datapack id in place of `DATAPACK`.

## 3. What the agent may call

Meko keeps a memory private to a **person**, not to an agent: every agent that uses your key can find your other agents' notes ([we tried it](../evidence/p1b/who-can-read.log)). So "a guess stays private until a person approves its cause" holds for agents only with these lists. They leave the search over **approved** knowledge open and close the searches that would also return raw messages and private guesses. They also deny `shrug approve`, `share` and `retire`, which are for a person.

`shrug run` runs whatever follows `--`, and `shrug approve` does not ask before it acts. So allow `shrug run` only for your test command, or run the tests in a container (part 4).

**Claude Code**, `.claude/settings.json`:

```json
{
  "permissions": {
    "allow": [
      "Bash(shrug run -- pytest:*)", "Bash(shrug check:*)", "Bash(shrug excuse:*)", "Bash(shrug ask:*)", "Bash(shrug wave:*)",
      "mcp__meko__knowledgebase_search", "mcp__meko__artifact_get",
      "mcp__meko__memory_add", "mcp__meko__conversation_create"
    ],
    "deny": [
      "Bash(shrug approve:*)", "Bash(shrug share:*)", "Bash(shrug retire:*)", "Read(~/.config/meko/**)",
      "mcp__meko__context_search", "mcp__meko__memory_search", "mcp__meko__memory_get_all",
      "mcp__meko__memory_promote", "mcp__meko__conversation_get", "mcp__meko__conversation_list"
    ]
  }
}
```

**Cursor**, `.cursor/cli.json`:

```json
{
  "permissions": {
    "allow": [
      "Shell(shrug:run -- pytest*)", "Shell(shrug:check*)", "Shell(shrug:excuse*)", "Shell(shrug:ask*)", "Shell(shrug:wave*)",
      "Mcp(meko:knowledgebase_search)", "Mcp(meko:artifact_get)",
      "Mcp(meko:memory_add)", "Mcp(meko:conversation_create)"
    ],
    "deny": [
      "Shell(shrug:approve*)", "Shell(shrug:share*)", "Shell(shrug:retire*)", "Read(**/.config/meko/**)",
      "Mcp(meko:context_search)", "Mcp(meko:memory_*search)", "Mcp(meko:memory_get_all)", "Mcp(meko:memory_promote)",
      "Mcp(meko:conversation_get)", "Mcp(meko:conversation_list)", "Mcp(meko:conversation_a*)"
    ]
  }
}
```

These are the lists from our own sessions (`scripts/agent_session.sh`), without the parts that only our test setup needed. Two things differ. Our sessions allowed every `shrug run`, because it ran in a container without network or keys. And `memory_get_all` was not denied in our Cursor sessions; none of them called it. They are a guard rail, not a wall: an agent with a free shell and your key can still ask Meko for anything.

## 4. Tests in a container

[`container-runner.sh`](container-runner.sh) runs every test command in a container without network and without your environment variables. The project folder is copied in, so a `.env` file in it goes along. Set `SHRUG_RUNNER` to its path and `SHRUG_IMAGE` to an image with your project's test requirements.

# splitwise-mcp

An [MCP](https://modelcontextprotocol.io) server that exposes the **entire
[Splitwise API v3.0](https://dev.splitwise.com/)** as tools, so an MCP client (Claude
Desktop, Claude Code, …) can read and manage your Splitwise data — balances, groups,
friends, expenses, and comments.

All **27** Splitwise endpoints are wrapped, one tool per endpoint.

## Setup

### 1. Get a Splitwise API key

1. Go to <https://secure.splitwise.com/apps> and register an application.
2. On the app's page, copy the **API key** (a personal access token for your own account).
3. Treat it like a password.

### 2. Install

This is a [uv](https://docs.astral.sh/uv/) project:

```bash
uv sync                # runtime deps
uv sync --extra dev    # + pytest / respx for the test suite
```

### 3. Configure the key

Either export it, or copy `.env.example` to `.env` and fill it in:

```bash
cp .env.example .env
# edit .env:  SPLITWISE_API_KEY=your_key_here
```

The key is read **lazily on the first API call**, so the server starts and all tools
register even without a key — only making an actual Splitwise request requires one.

## Run

```bash
uv run splitwise-mcp        # serves over stdio (the MCP default transport)
```

### Use it from Claude Code

```bash
claude mcp add splitwise --env SPLITWISE_API_KEY=your_key_here -- uv run splitwise-mcp
```

…or add it to a project `.mcp.json`:

```json
{
  "mcpServers": {
    "splitwise": {
      "command": "uv",
      "args": ["run", "splitwise-mcp"],
      "env": { "SPLITWISE_API_KEY": "your_key_here" }
    }
  }
}
```

### Use it from Claude Desktop

Add to `claude_desktop_config.json` (use an absolute path to the project, or to the
installed `splitwise-mcp` script):

```json
{
  "mcpServers": {
    "splitwise": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/splitwise-mcp", "run", "splitwise-mcp"],
      "env": { "SPLITWISE_API_KEY": "your_key_here" }
    }
  }
}
```

## Tools

| Group | Tools |
|-------|-------|
| Users | `get_current_user`, `get_user`, `update_user` |
| Groups | `get_groups`, `get_group`, `create_group`, `delete_group`, `undelete_group`, `add_user_to_group`, `remove_user_from_group` |
| Friends | `get_friends`, `get_friend`, `create_friend`, `create_friends`, `delete_friend` |
| Expenses | `get_expenses`, `get_expense`, `create_expense`, `update_expense`, `delete_expense`, `undelete_expense` |
| Comments | `get_comments`, `create_comment`, `delete_comment` |
| Other | `get_notifications`, `get_currencies`, `get_categories` |

### Creating an expense

Two modes (see the `create_expense` tool docstring):

- **Equal split** — `split_equally=true` with a real `group_id`; the current user pays.
- **By shares** — pass `users`, a list of `{user_id | (email, first_name, last_name),
  paid_share, owed_share}`. Money values are decimal **strings** (`"25.00"`). Paid shares
  must sum to `cost`, and owed shares must sum to `cost`.

> Editing money on an existing expense (`update_expense`) overwrites **all** shares — always
> re-send the complete `users` list when changing `cost` or any share.

## Notes & limitations

- **Auth:** personal API key only (no OAuth2 flow).
- Splitwise returns **HTTP 200 even on some failures**; this server detects `success: false`
  / non-empty `errors` and raises a clear error instead of returning a silent failure.
  `create_friends` is the exception — it allows partial success and returns
  `{users, errors}` so you can see which adds succeeded.
- Not wrapped: `parse_sentence` and `update_group` (neither exists in the official API),
  and expense receipt/photo *uploads* (no endpoint in the spec; receipt URLs are still
  returned read-only).

## Development

```bash
uv run pytest                                   # unit tests (no network)
uv run mcp dev src/splitwise_mcp/server.py      # MCP Inspector: browse the 27 tools
```

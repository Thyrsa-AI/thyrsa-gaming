# Credits

## Built with Claude

Thyrsa Gaming was designed, written and tested with **Claude** by **Anthropic**.

- **Claude Code**: the command-line coding assistant used to write the journal, the connectors, the Unity package, the tools and these docs.
- **Model Context Protocol (MCP)**: the open protocol the journal server (`mcp/server.py`) speaks, so any MCP client can use the journal.

## Open-source tools

- **SQLite** and its **FTS5** full-text search: the journal is one SQLite file.
- **gitleaks**: secret scanning in `tools/leak_check.sh` and in CI.
- **Python** standard library: the CLI and the HTTP API need nothing else.
- Optional: **Pillow** (frame luminance in `tools/pop_test.py`), **ffmpeg** (`tools/timelapse.sh`), the **mcp** Python SDK (`mcp/server.py`).

Unity and Blender are trademarks of their owners. This project is not affiliated with or endorsed by them.

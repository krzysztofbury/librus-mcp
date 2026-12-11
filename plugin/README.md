# Librus Synergia plugin

Claude plugin for [librus-mcp](https://github.com/krzysztofbury/librus-mcp), an
MCP server for the Librus Synergia school gradebook. It gives Claude read access
to one parent or student login: grades, attendance, timetable, homework,
calendar, announcements and messages.

This is an unofficial integration. It is not affiliated with, endorsed by or
sponsored by Librus or its owner. "Librus" and "Librus Synergia" are trademarks
of their owner, named here only to say which service this software works with.

## Install

In Claude Code:

```text
/plugin install librus-mcp --marketplace krzysztofbury/librus-mcp
```

## What you need

- Claude Code. Claude chat and Cowork do not start this plugin's server.
- Linux (x86_64 or arm64), a Mac with Apple silicon, or 64-bit Windows on x86.
  Intel Macs and Windows on ARM lack a prebuilt `cryptography` package.
- [uv](https://docs.astral.sh/uv/) on your `PATH`.
- Python 3.14 that uv can find. The plugin never downloads Python itself; if
  you have none, run `uv python install 3.14` once.
- A Librus Synergia login without interactive two-factor sign-in.

When you enable the plugin, Claude Code asks for your login, your password, a
short account name and whether Claude may send messages (off unless you tick
it). The login and password are kept in your system's secure credential store,
not in a settings file.

## What it runs, sends and stores

- **Runs** the `librus-mcp` server on your computer with
  `uv run --frozen`, from the `uv.lock` in this folder. On first start uv
  downloads `librus-mcp` and the exact dependency versions in that lock from
  PyPI.
- **Connects** only to Librus services: `synergia.librus.pl`,
  `api.librus.pl`, `wiadomosci.librus.pl` and `sandbox.librus.pl` (attachment
  downloads). There is no telemetry and nothing goes to the author or any other
  third party.
- **Returns** the school data you ask for to Claude, which processes it under
  Anthropic's privacy policy.
- **Stores** its session state, a persistent key and downloaded attachments in
  `~/.librus-mcp` on your computer.
- Sending messages to the school is off unless you tick **Allow sending
  messages**. Opening a received message marks it read in Librus, as the
  Librus app does.

## Skills

The plugin adds two skills that Claude loads when a request needs them:

- **school-digest**: a daily or weekly summary of new grades, absences,
  messages and announcements, and the homework, tests and timetable changes
  coming up. It opens no message and confirms notifications only after you
  have the summary.
- **message-teacher**: writing to a teacher, tutor or the school office. You
  approve the exact text before it is sent. Sending needs the
  **Allow sending messages** setting; change it with
  `/plugin configure librus-mcp@librus-mcp`. Claude asks you before
  sending, and the server also asks you to confirm each message in a form
  where Claude Code shows one. Without that form, a permission rule that
  pre-approves the librus tools, or auto mode, can skip Claude's question.

Each skill is a plain `SKILL.md` in the open Agent Skills format. Another
agent connected to librus-mcp can use them too: copy the folders from
[`plugin/skills`](https://github.com/krzysztofbury/librus-mcp/tree/main/plugin/skills)
into that agent's skills directory.

The full policy is in [PRIVACY.md](https://github.com/krzysztofbury/librus-mcp/blob/main/PRIVACY.md).
For more logins, configuration options and other assistants, see the project
[README](https://github.com/krzysztofbury/librus-mcp#readme).

## License

MIT, see [LICENSE](https://github.com/krzysztofbury/librus-mcp/blob/main/LICENSE).

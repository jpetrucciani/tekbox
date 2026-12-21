# Injectable POSIX Shell (`tekbox sh`)

`tekbox sh` is a zero-dependency POSIX-compatible shell designed for container, distroless, and host rescue workflows.

## Interactive Readline Editor

When attached to a TTY, `tekbox sh` enables raw `termios` line editing with no external `libreadline` or `ncurses` dependency:

| Keybinding                          | Action                                           |
| :---------------------------------- | :----------------------------------------------- |
| `Left` / `Right`                    | Move cursor by character                         |
| `Home` / `End`, `Ctrl-A` / `Ctrl-E` | Jump to start / end of line                      |
| `Alt-B` / `Alt-F`                   | Move backward / forward by word                  |
| `Ctrl-K` / `Ctrl-U`                 | Kill to end / start of line                      |
| `Ctrl-W` / `Alt-D`                  | Kill previous / next word                        |
| `Ctrl-Y`                            | Yank killed text                                 |
| `Ctrl-T`                            | Transpose characters                             |
| `Ctrl-L`                            | Clear screen                                     |
| `Ctrl-R`                            | Incremental reverse history search (`$HISTFILE`) |
| `Tab`                               | Context-aware completion                         |

Additional interactive ergonomics:

- **Persistent history:** Reads and appends command history via `$HISTFILE`.
- **Multi-line continuation:** Automatic `PS2` prompts for open quotes, pipes, and compound commands.
- **Context-aware Tab completion:** Completes shell builtins, all 130 `tekbox` applets, `$PATH` executables, filesystem paths, and `$VAR` environment variables.

## Standalone Applet Fallback (`PATH=""`)

Even inside a `FROM scratch` container with `PATH=""` and no `/bin` symlinks installed, `tekbox sh` automatically resolves built-in `tekbox` applets:

```sh
# Works inside a scratch container with PATH="" and only /tekbox present
PATH="" /tekbox sh -c "ip -j addr | jq '.[].ifname'"
PATH="" /tekbox sh -c "ps -e | grep nginx"
```

Set `TEKBOX_STANDALONE=1` to prefer built-in `tekbox` applets ahead of external `$PATH` binaries:

```bash
TEKBOX_STANDALONE=1 tekbox sh
```

## POSIX Scripting Support

`tekbox sh` implements core POSIX shell syntax and builtins for scripts and interactive pipelines:

- **Quoting:** Single quotes `'...'`, double quotes `"..."`, ANSI-C `$'...'`, and backslash escapes `\`.
- **Redirections:** `<`, `>`, `>>`, `>|`, here-documents (`<<`, `<<-`), here-strings (`<<<`), descriptor duplication (`N>&M`, `2>&1`, `&>`).
- **Pipelines & compound commands:** `|`, `!`, `set -o pipefail`, subshells `(...)`, brace groups `{ ...; }`, `if`/`elif`/`else`/`fi`, `for`, `while`, `until`, `case`/`esac`.
- **Functions & expansions:** Functions with `local` and `return`, 64-bit arithmetic `$((...))`, command substitution `$(...)` and backticks, full `${...}` parameter expansion, and pathname globbing.
- **Job control & signals:** `trap`, background execution `&`, `jobs`, `wait`, and 30+ shell builtins.

## Related Pages

- [Getting Started](/getting-started) — installation, `--install` symlinks, and `FROM scratch` containers
- [All 130 Applets](/applets) — full list of built-in applets available inside `tekbox sh`

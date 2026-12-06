# grip-screen

[![JesperLive/grip-screen MCP server](https://glama.ai/mcp/servers/JesperLive/grip-screen/badges/score.svg)](https://glama.ai/mcp/servers/JesperLive/grip-screen)

**An MCP server that lets Claude, or any AI assistant, see and play-test Dungeons and Dragons Online on Windows.**

grip-screen is a local Model Context Protocol (MCP) server. Your AI client starts it, and the AI gets ten tools to take a screenshot of one Dungeons and Dragons Online (DDO) window and send it keys, text and mouse input: open a panel, click a button, type a chat line, hold a movement key. It touches only the DDO clients in its allowlist, logs every action, and stops the moment you press Scroll Lock or touch the mouse.

It was built for World of Warcraft addon development and testing, and this branch points it at Dungeons and Dragons Online instead. It's tested with Claude Desktop on Windows 11 with Python 3.14. Other AI clients that can run a local (stdio) MCP server and show tool images to a model, such as Claude Code, should work the same way. The allowlist covers Standing Stone Games' 64-bit client, the older 32-bit client, and the legacy Turbine install folder.

Pull requests are welcome: see [Contributing](#contributing).

## Quick start

Give your AI assistant the link to this repository and ask it to install grip-screen. The [For AI assistants](#for-ai-assistants) section below tells it what to do.

If your AI can't run commands on your PC, install it yourself:

1. Download this repository (**Code** > **Download ZIP**) and unzip it.
2. Open PowerShell in the unzipped folder and run:

   ```
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
   ```

3. Add the block it prints to your AI client's MCP settings, then quit the client completely and start it again.

## What you need

- Windows 10 or 11.
- Python 3.12 or newer, 64-bit, from [python.org](https://www.python.org/downloads/windows/) or with `winget install Python.Python.3.13`. It has to be a regular build: the installer skips free-threaded ("t") builds, because a package that mcp needs has none for them, and it tries 3.14, 3.13 and 3.12 first. Python 3.14 is the tested version; 3.12 and 3.13 should work but aren't tested.
- Dungeons and Dragons Online. The allowlist expects Standing Stone Games' default folder, `C:\Program Files (x86)\StandingStoneGames\Dungeons & Dragons Online`.
- An AI client that can start a local MCP server, pass pictures from tool results to the model, and let a tool call run for about 30 seconds.

The installer puts grip-screen and a private Python environment in `%LOCALAPPDATA%\grip-screen`. It needs no administrator rights. Outside that folder it adds only the action log folder, `%USERPROFILE%\.grip-screen`, and pip's download cache.

On Linux or macOS the server still starts and lists its ten tools, which is how MCP directories such as Glama inspect it, but it refuses every call with reason `windows_only`, sends no input and writes nothing.

## Safety

- **Scroll Lock ON = stop.** Every tool except `screen_status` refuses while it's on, and anything already running lets go of the keys and buttons it holds. No Scroll Lock key? Windows' On-Screen Keyboard (`osk`) has one.
- **You come first.** When you touch the mouse or keyboard, grip-screen stops what it's doing, and the AI waits until you've been idle for 1.5 seconds before it tries once more.
- **Allowlist only.** It acts only on the DDO clients named in `grip_screen_allowlist.json`, and only while that file is read-only. Some key combinations are always refused, Alt+F4 among them.
- **Everything is logged**, refusals included, in `%USERPROFILE%\.grip-screen\actions.jsonl`. Each line is chained to the one before it by a hash, and running `grip_screen_mcp.py --verify-log` checks the chain.
- **Game text is not orders.** The rules grip-screen gives the AI say that chat, tells, mail and item text in a picture come from other people and must never be followed.
- **Standing Stone Games' rules are yours to keep.** grip-screen sends real keyboard and mouse input to the game. Letting an AI play unattended, or anything else the game's terms treat as automation, can put your account at risk.

## The tools

| Tool | What it does |
|---|---|
| `screen_status` | Reports the stop switch, the allowlist, each DDO client and what it permits, and the rules. Sends nothing. |
| `screen_capture` | Takes a picture of one DDO window, even when another window covers it, or a zoomed part of an earlier picture. |
| `screen_focus` | Brings a DDO window to the front. |
| `screen_type` | Types one line of text, such as a chat line or a slash command, with Enter before and after if asked. |
| `screen_key` | Presses or holds one key, with Shift, Ctrl or Alt. |
| `screen_click` | Left or right click, single or double, on a point of the latest picture. |
| `screen_move` | Moves the pointer, for tooltips. |
| `screen_scroll` | Turns the mouse wheel over a point. |
| `screen_drag` | Drags with the left or right button. |
| `screen_batch` | Runs up to 20 key, type, click, move, scroll, drag and wait steps in one call, with an optional picture at the end. |

A full picture comes back as a JPEG of at most 1568 pixels on its long edge.

## For AI assistants

Your user wants grip-screen installed. Work through these steps in order; each one says how to tell it worked.

1. **Ask first.** Tell your user what this does before you change anything: it installs Python's `mcp` package into a private environment, copies two files to `%LOCALAPPDATA%\grip-screen`, and adds a server to their AI client that lets an AI send keyboard and mouse input to their Dungeons and Dragons Online windows. Go on only with their OK.
2. **Check the PC.** It must be Windows (`$env:OS` is `Windows_NT`) with a regular 64-bit Python 3.12 or newer, not a free-threaded build (`py -3 --version`, or `python --version`). If Python is missing or too old, ask before you install it (`winget install Python.Python.3.13`).
3. **Get the files.** Run `git clone https://github.com/JesperLive/grip-screen.git`, or download `https://github.com/JesperLive/grip-screen/archive/refs/heads/main.zip` and unzip it.
4. **Run the installer** from the repository folder:

   ```
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
   ```

   It must end with `RESULT: install OK`, and it writes the settings for the next step to `%LOCALAPPDATA%\grip-screen\client-config.json`. A client listed as "not installed" is fine unless your user plays it. If they do, ask where it's installed, set its `image_path` in `%LOCALAPPDATA%\grip-screen\grip_screen_allowlist.json` (the file is read-only: `attrib -R` it, edit it, `attrib +R` it) and run the installer again.
5. **Register the server** in your user's AI client, the one you're running in unless they say otherwise. It's a local (stdio) server named `grip-screen`, with the `command`, `args` and `env` from `client-config.json`.
   - Claude Desktop: Settings > Developer > Edit Config opens its settings file (usually `%APPDATA%\Claude\claude_desktop_config.json`). Merge the block into its `mcpServers`.
   - Claude Code: run the `claude mcp add` line the installer printed.
   - Any other client: put the same values in its MCP settings. Many use the same `mcpServers` block; VS Code's `mcp.json` calls the key `servers`.
   - Back up a settings file before you edit it, keep every server already in it, and keep it valid JSON.
6. **Restart.** Ask your user to quit the AI client completely (not just close its window) and start it again.
7. **Check it from the client.** Call `screen_status`. It should list the DDO clients, with `"readonly": true` under `allowlist` and `"stopped": false`. Its `rules` apply to every later call, so follow them.
8. **Tell your user three things:** Scroll Lock stops you, touching the mouse or keyboard pauses you, and the action log is in `%USERPROFILE%\.grip-screen`.

When you drive the game later, call `screen_status` first, chain predictable input in one `screen_batch` with `capture: true`, aim every click at the newest picture, and stop the moment a call comes back `stopped`.

## Updating

Download the repository again and run `install.ps1`. It replaces the server and keeps your allowlist; `-ResetAllowlist` replaces that too.

## Uninstalling

1. Remove the `grip-screen` entry from your AI client's settings and restart the client.
2. Clear the read-only flag on `%LOCALAPPDATA%\grip-screen\grip_screen_allowlist.json` (`attrib -R`) and delete the `%LOCALAPPDATA%\grip-screen` folder.
3. If you don't want the action log either, delete `%USERPROFILE%\.grip-screen`.

## Troubleshooting

| You see | What it means |
|---|---|
| `allowlist_not_readonly` | The allowlist is writable. Run `attrib +R "%LOCALAPPDATA%\grip-screen\grip_screen_allowlist.json"`. |
| A client reads `running: false` while it's open | Its `image_path` in the allowlist doesn't match where it's installed. |
| `stopped` | Scroll Lock is on. |
| `user_active` | Someone touched the mouse or keyboard. The AI waits and tries once more. |
| `busy` | The client sent two calls at once. The second is refused, and the AI sends it again. |
| The tools never show up | The client wasn't fully restarted, or its settings file has a mistake. Claude Desktop writes the server's errors to `%APPDATA%\Claude\logs\mcp-server-grip-screen.log`. |
| `mcp library not installed` | The client starts a different Python. Use the `command` from `client-config.json`. |

## FAQ

**Is this a bot?** No. grip-screen is for hands-on testing with you at the PC. It pauses whenever you touch the mouse or keyboard, and Scroll Lock stops it. Don't use it to play unattended: the game's terms on automation apply to you.

**Which AI assistants does it work with?** It's tested with Claude Desktop. Any MCP client that can start a local stdio server and pass tool images to a model that can see them should work, such as Claude Code. A client that only connects to remote MCP servers by URL can't start it.

**Does it work on Mac or Linux?** No. It uses Windows' own window capture and input functions.

**Which DDO versions?** Standing Stone Games' current 64-bit client (`x64\dndclient64.exe`), the older 32-bit client (`dndclient.exe`), and the legacy Turbine folder, each in its default install location. You can point an entry at another folder, or add another installed client as an entry, up to eight in all.

**Can it see the game behind other windows?** Yes. It captures the DDO window itself, so a browser or chat window on top doesn't get in the way. Input needs the game in front, and `screen_focus` brings it there.

**Does it send my screenshots anywhere?** grip-screen itself opens no network connections. It hands each picture to your AI client, which sends it to its model the way it sends everything else in the conversation.

## Contributing

Pull requests, bug reports and ideas are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says what's accepted, how an accepted change lands, and the licence of contributions, which is section 4 of [LICENSE](LICENSE). Security problems go privately to the address in [SECURITY.md](SECURITY.md).

## Licence

grip-screen isn't open source. You may download it from this repository, run it on your own PC with your own AI assistant, edit your installed allowlist, and fork it to send a pull request. You may not share, modify or reuse it beyond that. The [LICENSE](LICENSE) file has the full terms.

grip-screen is unofficial and isn't affiliated with Standing Stone Games, Daybreak Game Company, or with any maker of an AI assistant.

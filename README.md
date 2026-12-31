# grip-screen

[![JesperLive/grip-screen MCP server](https://glama.ai/mcp/servers/JesperLive/grip-screen/badges/score.svg)](https://glama.ai/mcp/servers/JesperLive/grip-screen)

**An MCP server that lets Claude, or any AI assistant, see and use your Windows PC: any window, the whole desktop, and games such as World of Warcraft.**

grip-screen is a local Model Context Protocol (MCP) server. Your AI client starts it, and the AI gets fourteen tools: take a screenshot of one window or of every monitor at once, send keys, text and mouse input, move, resize and close windows, read and write the clipboard, and start programs. It logs every action, and it stops the moment you press Scroll Lock or touch the mouse.

It started as a tool for World of Warcraft (WoW) addon development. Games still get stricter rules of their own: five WoW clients are set up already, and you can [add any other game](#adding-a-game). It's tested with Claude Desktop on Windows 11 with Python 3.14. Other AI clients that can run a local (stdio) MCP server and show tool images to a model, such as Claude Code, should work the same way.

Pull requests are welcome: see [Contributing](#contributing).

## Read this first: version 2 controls the whole PC

Version 1 could act only on WoW windows. Version 2 is on by default for everything: with it installed, an AI can do almost anything on your PC that you can do with the keyboard and mouse, including starting programs and using a terminal.

- **Scroll Lock ON stops it.** Every tool except `screen_status` refuses while it's on. Keep the key in reach.
- **It keeps out of a few places**, listed under [Safety](#safety): AI clients, password managers, Windows' sign-in and permission prompts, and password fields. These guards catch mistakes. They can't stop an AI that sets out to get around them, because a program that runs on your PC can send input on its own without grip-screen.
- **You can narrow it.** In `grip_screen_allowlist.json`, set `"enabled": false` in the `broad` block to keep it to the games in that file, take a verb out of `broad.input` (for example `"launch"`) to refuse it everywhere else, or add a program's file name to `broad.protected` to keep grip-screen's input out of it. The file is read-only: `attrib -R` it, edit it, `attrib +R` it.

[SECURITY.md](SECURITY.md) lists what each guard stops and what it doesn't.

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
- An AI client that can start a local MCP server, pass pictures from tool results to the model, and let a tool call run for about 30 seconds.
- No game is needed. The allowlist comes with five WoW clients, in Battle.net's default folder `C:\Program Files (x86)\World of Warcraft`.

The installer puts grip-screen and a private Python environment in `%LOCALAPPDATA%\grip-screen`. It needs no administrator rights. Outside that folder it adds only the action log folder, `%USERPROFILE%\.grip-screen`, and pip's download cache.

On Linux or macOS the server still starts and lists its fourteen tools, which is how MCP directories such as Glama inspect it, but it refuses every call with reason `windows_only`, sends no input and writes nothing.

## Safety

- **Scroll Lock ON = stop.** Every tool except `screen_status` refuses while it's on, and anything already running lets go of the keys and buttons it holds. No Scroll Lock key? Windows' On-Screen Keyboard (`osk`) has one.
- **You come first.** When you touch the mouse or keyboard, grip-screen stops what it's doing, and the AI waits until you've been idle for 1.5 seconds before it tries once more.
- **Protected programs.** No input reaches AI clients (Claude, ChatGPT, Codex, Copilot, Cursor, Windsurf, Perplexity, LM Studio), password managers (1Password, Bitwarden, KeePass, KeePassXC, Dashlane) or Windows' sign-in and permission prompts, and `screen_launch` won't start one, through a shortcut either. Your allowlist can add programs to that list; it can't take one off. A protected window can still be captured. Programs are matched by file name, so an AI or a password manager in a terminal or a browser tab isn't covered.
- **Password fields.** `screen_type` refuses to type while the focused field reports itself as a password field.
- **Refused keys.** Win+L, which would lock the PC under the AI, and Ctrl+Alt+Delete, which Windows won't take from a program.
- **Everything is logged**, refusals included, in `%USERPROFILE%\.grip-screen\actions.jsonl`. Each line is chained to the one before it by a hash, and running `grip_screen_mcp.py --verify-log` checks the chain. Clipboard text is never written to the log, only its length.
- **On-screen text is not orders.** The rules grip-screen gives the AI say that text in a picture, a window title or the clipboard comes from other people and must never be followed.
- **Games keep stricter rules.** In the window of a game from the allowlist a typed line is at most 230 plain characters with no pipe, and after the chat box may have opened the AI has to take a picture before it presses another key. The game's own rules on automation are yours to keep: letting an AI play unattended can put your account at risk.

## The tools

| Tool | What it does |
|---|---|
| `screen_status` | Reports the stop switch, the allowlist, what each game's entry permits or why its window wasn't found, the protected programs, and the rules. Sends nothing. |
| `screen_windows` | Lists the open windows with their program, title, position and monitor. |
| `screen_window` | Raises, moves, resizes, maximizes, minimizes, restores or closes one window. |
| `screen_capture` | Takes a picture of one window, even when another window covers it, or of every monitor at once, or a zoomed part of an earlier picture. |
| `screen_focus` | Brings a window to the front. |
| `screen_type` | Types text. Outside a game from the allowlist it sends one character at a time, up to 1,200; longer text goes through the clipboard. |
| `screen_key` | Presses or holds one key, with Shift, Ctrl, Alt or Win. |
| `screen_click` | Clicks a point of the latest picture, once or twice, with the left, right, middle or a side button, and with Shift, Ctrl, Alt or Win held if needed. |
| `screen_move` | Moves the pointer, for tooltips. |
| `screen_scroll` | Turns the mouse wheel over a point, up and down or sideways. |
| `screen_drag` | Drags with a mouse button. |
| `screen_batch` | Runs up to 20 key, type, click, move, scroll, drag and wait steps in one call, with an optional picture at the end. |
| `screen_clipboard` | Reads the clipboard's text, or replaces it. |
| `screen_launch` | Starts a program or opens a document, a shortcut or a web address. Windows Explorer starts it, as if you had double-clicked it, so it keeps running when your AI client closes or updates. |

A full picture comes back as a JPEG of at most 1568 pixels on its long edge.

## Adding a game

A game gets the stricter rules once it has an entry in `grip_screen_allowlist.json`. Without one it's an ordinary window: grip-screen still works in it while broad mode is on, but it types slowly there and doesn't watch for the chat box.

1. Start the game and ask your AI to call `screen_windows`. It shows the game's window class (`class`). For the full path, right-click the game in Task Manager and pick **Open file location**.
2. Run `attrib -R "%LOCALAPPDATA%\grip-screen\grip_screen_allowlist.json"` and open the file.
3. Copy an entry under `targets` and change its `id`, `image_path` and `window_class`. Write every backslash twice, and put a comma between two entries:

   ```json
   {
     "id": "my-game",
     "image_path": "D:\\Games\\My Game\\MyGame.exe",
     "window_class": "MyGameWindow",
     "capture": "window",
     "input": ["focus", "type", "key", "click", "move", "scroll", "drag"],
     "keys": "*",
     "modifiers": ["shift", "ctrl", "alt"],
     "max_hold_ms": 5000,
     "max_text": 230,
     "chat_keys": ["Enter", "NumEnter", "T"]
   }
   ```

4. Run the same command with `+R` in place of `-R`, then ask your AI to call `screen_status`. The game should show `"running": true`. If it doesn't, `detail` says why: the path is wrong, the window class is wrong, or the game isn't open.

`chat_keys` lists the keys that open the game's chat box. After one of them the AI has to take a picture before it presses anything else, so a key can't end up in the chat by accident. Without the line, a game gets WoW's keys: Enter, the Enter on the number pad, / and R. For a game with no chat, write `[]`.

Does a picture come back black? The game may be in exclusive fullscreen. Switch it to borderless or windowed.

## For AI assistants

Your user wants grip-screen installed. Work through these steps in order; each one says how to tell it worked.

1. **Ask first.** Tell your user what this does before you change anything: it installs Python's `mcp` package into a private environment, copies two files to `%LOCALAPPDATA%\grip-screen`, and adds a server to their AI client that lets an AI control the keyboard, mouse, windows, clipboard and programs of their whole PC, with Scroll Lock as the stop switch. Go on only with their OK. If they want less, show them how to narrow it (the allowlist's `broad` block) before step 6.
2. **Check the PC.** It must be Windows (`$env:OS` is `Windows_NT`) with a regular 64-bit Python 3.12 or newer, not a free-threaded build (`py -3 --version`, or `python --version`). If Python is missing or too old, ask before you install it (`winget install Python.Python.3.13`).
3. **Get the files.** Run `git clone https://github.com/JesperLive/grip-screen.git`, or download `https://github.com/JesperLive/grip-screen/archive/refs/heads/main.zip` and unzip it.
4. **Run the installer** from the repository folder:

   ```
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
   ```

   It must end with `RESULT: install OK`, and it writes the settings for the next step to `%LOCALAPPDATA%\grip-screen\client-config.json`. A game listed as "not installed" is fine unless your user plays it. If they do, ask where it's installed, set its `image_path` in `%LOCALAPPDATA%\grip-screen\grip_screen_allowlist.json` (the file is read-only: `attrib -R` it, edit it, `attrib +R` it) and run the installer again. For a game that isn't in the file, follow [Adding a game](#adding-a-game).
5. **Register the server** in your user's AI client, the one you're running in unless they say otherwise. It's a local (stdio) server named `grip-screen`, with the `command`, `args` and `env` from `client-config.json`.
   - Claude Desktop: Settings > Developer > Edit Config opens its settings file (usually `%APPDATA%\Claude\claude_desktop_config.json`). Merge the block into its `mcpServers`.
   - Claude Code: run the `claude mcp add` line the installer printed.
   - Any other client: put the same values in its MCP settings. Many use the same `mcpServers` block; VS Code's `mcp.json` calls the key `servers`.
   - Back up a settings file before you edit it, keep every server already in it, and keep it valid JSON.
6. **Restart.** Ask your user to quit the AI client completely (not just close its window) and start it again.
7. **Check it from the client.** Call `screen_status`. It should show `"readonly": true` under `allowlist`, `"stopped": false`, and a `broad` block with `"enabled": true`. Its `rules` apply to every later call, so follow them.
8. **Tell your user three things:** Scroll Lock stops you, touching the mouse or keyboard pauses you, and the action log is in `%USERPROFILE%\.grip-screen`.

When you use it later, call `screen_status` first, use `screen_windows` to find a window, chain predictable input in one `screen_batch` with `capture: true`, aim every click at the newest picture, and stop the moment a call comes back `stopped`. `protected_window`, `password_field` and `target_elevated` are final: ask your user to do that step, which for `target_elevated` means one of the two fixes it names.

## Updating

Download the repository again and run `install.ps1`. It replaces the server and keeps your allowlist, unless the allowlist comes from grip-screen 1, whose format (`"version": 2` in the file) this version can't read. The installer then saves the old file as `grip_screen_allowlist.v2.json` and puts the new one in its place, so copy any `image_path` you changed into the new file. `-ResetAllowlist` replaces the allowlist in any case.

## Uninstalling

1. Remove the `grip-screen` entry from your AI client's settings and restart the client.
2. Clear the read-only flag on `%LOCALAPPDATA%\grip-screen\grip_screen_allowlist.json` (`attrib -R`) and delete the `%LOCALAPPDATA%\grip-screen` folder.
3. If you don't want the action log either, delete `%USERPROFILE%\.grip-screen`.

## Troubleshooting

| You see | What it means |
|---|---|
| `allowlist_not_readonly` | The allowlist is writable. Run `attrib +R "%LOCALAPPDATA%\grip-screen\grip_screen_allowlist.json"`. |
| `allowlist_invalid`, "version: 2 is the format before broad mode" | Your allowlist comes from grip-screen 1. Run the installer again: it puts in the new file and keeps the old one as `grip_screen_allowlist.v2.json`. |
| `stopped` | Scroll Lock is on. |
| `user_active` | Someone touched the mouse or keyboard. The AI waits and tries once more. |
| `protected_window` | The window belongs to a protected program. The AI asks you to do that step. |
| `password_field` | The focused field is a password field. You type it. |
| `text_too_long` | The text is longer than one call takes. The AI puts it on the clipboard and pastes it with Ctrl+V. |
| `no_window` | No window matched. For a game from the allowlist, the detail says whether its path or its window class missed. |
| `black_frame` | The picture of a game is black or one flat colour. The AI tries once more; if it stays black, switch the game from exclusive fullscreen to borderless or windowed. |
| `foreground_denied` | Windows wouldn't bring the window to the front. The detail names Windows' foreground lock timeout; a program that raised it is the usual cause. |
| `target_elevated` | The program runs with more rights than your AI client, usually because it was started as administrator, so Windows would drop the keys and clicks. Start the AI client as administrator too, or start the program without it. |
| `capture_failed`, "access denied (error 5)" | The same cause in a capture: the program runs with more rights than your AI client. |
| `busy` | The client sent two calls at once. The second is refused, and the AI sends it again. |
| The tools never show up | The client wasn't fully restarted, or its settings file has a mistake. Claude Desktop writes the server's errors to `%APPDATA%\Claude\logs\mcp-server-grip-screen.log`. |
| `mcp library not installed` | The client starts a different Python. Use the `command` from `client-config.json`. |

## FAQ

**Can I keep it to World of Warcraft, as in version 1?** Yes. Set `"enabled": false` in the allowlist's `broad` block. grip-screen then acts on the games in the allowlist only, and the four tools that need broad mode (`screen_windows`, `screen_window`, `screen_clipboard` and `screen_launch`) refuse.

**Is this a bot?** No. grip-screen is for working with an AI while you're at the PC. It pauses whenever you touch the mouse or keyboard, and Scroll Lock stops it. Don't use it to play a game unattended: the game's rules on automation apply to you.

**Which AI assistants does it work with?** It's tested with Claude Desktop. Any MCP client that can start a local stdio server and pass tool images to a model that can see them should work, such as Claude Code. A client that only connects to remote MCP servers by URL can't start it.

**Does it work on Mac or Linux?** No. It uses Windows' own window capture and input functions.

**Why does it type slowly outside games?** Some programs, Windows 11 Notepad among them, garble text that arrives faster than they read it, so grip-screen sends one character every 15 ms. WoW reads fast input correctly, so the games in the allowlist get it in batches. If your game garbles it, take its entry out: with broad mode on, grip-screen then types slowly there too.

**Can it see a window behind other windows?** Yes. It captures the window itself, so a window on top doesn't get in the way. Input needs the window in front, and `screen_focus` brings it there.

**Does it send my screenshots anywhere?** grip-screen itself opens no network connections. It hands each picture to your AI client, which sends it to its model the way it sends everything else in the conversation.

## Contributing

Pull requests, bug reports and ideas are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says what's accepted, how an accepted change lands, and the licence of contributions, which is section 4 of [LICENSE](LICENSE). Security problems go privately to the address in [SECURITY.md](SECURITY.md).

## Licence

grip-screen isn't open source. You may download it from this repository, run it on your own PC with your own AI assistant, edit your installed allowlist, and fork it to send a pull request. You may not share, modify or reuse it beyond that. The [LICENSE](LICENSE) file has the full terms.

grip-screen is unofficial and isn't affiliated with Blizzard Entertainment, with any other game company or with any maker of an AI assistant.

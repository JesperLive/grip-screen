# Contributing to grip-screen

Pull requests, bug reports and ideas are all welcome. grip-screen is small and Windows-only, so a report from a
PC that isn't the author's is often the most useful thing you can send.

## Reporting a bug

Open an issue with the **Bug report** template. Paste the full output of `install.ps1` or of `verify_install.py`,
and say which Windows version, Python version, game and AI client you use. If an AI assistant hit an error
code such as `refused` or `aborted`, include the whole JSON it got back.

## Before you write code

For anything bigger than a small fix, open an issue first, so we agree on the change before you spend time on it.

Some changes won't be accepted, however well they're made:

- anything meant to let an AI play unattended, or to get around Blizzard's rules on automation;
- taking a program off the protected list, or letting the allowlist lift one;
- removing or weakening a safety fence: Scroll Lock as the stop switch, the pause when the user touches the mouse
  or keyboard, the read-only allowlist, the protected programs, the password-field check, the refused key
  combinations, or the action log.

## The licence of your contribution

grip-screen isn't open source. Section 2(f) of [LICENSE](LICENSE) lets you fork it and change your fork to prepare a
pull request, and section 4 says what you agree to when you send one: you confirm the work is yours to give, and you
grant the copyright holder the right to use it. The pull request template has a checkbox for this, and a pull request
without it ticked can't be merged.

## How an accepted change lands

The working source of grip-screen lives in a private repository, beside its full test suite and its mutation
checks. When a pull request is accepted, the change goes into that source first, the tests run there, and this
repository is then synced from it. Your pull request is either merged or closed with a link to the commit that
carries your change, and you're credited either way.

## Working on it

1. You need Windows 10 or 11 and Python 3.14, 64-bit. Python 3.14 is the version grip-screen is tested on.
2. Fork the repository, clone your fork, and install from it into a folder of its own:

   ```
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -InstallDir C:\gs-dev
   ```

3. After each change, copy `grip_screen_mcp.py` into that folder again and run the check with the folder's own
   Python:

   ```
   C:\gs-dev\venv-3.14\Scripts\python.exe verify_install.py C:\gs-dev\grip_screen_mcp.py
   ```

4. Try the change for real from an AI client, with the program it acts on running (the game, for a game's entry), and say
   in the pull request what you tried.

Keep to what the server already uses: the Python standard library and `mcp`. A new dependency needs an issue
first. Keep files plain ASCII, and match the style of the file you change.

Every pull request runs two checks: the smoke test, which installs the requirements on clean Windows and Linux
runners, starts the server and expects all fourteen tools, and the commit trailer check.

## Security problems

Please don't report a security problem in a public issue. [SECURITY.md](SECURITY.md) says where to send it.

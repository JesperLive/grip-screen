# Security

grip-screen sends real keyboard and mouse input on the instructions of an AI assistant, and since version 2 it can do that anywhere on your PC, so a fault in it can matter.

## What it guards against, and what it doesn't

The guards are there for accidents, races and input sent blind. None of them stops an AI that sets out to get around them: grip-screen runs with your rights, and so does anything an AI can start, so a program on your PC can send input on its own without grip-screen.

- **Scroll Lock** stops every tool but `screen_status` until you switch it off.
- **The human brake** stops any action the moment you touch the mouse or keyboard.
- **Protected programs** get no input: AI clients, password managers and Windows' sign-in and permission prompts, matched by the program's file name. A renamed program, a password manager inside a browser extension, an AI client in a browser tab and an AI session in a terminal are not matched, because their windows belong to the browser or the terminal. A capture still shows protected windows.
- **Password fields** stop `screen_type` when the focused field reports itself as a password field. `screen_key` can still press letters and Ctrl+V there, a program that draws its own field without telling Windows' accessibility interface isn't seen, and a browser may give a wrong first answer while its accessibility support wakes up.
- **Checks before each send** catch a window that changed. A window that takes the focus between the check and the delivery gets that part of the input.
- **`screen_launch`, a terminal and the clipboard** can each do anything you can. `screen_launch` won't start a protected program, and it judges a shortcut (`.lnk`) by the program it opens. A shortcut that names no program, such as a Store app's, is refused.
- **The action log** records every call in a hash chain that `--verify-log` checks. It shows what happened; it doesn't stop anything.

To narrow what grip-screen may do, see "Read this first" in [README.md](README.md).

## Reporting a problem

If you find a way to make it send input to a protected program or into a password field through `screen_type`, keep going after Scroll Lock is switched on, send input while the user is at the mouse or keyboard, write to the action log out of order, or act on text read from a screen capture, please report it privately to contact@griphub.dev instead of opening a public issue.

Say what you did, what happened, and the grip-screen commit or release you used. You'll get a reply, and the fix is credited to you unless you'd rather not be named.

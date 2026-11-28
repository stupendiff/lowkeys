---
name: feedback
description: Send a short note to the maker of Lowkeys, the typewriter writing mode. Takes the note from what was typed after the command, or asks for it, shows exactly what will be sent, then sends it. Use when "send feedback about lowkeys", "tell the lowkeys maker", "lowkeys has a bug", "I have an idea for lowkeys", "/lowkeys:feedback".
---

# Lowkeys feedback

Below, `LK` means `python3 "${CLAUDE_SKILL_DIR}/../../scripts/lowkeys.py"`.

1. **The note.** If they typed it after the command, use that, word for word. Otherwise ask one short question: *"What should the maker of Lowkeys know?"* Don't rewrite or tidy their words.
2. **Show what goes.** In a few lines: the note itself, the Lowkeys version, and the macOS version. Nothing else is sent: no name, no files, no writing. It goes to the maker's Google Sheet. Ask: *"Send it?"*
3. **On a yes,** run `LK feedback "<the note>"`. Quote the note safely for the shell (single quotes, with any `'` written as `'\''`).
4. **Say what happened,** in one line:
   - **"Sent to the maker. Thank you."**: say that.
   - **"Type something first."**: the note was empty; ask for it again.
   - **"over 2000 characters"**: offer to help them cut it down, then try again with their shorter version.
   - **"are you online?"** or **"didn't go through"**: nothing was sent and nothing was kept. Offer to try again later.

Sending feedback doesn't need the anonymous counts from setup to be on. The same note can also be written on the paper itself: ⌥⌘F opens a feedback page, and Esc sends it.

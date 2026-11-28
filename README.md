# Lowkeys

A typewriter writing mode for your Mac. It sits in the menu bar as a small **k**. Click it, or press a hotkey, and the whole screen becomes paper.

- **The paper moves, not the caret.** The line you're typing sits near the bottom of the screen and slides left under a fixed typing point. Near the margin a bell rings; then the carriage returns and the line rises.
- **Backspace doesn't erase.** It strikes the letter through and you carry on. The struck letters stay on the page while you write and are left out of what's saved.
- **Keyboard only.** No pointer, nothing to click, no paste, no dictation. Other displays go dark.
- **Nothing to lose.** The page is saved as you type, as a plain `.md` file. ⌘P writes a PDF beside it in an ordinary reading font.
- **Sounds.** A real typewriter: a 1940 Erika 5, one strike per key, a duller thud for space, the bell, the carriage coming back.

It is a Claude Code plugin: Claude builds the app on your Mac and sets it up. Your writing never leaves your Mac; see [What leaves your Mac](#what-leaves-your-mac) for the little that can.

## Install

```
/plugin marketplace add stupendiff/lowkeys
/plugin install lowkeys@lowkeys
```

Then run `/lowkeys:setup`. It asks where to save your writing, which hotkey you want, whether you want a goal for each sitting, and whether to send the maker an anonymous count when you install or update. Then it builds the app (about ten seconds, no internet needed).

### Updating

Claude Code doesn't fetch new versions of a plugin by itself. To get the latest:

```
/plugin marketplace update lowkeys
/plugin update lowkeys@lowkeys
```

The app on your Mac is rebuilt at the start of your next Claude Code session (or run `/lowkeys:setup` to do it now). Your writing, settings and pages are kept.

| Command | What it does | Or just say |
|---|---|---|
| `/lowkeys:setup` | Install, or change the folder, hotkey, goal, sounds, font | "set up lowkeys", "change the lowkeys hotkey" |
| `/lowkeys:open` | Open the page now | "open the typewriter" |
| `/lowkeys:feedback` | Send a note to the maker | "tell the lowkeys maker…" |
| `/lowkeys:remove` | Remove the app and its login item | "uninstall lowkeys" |

## Keys

| Key | What it does |
|---|---|
| ⌃⌥L (or click the **k**) | Open the page |
| Esc, ⌘Q or ⌘W | Close the page. It is always saved first. |
| ⌘S | Save now |
| ⌘P | Write a PDF beside the text file |
| ⌘N | Put this page away and start a clean one |
| ⌘O | Your pages, newest first. ↑ ↓ to choose, or type a few words to find the pages that hold them. Return reads one, Return again carries on writing it, Esc steps back. ⌘P, ⌘C and ⌘N work here too, on the chosen page, and ⌘⌫ twice moves it to the Trash. |
| ⌘⌫, twice | On the ⌘O list, or while reading a page: move that page and its PDF to the Trash. The first press asks; any other key changes your mind. Put it back from the Trash if you need it. |
| ⌘C | Copy the whole page, without the struck letters |
| ⌫ | Strike the last letter. A space isn't struck: it is taken back and the gap closes. |
| ⌥⌫ | Strike the last word |
| Hold ⌥ | Show the word count and minutes until you let go |
| ⌘M | Sounds on or off |
| ⌘D | Light or dark paper. Remembered. |
| ⌘+ / ⌘− / ⌘0 | Bigger, smaller, usual type. Remembered. |
| ⌥⌘F | Write a note to the maker (below) |
| Hold ⌘/ | Show all of these keys on the page. A faint reminder sits in the corner until you've typed a few letters. |

Switching to another app also closes the page (saved). Opening Lowkeys again picks up the page you left, until ⌘N starts a new one. Right-click the **k** for New page, Show writing folder, Sounds and Quit.

## A goal for each sitting

Optional: a number of words or minutes, set in `/lowkeys:setup`. Nothing is shown while you write. When you get there, two bells ring, once.

## Feedback

Three ways to tell the maker something:

- **⌥⌘F** on the paper opens a feedback page. A question is printed at the top; you type the answer like any page. **Esc** (or ⌘Q, ⌘W) sends it and closes. **⌘N** skips it and gives you a clean page. An empty page just closes. What you type is kept as a draft in `~/Library/Application Support/lowkeys/`, not with your writing, until it is sent; if it can't be sent, it is still there next time you press ⌥⌘F.
- **`/lowkeys:feedback`** in Claude Code sends a note from there.
- **Once, after your second page,** Lowkeys opens on the feedback page by itself. It never asks again. ⌘N skips it.

A note sends what you typed (up to 2000 characters), the Lowkeys version and the macOS version. Nothing else.

## Requirements

- macOS 13 or newer.
- Xcode Command Line Tools (`xcode-select --install`), because the app is compiled on your Mac. If you have `git`, you almost certainly have them.
- Python 3.9 or newer for the setup script. Nothing is installed with pip.

## Where things go

| What | Where | Change it |
|---|---|---|
| Your writing (`.md` and `.pdf`) | `~/Documents/Lowkeys/` | `/lowkeys:setup`, or `--save-dir` |
| The app, `config.json`, `state.json` | `~/Library/Application Support/lowkeys/` | |
| A feedback note not sent yet | `~/Library/Application Support/lowkeys/feedback-draft.md` | |
| Start at login | `~/Library/LaunchAgents/com.stupendiff.lowkeys.plist` | `--login off` |
| Logs | `~/Library/Logs/lowkeys/` | |

To remove it by hand: `python3 plugins/lowkeys/scripts/lowkeys.py uninstall --all`. Your writing is never deleted.

`config.json` can be edited by hand:

```json
{
  "save_dir": "~/Documents/Lowkeys",
  "hotkey": "ctrl+opt+l",
  "goal": { "words": 500 },
  "sounds": true,
  "volume": 0.8,
  "sounds_dir": null,
  "font": null,
  "margin": 62,
  "login": true,
  "share": false
}
```

- `goal` is `null`, `{"words": N}` or `{"minutes": N}`.
- `font` is any font installed on your Mac; `null` is the bundled Courier Prime.
- `margin` is how many columns a line runs before the carriage returns by itself.
- `sounds_dir` is a folder of your own recordings (below).
- `share` is whether the anonymous counts (below) are sent. With it on, `install_id` sits beside it.

## What leaves your Mac

Your writing never does. Only two things ever do, and each only when you choose:

- **A note you send** (⌥⌘F then Esc, or `/lowkeys:feedback`): the note, the Lowkeys version, the macOS version.
- **Anonymous counts**, only if you said yes at setup (`"share": true`). One count when Lowkeys is installed and one each time it updates; nothing while you write. Each holds exactly:
  - `event`: install or update
  - `version`: the Lowkeys version
  - `install_id`: a random id made on your Mac when you said yes
  - `os`: the macOS version
  - `timezone`: like `Asia/Kolkata`
  - `country`: the region your Mac is set to, like `IN`

  Never your words, file names, page counts, user name or computer name. Both go to the maker's Google Sheet, which never sees your IP address. A count that can't be sent is dropped (it is noted in `~/Library/Logs/lowkeys/share.log`).

To stop the counts: `/lowkeys:setup` and say so, or `python3 plugins/lowkeys/scripts/lowkeys.py install --share off`, or set `"share": false` in `config.json`. Turning it off also forgets the id.

## Your own sounds

The keys, space, backspace and carriage are recorded from an Erika 5 typewriter (CC BY 4.0, see `app/sounds/CREDITS.md`), cut by `tools/cut_sounds.py`; the bell and goal chime are synthesized by `tools/make_sounds.py`. To use your own, put files with these names in a folder and point `sounds_dir` at it:

`key1`, `key2`, … (one is picked at random for each letter), `space`, `strike`, `return`, `bell`, `goal`, as `.wav`, `.aiff`, `.m4a` or `.mp3`. Anything you leave out falls back to the bundled sound.

## What it doesn't do

- Accents typed with dead keys (⌥E then E) and non-Latin input methods. Lowkeys reads raw keys; that is also what keeps paste and dictation out.
- Backspace across lines. Once the carriage has returned, that line is on the paper.

## Development

```
plugins/lowkeys/
  app/Lowkeys.swift       the whole native app (menu bar, window, keys, sounds, files, PDF)
  app/build.sh            swiftc → Lowkeys.app, ad-hoc signed
  app/web/model.js        the text model: lines, margin, strikes, clean text
  app/web/page.*          the paper; draws what the model says
  scripts/lowkeys.py      check | install | run | sync | feedback | uninstall
  tools/cut_sounds.py     cuts the recorded sounds into app/sounds/
  tools/make_sounds.py    synthesizes the bell and goal chime
feedback/Code.gs          the maker's Apps Script: feedback and adoption rows in one Sheet
```

```bash
node --test plugins/lowkeys/tests/model.test.mjs
python3 -m unittest discover plugins/lowkeys/tests
```

- Open `plugins/lowkeys/app/web/page.html` in a browser to tune the look and motion. It reads the keyboard itself there, silently, and saves nothing.
- `app/build.sh /tmp/lk 0.0.0` builds a copy without installing it. `Lowkeys --selftest <folder>` on that copy types a few lines by itself, saves, prints, closes and reopens, then writes `report.json` and three screenshots to the folder. Point `LOWKEYS_HOME` at a scratch folder first so it uses its own config, and set `LOWKEYS_FEEDBACK_URL=` (empty) so nothing is sent.

## Credits

- [Courier Prime](https://github.com/quoteunquoteapps/CourierPrime) by Alan Dague-Greene for Quote-Unquote Apps, under the SIL Open Font License 1.1 (`app/fonts/OFL.txt`).

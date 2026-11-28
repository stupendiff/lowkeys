"""Tests for scripts/lowkeys.py.

    python3 -m unittest discover plugins/lowkeys/tests

Everything is written under a temp folder, and LOWKEYS_NO_SYSTEM=1 stops the
script compiling, calling launchctl or starting the app.
"""
import contextlib
import getpass
import importlib.util
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CLI = os.path.join(ROOT, "scripts", "lowkeys.py")

SANDBOX = tempfile.mkdtemp(prefix="lowkeys-test-")
os.environ["LOWKEYS_HOME"] = os.path.join(SANDBOX, "home")
os.environ["LOWKEYS_PLIST"] = os.path.join(SANDBOX, "agents", "com.stupendiff.lowkeys.plist")
os.environ["LOWKEYS_LOGS"] = os.path.join(SANDBOX, "logs")
os.environ["LOWKEYS_NO_SYSTEM"] = "1"
os.environ["LOWKEYS_FEEDBACK_URL"] = ""     # nothing a test runs may reach the network

spec = importlib.util.spec_from_file_location("lowkeys", CLI)
lk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lk)

WRITING = os.path.join(SANDBOX, "writing")


def cli(*args):
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, text=True)


def reset():
    for name in ("home", "agents", "logs", "writing"):
        shutil.rmtree(os.path.join(SANDBOX, name), ignore_errors=True)


def tearDownModule():
    shutil.rmtree(SANDBOX, ignore_errors=True)


class Hotkey(unittest.TestCase):
    def test_tidies_names_and_order(self):
        self.assertEqual(lk.parse_hotkey("Option+Control+L"), "ctrl+opt+l")
        self.assertEqual(lk.parse_hotkey("cmd + shift + space"), "shift+cmd+space")
        self.assertEqual(lk.parse_hotkey("alt+ctrl+7"), "ctrl+opt+7")

    def test_off(self):
        for word in ("off", "none", "OFF", ""):
            self.assertEqual(lk.parse_hotkey(word), "off")

    def test_needs_ctrl_or_cmd(self):
        with self.assertRaises(ValueError):
            lk.parse_hotkey("opt+l")
        with self.assertRaises(ValueError):
            lk.parse_hotkey("opt+shift+l")

    def test_needs_one_real_key(self):
        for bad in ("ctrl+opt", "ctrl+l+k", "ctrl+f13", "ctrl+é", "l"):
            with self.assertRaises(ValueError, msg=bad):
                lk.parse_hotkey(bad)

    def test_shown_the_mac_way(self):
        self.assertEqual(lk.show_hotkey("ctrl+opt+l"), "⌃⌥L")
        self.assertEqual(lk.show_hotkey("shift+cmd+space"), "⇧⌘Space")
        self.assertEqual(lk.show_hotkey("off"), "off")


class Versions(unittest.TestCase):
    def test_newer(self):
        self.assertTrue(lk._newer("0.2.0", "0.1.9"))
        self.assertTrue(lk._newer("0.10.0", "0.9.0"))
        self.assertTrue(lk._newer("1.0.0", None))
        self.assertFalse(lk._newer("0.1.0", "0.1.0"))
        self.assertFalse(lk._newer("0.1.0", "0.2.0"))

    def test_plugin_json_has_a_version(self):
        self.assertRegex(lk.plugin_version(), r"^\d+\.\d+\.\d+$")


class Plist(unittest.TestCase):
    def test_starts_at_login_and_is_not_kept_alive(self):
        xml = lk.plist_xml()
        self.assertIn("<string>com.stupendiff.lowkeys</string>", xml)
        self.assertIn("<key>RunAtLoad</key><true/>", xml)
        self.assertNotIn("KeepAlive", xml)
        self.assertIn(os.path.join(os.environ["LOWKEYS_HOME"], "Lowkeys.app", "Contents", "MacOS", "Lowkeys"), xml)
        self.assertIn(os.path.join(os.environ["LOWKEYS_LOGS"], "err.log"), xml)


class Install(unittest.TestCase):
    def setUp(self):
        reset()

    def config(self):
        with open(os.path.join(os.environ["LOWKEYS_HOME"], "config.json")) as f:
            return json.load(f)

    def test_check_before_install(self):
        out = json.loads(cli("check").stdout)
        self.assertFalse(out["installed"])
        self.assertIsNone(out["config"])
        self.assertEqual(out["defaults"]["hotkey"], "ctrl+opt+l")

    def test_dry_run_writes_nothing(self):
        r = cli("install", "--save-dir", WRITING, "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Would build", r.stdout)
        self.assertFalse(os.path.exists(os.environ["LOWKEYS_HOME"]))
        self.assertFalse(os.path.exists(WRITING))

    def test_install_lays_everything_out(self):
        r = cli("install", "--save-dir", WRITING, "--goal-words", "500")
        self.assertEqual(r.returncode, 0, r.stderr)
        home = os.environ["LOWKEYS_HOME"]
        self.assertTrue(os.path.isdir(WRITING))
        self.assertTrue(os.path.exists(os.path.join(home, "app", "Lowkeys.swift")))
        self.assertTrue(os.path.exists(os.path.join(home, "app", "web", "page.html")))
        self.assertTrue(os.path.exists(os.path.join(home, "app", "sounds", "bell.wav")))
        self.assertTrue(os.path.exists(os.path.join(home, "Lowkeys.app", "Contents", "MacOS", "Lowkeys")))
        with open(os.path.join(home, "VERSION")) as f:
            self.assertEqual(f.read().strip(), lk.plugin_version())
        self.assertTrue(os.path.exists(os.environ["LOWKEYS_PLIST"]))
        cfg = self.config()
        self.assertEqual(cfg["save_dir"], WRITING)
        self.assertEqual(cfg["goal"], {"words": 500})
        self.assertEqual(cfg["hotkey"], "ctrl+opt+l")
        self.assertIn("500 words", r.stdout)
        self.assertTrue(json.loads(cli("check").stdout)["installed"])

    def test_rerun_changes_only_what_it_is_told(self):
        cli("install", "--save-dir", WRITING, "--goal-minutes", "20", "--sounds", "off")
        r = cli("install", "--hotkey", "cmd+shift+k")
        self.assertEqual(r.returncode, 0, r.stderr)
        cfg = self.config()
        self.assertEqual(cfg["hotkey"], "shift+cmd+k")
        self.assertEqual(cfg["save_dir"], WRITING)
        self.assertEqual(cfg["goal"], {"minutes": 20})
        self.assertFalse(cfg["sounds"])
        self.assertIn("updated", r.stdout)

    def test_goal_off_and_none_values(self):
        cli("install", "--save-dir", WRITING, "--goal-words", "300", "--font", "Menlo")
        cli("install", "--goal", "off", "--font", "none")
        cfg = self.config()
        self.assertIsNone(cfg["goal"])
        self.assertIsNone(cfg["font"])

    def test_login_off_removes_the_login_item(self):
        cli("install", "--save-dir", WRITING)
        self.assertTrue(os.path.exists(os.environ["LOWKEYS_PLIST"]))
        cli("install", "--login", "off")
        self.assertFalse(os.path.exists(os.environ["LOWKEYS_PLIST"]))
        self.assertFalse(self.config()["login"])

    def test_bad_values_are_refused_and_nothing_is_written(self):
        for flags in (["--hotkey", "opt+l"], ["--goal-words", "0"], ["--volume", "3"], ["--margin", "5"]):
            r = cli("install", "--save-dir", WRITING, *flags)
            self.assertNotEqual(r.returncode, 0, flags)
            self.assertFalse(os.path.exists(os.environ["LOWKEYS_HOME"]), flags)

    def test_run_before_install_says_so(self):
        r = cli("run")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("/lowkeys:setup", r.stderr)


class Sync(unittest.TestCase):
    def setUp(self):
        reset()

    def version_file(self):
        return os.path.join(os.environ["LOWKEYS_HOME"], "VERSION")

    def test_nothing_installed_nothing_done(self):
        self.assertIsNone(lk.sync())
        self.assertFalse(os.path.exists(os.environ["LOWKEYS_HOME"]))

    def test_same_version_nothing_done(self):
        cli("install", "--save-dir", WRITING)
        self.assertIsNone(lk.sync())

    def test_older_install_is_brought_forward(self):
        cli("install", "--save-dir", WRITING)
        with open(self.version_file(), "w") as f:
            f.write("0.0.1\n")
        marker = os.path.join(os.environ["LOWKEYS_HOME"], "app", "stale.txt")
        with open(marker, "w") as f:
            f.write("old")
        msg = lk.sync()
        self.assertIn("0.0.1", msg)
        self.assertIn(lk.plugin_version(), msg)
        self.assertFalse(os.path.exists(marker))
        with open(self.version_file()) as f:
            self.assertEqual(f.read().strip(), lk.plugin_version())

    def test_never_goes_backwards(self):
        cli("install", "--save-dir", WRITING)
        with open(self.version_file(), "w") as f:
            f.write("99.0.0\n")
        self.assertIsNone(lk.sync())
        with open(self.version_file()) as f:
            self.assertEqual(f.read().strip(), "99.0.0")

    def test_quiet_sync_prints_nothing_to_stdout(self):
        cli("install", "--save-dir", WRITING)
        with open(self.version_file(), "w") as f:
            f.write("0.0.1\n")
        r = cli("sync", "--quiet")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")


class Reply(object):
    """What urlopen hands back: the Apps Script's JSON answer."""
    def __init__(self, obj):
        self.body = json.dumps(obj).encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def sent(urlopen):
    """The JSON bodies of every POST urlopen was asked to make."""
    return [json.loads(c.args[0].data.decode("utf-8")) for c in urlopen.call_args_list]


class Online(unittest.TestCase):
    """Runs the script in this process with urlopen replaced, so nothing really leaves."""
    URL = "https://script.example/exec"

    def setUp(self):
        reset()
        patches = [mock.patch.object(lk, "FEEDBACK_URL", self.URL),
                   mock.patch.object(lk, "timezone_name", return_value="Asia/Kolkata"),
                   mock.patch.object(lk, "country_code", return_value="IN"),
                   mock.patch.object(lk, "macos_version", return_value="15.3")]
        self.urlopen = mock.patch.object(lk.urllib.request, "urlopen", return_value=Reply({"ok": True}))
        for p in patches + [self.urlopen]:
            p.start()
            self.addCleanup(p.stop)
        self.urlopen = lk.urllib.request.urlopen

    def run_lk(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            lk.main(list(args))
        return out.getvalue()

    def config(self):
        with open(lk.CONFIG) as f:
            return json.load(f)

    def set_version(self, v):
        with open(lk.VERSION, "w") as f:
            f.write(v + "\n")


class Adoption(Online):
    def test_share_is_off_by_default_and_nothing_is_sent(self):
        out = self.run_lk("install", "--save-dir", WRITING)
        self.assertFalse(self.config()["share"])
        self.assertNotIn("install_id", self.config())
        self.urlopen.assert_not_called()
        self.assertIn("Anonymous counts: off", out)

    def test_share_on_sends_exactly_the_allowed_fields(self):
        self.run_lk("install", "--save-dir", WRITING, "--share", "on")
        self.assertEqual(self.urlopen.call_count, 1)
        req = self.urlopen.call_args.args[0]
        self.assertEqual(req.full_url, self.URL)
        self.assertLessEqual(self.urlopen.call_args.kwargs.get("timeout", 99), 5)
        body = sent(self.urlopen)[0]
        self.assertEqual(set(body), {"kind", "plugin", "event", "install_id", "version",
                                     "os", "timezone", "country"})
        self.assertEqual(body["kind"], "adoption")
        self.assertEqual(body["plugin"], "lowkeys")
        self.assertEqual(body["event"], "install")
        self.assertEqual(body["install_id"], self.config()["install_id"])
        self.assertEqual(body["version"], lk.plugin_version())
        self.assertEqual((body["os"], body["timezone"], body["country"]), ("15.3", "Asia/Kolkata", "IN"))
        text = json.dumps(body)
        for private in (getpass.getuser(), socket.gethostname(), WRITING):
            self.assertNotIn(private, text)

    def test_install_then_update_events(self):
        self.run_lk("install", "--save-dir", WRITING, "--share", "on")
        self.run_lk("install", "--hotkey", "cmd+shift+k")       # same version: no event
        self.assertEqual(self.urlopen.call_count, 1)
        self.set_version("0.0.1")
        self.run_lk("install")
        self.assertEqual([b["event"] for b in sent(self.urlopen)], ["install", "update"])

    def test_rebuild_of_the_same_version_or_an_older_one_sends_nothing(self):
        self.run_lk("install", "--save-dir", WRITING, "--share", "on")
        self.run_lk("install", "--rebuild")
        self.set_version("99.0.0")
        self.run_lk("install")
        self.assertEqual(self.urlopen.call_count, 1)

    def test_sync_sends_an_update_only_when_sharing(self):
        self.run_lk("install", "--save-dir", WRITING)
        self.set_version("0.0.1")
        lk.sync()
        self.urlopen.assert_not_called()
        self.run_lk("install", "--share", "on")       # an update, so one ping now
        self.set_version("0.0.1")
        self.urlopen.reset_mock()
        lk.sync()
        self.assertEqual([b["event"] for b in sent(self.urlopen)], ["update"])

    def test_install_id_only_made_when_share_is_turned_on(self):
        self.run_lk("install", "--save-dir", WRITING, "--share", "off")
        self.assertNotIn("install_id", self.config())
        self.run_lk("install", "--share", "on")
        first = self.config()["install_id"]
        self.assertRegex(first, r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[0-9a-f]{4}-[0-9a-f]{12}$")
        self.run_lk("install", "--share", "on")
        self.assertEqual(self.config()["install_id"], first)

    def test_turning_share_off_stops_pings_and_forgets_the_id(self):
        self.run_lk("install", "--save-dir", WRITING, "--share", "on")
        self.run_lk("install", "--share", "off")
        self.assertFalse(self.config()["share"])
        self.assertNotIn("install_id", self.config())
        self.urlopen.reset_mock()
        self.set_version("0.0.1")
        self.run_lk("install")
        lk.sync()
        self.urlopen.assert_not_called()

    def test_a_failed_ping_never_fails_the_install(self):
        self.urlopen.side_effect = OSError("offline")
        out = self.run_lk("install", "--save-dir", WRITING, "--share", "on")
        self.assertIn("installed", out)
        with open(os.path.join(os.environ["LOWKEYS_LOGS"], "share.log")) as f:
            self.assertIn("not sent", f.read())

    def test_a_refused_ping_is_logged_too(self):
        self.urlopen.return_value = Reply({"ok": False, "error": "busy"})
        self.run_lk("install", "--save-dir", WRITING, "--share", "on")
        with open(os.path.join(os.environ["LOWKEYS_LOGS"], "share.log")) as f:
            self.assertIn("busy", f.read())


class Feedback(Online):
    def test_sends_the_note_and_two_versions(self):
        out = self.run_lk("feedback", "the", "bell", "is", "lovely")
        self.assertIn("Thank you", out)
        body = sent(self.urlopen)[0]
        self.assertEqual(body, {"kind": "feedback", "plugin": "lowkeys", "version": lk.plugin_version(),
                                "os": "15.3", "message": "the bell is lovely"})

    def test_does_not_need_sharing(self):
        self.run_lk("install", "--save-dir", WRITING)
        self.assertTrue(lk.send_feedback("hi")[0])
        self.assertEqual(self.urlopen.call_count, 1)

    def test_empty_is_refused_before_anything_is_sent(self):
        for msg in ("", "   \n "):
            ok, why = lk.send_feedback(msg)
            self.assertFalse(ok)
            self.assertIn("Type something", why)
        with self.assertRaises(SystemExit) as e:
            self.run_lk("feedback")
        self.assertIn("Type something", str(e.exception.code))
        self.urlopen.assert_not_called()

    def test_too_long_is_refused(self):
        self.assertTrue(lk.send_feedback("x" * 2000)[0])
        ok, why = lk.send_feedback("x" * 2001)
        self.assertFalse(ok)
        self.assertIn("2000", why)
        self.assertEqual(self.urlopen.call_count, 1)

    def test_offline_says_so(self):
        self.urlopen.side_effect = OSError("no route")
        ok, why = lk.send_feedback("hello")
        self.assertFalse(ok)
        self.assertIn("online", why)

    def test_a_refusal_says_why(self):
        self.urlopen.return_value = Reply({"ok": False, "error": "busy"})
        ok, why = lk.send_feedback("hello")
        self.assertFalse(ok)
        self.assertIn("busy", why)

    def test_no_url_means_switched_off(self):
        with mock.patch.object(lk, "FEEDBACK_URL", ""):
            self.assertFalse(lk.send_feedback("hello")[0])
        self.urlopen.assert_not_called()


class Facts(unittest.TestCase):
    def test_country_from_the_locale(self):
        self.assertEqual(lk.country_code("en_IN"), "IN")
        self.assertEqual(lk.country_code("zh-Hans_CN"), "CN")
        self.assertEqual(lk.country_code("en_US@rg=gbzzzz"), "GB")
        self.assertEqual(lk.country_code("en"), "")
        self.assertEqual(lk.country_code(""), "")

    def test_timezone_from_localtime(self):
        with mock.patch.object(lk.os, "readlink", return_value="/var/db/timezone/zoneinfo/Asia/Kolkata"):
            self.assertEqual(lk.timezone_name(), "Asia/Kolkata")
        with mock.patch.object(lk.os, "readlink", side_effect=OSError):
            self.assertEqual(lk.timezone_name(), "")


class Uninstall(unittest.TestCase):
    def setUp(self):
        reset()

    def test_removes_the_app_and_keeps_settings_and_writing(self):
        cli("install", "--save-dir", WRITING)
        page = os.path.join(WRITING, "2026-01-01-0900.md")
        with open(page, "w") as f:
            f.write("words\n")
        r = cli("uninstall")
        self.assertEqual(r.returncode, 0, r.stderr)
        home = os.environ["LOWKEYS_HOME"]
        self.assertFalse(os.path.exists(os.path.join(home, "Lowkeys.app")))
        self.assertFalse(os.path.exists(os.path.join(home, "app")))
        self.assertFalse(os.path.exists(os.environ["LOWKEYS_PLIST"]))
        self.assertTrue(os.path.exists(os.path.join(home, "config.json")))
        self.assertTrue(os.path.exists(page))
        self.assertIn("untouched", r.stdout)

    def test_all_removes_settings_but_never_the_writing(self):
        cli("install", "--save-dir", WRITING)
        page = os.path.join(WRITING, "page.md")
        with open(page, "w") as f:
            f.write("words\n")
        cli("uninstall", "--all")
        self.assertFalse(os.path.exists(os.environ["LOWKEYS_HOME"]))
        self.assertTrue(os.path.exists(page))

    def test_uninstall_when_nothing_is_there(self):
        r = cli("uninstall")
        self.assertEqual(r.returncode, 0)
        self.assertIn("wasn't installed", r.stdout)


class Shipped(unittest.TestCase):
    """What the plugin carries has to be there for the build to work."""

    def test_app_files(self):
        for rel in ("Lowkeys.swift", "build.sh", "web/page.html", "web/page.css", "web/page.js",
                    "web/model.js", "fonts/CourierPrime-Regular.ttf", "fonts/OFL.txt"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "app", rel)), rel)

    def test_the_app_and_the_script_send_to_the_same_place(self):
        with open(os.path.join(ROOT, "app", "Lowkeys.swift")) as f:
            self.assertIn('"%s"' % lk.MAKER_URL, f.read())

    def test_the_key_sheet_lists_feedback(self):
        with open(os.path.join(ROOT, "app", "web", "page.html")) as f:
            self.assertIn("⌥⌘F", f.read())

    def test_the_key_sheet_lists_trash_and_the_corner_hint_is_on_the_paper(self):
        with open(os.path.join(ROOT, "app", "web", "page.html")) as f:
            html = f.read()
        self.assertIn("⌘⌫", html)
        self.assertIn("move to trash, press twice", html)
        self.assertIn('<div id="help">hold ⌘/ for keys</div>', html)
        with open(os.path.join(ROOT, "app", "web", "page.js")) as f:
            self.assertIn("M.helpGone(", f.read())

    def test_pages_go_to_the_trash_and_are_never_deleted(self):
        with open(os.path.join(ROOT, "app", "Lowkeys.swift")) as f:
            swift = f.read()
        self.assertIn("trashItem(at: page.url", swift)
        self.assertIn("trashItem(at: pdf", swift)
        self.assertIn("⌘⌫ again moves it to the trash", swift)
        self.assertIn("moved to trash", swift)
        self.assertIn("could not move it to the trash", swift)
        # Outside the self-test, removeItem is only for the app's own files, never a page.
        app = swift.split("// MARK: - Self-test")[0]
        for line in app.splitlines():
            if "removeItem(" in line:
                self.assertIn("Paths.", line)

    def test_every_skill_has_a_name_and_description(self):
        for name in ("setup", "open", "remove", "feedback"):
            with open(os.path.join(ROOT, "skills", name, "SKILL.md")) as f:
                head = f.read().split("---")[1]
            self.assertIn("name: %s" % name, head)
            self.assertIn("description:", head)

    def test_every_sound_the_app_asks_for(self):
        for name in ("key1", "key2", "key3", "key4", "key5", "key6", "key7",
                     "space", "strike", "return", "bell", "goal"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "app", "sounds", name + ".wav")), name)

    def test_recorded_sounds_are_credited(self):
        with open(os.path.join(ROOT, "app", "sounds", "CREDITS.md")) as f:
            credits = f.read()
        self.assertIn("WWS_Typewriter", credits)
        self.assertIn("CC BY 4.0", credits)

    def test_sounds_come_out_the_same_every_time(self):
        spec = importlib.util.spec_from_file_location("make_sounds", os.path.join(ROOT, "tools", "make_sounds.py"))
        ms = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ms)
        out = os.path.join(SANDBOX, "sounds")
        ms.main(out)
        for name in ("bell", "goal"):
            with open(os.path.join(out, name + ".wav"), "rb") as a, \
                 open(os.path.join(ROOT, "app", "sounds", name + ".wav"), "rb") as b:
                self.assertEqual(a.read(), b.read(), name)


if __name__ == "__main__":
    unittest.main()

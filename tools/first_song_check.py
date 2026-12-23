"""The first minute: open Keys with no piano and no files, and finish a song.

    .venv\\Scripts\\python.exe tools\\first_song_check.py

Three parts. The songs that come with Keys open as ordinary library entries. A key played
on the screen reaches the engine in order and never sticks. Then a browser does what a new
person does: Home, one click, Ode to Joy on the computer's own keys, all the way to the end.

The browser part needs playwright, like ui_check.py. It runs against a silent app with
throwaway data (ui_sandbox.py) and fails if any note of the tune was not heard.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
DATA = Path(tempfile.mkdtemp(prefix="keys-first-"))
os.environ["KEYS_DATA_DIR"] = str(DATA)

from backend import server, starters  # noqa: E402
from backend.scores import Library  # noqa: E402

LETTERS = dict(zip(range(48, 77), "zsxdcvgbhnjmq2w3er5t6y7ui9o0p"))     # typing.js, Z on C3
ok = True


def step(label: str, passed: bool, detail: str = "") -> None:
    global ok
    ok = ok and bool(passed)
    print(f"  [{'PASS' if passed else 'FAIL'}] {label}" + (f" -- {detail}" if detail else ""))


def library_part() -> None:
    print("1. the songs that come with Keys")
    lib = Library()
    names = [s["id"] for s in starters.listing(lib)]
    step("every song in the list has its file", names == [s["id"] for s in starters.STARTERS], str(names))
    for s in starters.STARTERS:
        meta = starters.open_one(lib, s["id"]) or {}
        step(f"{s['title']}: opens, two hands, {s['bars']} bars",
             meta.get("title") == s["title"] and meta.get("staves") == [1, 2]
             and meta.get("measures") == s["bars"] and not meta.get("warnings"), lib.last_error or str(meta.get("measures")))
        right = [n for n in lib.parsed(meta["id"]).to_dict()["notes"] if n["staff"] == 1]
        step(f"{s['title']}: the tune is on the computer's keys", all(n["midi"] in LETTERS for n in right))
    first = starters.STARTERS[0]["id"]
    a, b = starters.open_one(lib, first), starters.open_one(lib, first)
    step("opening one twice is one song", a["id"] == b["id"] and len(lib.all()) == len(starters.STARTERS))
    lib.remove(a["id"])
    step("removed, it is offered again and opens again",
         starters.listing(lib)[0]["score_id"] == "" and starters.open_one(lib, first)["id"] != a["id"])
    step("a name that is not one of them is refused", starters.open_one(lib, "../config") is None)
    step("the installer ships them", '"songs"' in (ROOT / "packaging" / "keys.spec").read_text("utf-8"))


def socket_part() -> None:
    print("2. a key on the screen")
    sent: list[tuple[int, int]] = []
    was, server.play_key = server.play_key, lambda _e, _h, n, v: sent.append((n, v))
    try:
        down: set[int] = set()
        for text in ("k 60 90", "k 64 200", "k 60 0"):
            server._screen_key(text, down)
        step("presses and releases go through in order, velocity kept in range",
             sent == [(60, 90), (64, 127), (60, 0)] and down == {64}, str(sent))
        sent.clear()
        for text in (".", "", "k", "k 60", "k x 90", "k 128 90", "k -1 90", "k 60 90 1", "q 60 90", "k 61 0"):
            server._screen_key(text, down)
        step("the heartbeat, junk and a release with no press do nothing", not sent and down == {64}, str(sent))
    finally:
        server.play_key = was


def browser_part() -> None:
    print("3. a new person, no piano")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        step("playwright is installed", False, "pip install playwright && playwright install chromium")
        return
    import ui_sandbox
    from ui_check import free_port
    port, box = free_port(), Path(tempfile.mkdtemp(prefix="keys-first-ui-"))
    cfg = json.loads(json.dumps(ui_sandbox.SILENT_CONFIG))
    cfg["ui"].update(detail="simple", computer_keys=None)
    (box / "config.local.json").write_text(json.dumps(cfg), "utf-8")
    base = f"http://127.0.0.1:{port}"
    with open(box / "server.log", "w", encoding="utf-8") as log:
        proc = subprocess.Popen([sys.executable, str(ROOT / "keys.py"), "--no-browser", "--port", str(port)],
                                cwd=str(ROOT), stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "KEYS_DATA_DIR": str(box)})
        try:
            if not ui_sandbox.wait_for(port):
                step("the app answers", False)
                return
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                errs: list[str] = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.goto(base + "/")
                page.wait_for_selector(".home__song")
                piano = page.request.get(f"{base}/api/state").json()["midi"]["connected"]
                if piano:       # the letters step aside for a real one; press the button instead
                    page.request.post(f"{base}/api/settings", data={"ui": {"computer_keys": True}})
                    page.reload()
                    page.wait_for_selector(".home__song")
                step("Home offers the songs", page.locator(".home__song").count() == len(starters.STARTERS))
                step("no piano is not an error", not page.locator(".toast--bad").count() or piano)
                page.click(".home__song[data-song='ode-to-joy']")
                want = "[...document.querySelectorAll('#dock .key.is-ghost')].map((k) => +k.dataset.midi)"
                page.wait_for_function(f"{want}.length > 0", timeout=8000)
                step("one click and the song is at its first note, waiting", page.evaluate(want) == [64], str(page.evaluate(want)))
                step("the letters are drawn on the piano, beside the note names",
                     page.locator("#dock .key-cap").count() == len(LETTERS)
                     and page.locator("#dock .key-label").first.is_visible())
                shown = page.evaluate("""[...document.querySelectorAll('#rollbar button')]
                    .filter((b) => b.offsetParent).map((b) => b.textContent)""")
                step("the bar shows a beginner a handful of controls", len(shown) <= 13 and "Set A" not in shown, f"{len(shown)}: {shown}")
                page.click("#roll-more")
                step("...and all of them on request", page.locator("#ghost-loop-a").is_visible())
                page.click("#roll-more")
                if piano:
                    page.click("#ghost-hands [data-hands='R']")

                # One note by mouse, the rest by letter.
                k = page.locator("#dock .key[data-midi='64']").bounding_box()
                page.mouse.move(k["x"] + 5, k["y"] + k["height"] - 20)
                page.mouse.down()
                page.wait_for_function("document.querySelector('#hud-streak').textContent === '1'", timeout=4000)
                page.mouse.up()
                step("a key clicked with the mouse counts", True)
                sid = page.request.get(f"{base}/api/starters").json()["starters"][0]["score_id"]
                tune = [n["midi"] for n in page.request.get(f"{base}/api/scores/{sid}/notes").json()["notes"] if n["staff"] == 1]
                for midi in tune[1:]:
                    page.wait_for_function(f"{want}.includes({midi})", timeout=8000)
                    page.keyboard.press(LETTERS[midi], delay=30)
                    page.wait_for_timeout(30)
                page.wait_for_selector("#ghost-done:not([hidden])", timeout=8000)
                page.wait_for_function("document.querySelectorAll('#ghost-done button').length === 3", timeout=4000)
                said = page.inner_text("#ghost-done")
                step(f"all {len(tune)} notes heard, and the end says so",
                     "100% right" in said and f"{len(tune)} in a row" in said, said.replace("\n", " "))
                step("the next step is one press away", "left hand" in said and "Next: Twinkle Twinkle" in said)

                # Let go of everything when the window goes, mid-note.
                page.keyboard.down("q")
                page.wait_for_function("document.querySelector('#dock .key[data-midi=\"60\"]').classList.contains('is-held')", timeout=4000)
                other = browser.new_page()
                other.goto(base + "/")
                other.wait_for_function("document.querySelector('#dock .key[data-midi=\"60\"]')?.classList.contains('is-held')", timeout=6000)
                page.close()
                other.wait_for_function("!document.querySelector('#dock .key[data-midi=\"60\"]').classList.contains('is-held')", timeout=6000)
                step("a window closed with a key down leaves no note ringing", True)
                step("S is still the songs drawer off the roll", (other.keyboard.press("s"), other.wait_for_selector("#songs:not([hidden])", timeout=4000)) is not None)
                step("no page errors", not errs, "; ".join(errs[:3]))
                browser.close()
        except Exception as exc:  # noqa: BLE001 -- a timeout above is the failure, and says where
            step("finished", False, str(exc).splitlines()[0])
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            shutil.rmtree(box, ignore_errors=True)


if __name__ == "__main__":
    try:
        library_part()
        socket_part()
        browser_part()
    finally:
        shutil.rmtree(DATA, ignore_errors=True)
    print("\nall good" if ok else "\nsomething failed")
    sys.exit(0 if ok else 1)

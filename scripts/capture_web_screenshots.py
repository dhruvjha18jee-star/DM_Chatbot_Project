"""Capture fresh, print-crisp screenshots directly from the live redesigned Vercel web app
(with the new custom app logo) into screenshots/ and refresh pytest/tree terminal renders."""

import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.capture_screenshots import build_tree_text, render_terminal_png

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
SHOTS = ROOT / "screenshots"
URL = "https://dm-chatbot-project.vercel.app/"
PORT = 9237


class CDPClient:
    def __init__(self, ws):
        self.ws = ws
        self.seq = 0
        self.pending = {}
        self.errors = []
        self._reader = asyncio.create_task(self._read_loop())

    async def _read_loop(self):
        try:
            async for raw in self.ws:
                msg = json.loads(raw)
                if "id" in msg:
                    fut = self.pending.pop(msg["id"], None)
                    if fut and not fut.done():
                        if "error" in msg:
                            fut.set_exception(RuntimeError(str(msg["error"])))
                        else:
                            fut.set_result(msg.get("result", {}))
                else:
                    method = msg.get("method", "")
                    params = msg.get("params", {})
                    if method == "Runtime.exceptionThrown":
                        self.errors.append(f"JS Exception: {json.dumps(params)}")
                    elif method == "Log.entryAdded" and params.get("entry", {}).get("level") == "error":
                        self.errors.append(f"Console Error: {params['entry'].get('text')}")
        except asyncio.CancelledError:
            pass
        except Exception:
            pass

    async def send(self, method, params=None):
        self.seq += 1
        cid = self.seq
        fut = asyncio.get_running_loop().create_future()
        self.pending[cid] = fut
        await self.ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        return await asyncio.wait_for(fut, timeout=25)

    async def eval_js(self, expr):
        res = await self.send(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": True},
        )
        if "exceptionDetails" in res:
            raise RuntimeError(f"Eval error: {res['exceptionDetails']}")
        return res.get("result", {}).get("value")

    async def capture_clip(self, filename: str, x: float, y: float, width: float, height: float, scale: float = 1.5):
        res = await self.send(
            "Page.captureScreenshot",
            {
                "format": "png",
                "clip": {"x": x, "y": y, "width": width, "height": height, "scale": scale},
                "captureBeyondViewport": True,
            },
        )
        out = SHOTS / filename
        out.write_bytes(base64.b64decode(res["data"]))
        print(f"  [saved] {filename} ({int(width)}x{int(height)} @{scale}x)")

    async def close(self):
        self._reader.cancel()


def wait_for_cdp(port: int, timeout: int = 15) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2) as r:
                for tab in json.loads(r.read().decode("utf-8")):
                    if tab.get("type") == "page" and "webSocketDebuggerUrl" in tab:
                        return tab["webSocketDebuggerUrl"]
        except Exception:
            time.sleep(0.25)
    raise RuntimeError("CDP did not become ready")


async def capture_live_app():
    SHOTS.mkdir(exist_ok=True)
    user_data = tempfile.mkdtemp(prefix="chrome_dm_shots_")
    proc = subprocess.Popen(
        [
            CHROME_EXE,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--remote-debugging-port={PORT}",
            f"--user-data-dir={user_data}",
            "--window-size=1360,1040",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        ws_url = wait_for_cdp(PORT)
        async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
            cdp = CDPClient(ws)
            await cdp.send("Page.enable")
            await cdp.send("Runtime.enable")
            await cdp.send("Log.enable")
            await cdp.send("Network.enable")
            await cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
            await cdp.send(
                "Emulation.setDeviceMetricsOverride",
                {"width": 1360, "height": 1040, "deviceScaleFactor": 1.5, "mobile": False},
            )

            print(f"Loading live Vercel app: {URL}")
            await cdp.send("Page.navigate", {"url": URL})
            await asyncio.sleep(3.2)

            # Verify new custom app logo loaded cleanly!
            logo_ok = await cdp.eval_js(
                """(() => {
                    const img = document.querySelector('.brand-icon img');
                    return img ? { src: img.getAttribute('src'), complete: img.complete, naturalWidth: img.naturalWidth, naturalHeight: img.naturalHeight } : null;
                })()"""
            )
            print("App logo check:", json.dumps(logo_ok))
            assert logo_ok and logo_ok["complete"] and logo_ok["naturalWidth"] > 100, f"Logo failed to load: {logo_ok}"

            # Helper to measure bounding bottom of Modus Ponens code-box inside Explain Mode so chat screenshots frame cleanly!
            async def capture_chat_case(btn_substring: str, out_filename: str, expected_text: str):
                ok = await cdp.eval_js(
                    f"""(() => {{
                        const b = Array.from(document.querySelectorAll('#chat-sample-row .chip-btn'))
                            .find(x => x.innerText.includes({json.dumps(btn_substring)}));
                        if (!b) return false;
                        b.click();
                        return true;
                    }})()"""
                )
                assert ok, f"Could not find quick button containing {btn_substring!r}"
                await asyncio.sleep(1.3)
                banner = await cdp.eval_js("document.querySelector('#chat-reply-area .banner')?.innerText || ''")
                assert expected_text in banner, f"Expected {expected_text!r} in {banner!r}"

                # Frame cleanly from top of page down through Modus Ponens box (before the long 12-row table)
                # so the screenshot has an ideal readable aspect ratio (~1.35:1) for the printed Word/PDF report!
                bottom_y = await cdp.eval_js(
                    """(() => {
                        const mp = document.querySelector('#explain-content .code-box');
                        if (mp) {
                            const r = mp.getBoundingClientRect();
                            return Math.min(1180, Math.ceil(r.bottom + window.scrollY + 12));
                        }
                        return 1020;
                    })()"""
                )
                await cdp.capture_clip(out_filename, 0, 0, 1360, bottom_y, scale=1.5)

            await capture_chat_case("(R9)", "fig01_web_simple_question.png", "Winning Rule R9")
            await capture_chat_case("(R2)", "fig02_web_specificity_winner.png", "Winning Rule R2")
            await capture_chat_case("(R3)", "fig03a_web_negation_rule.png", "Winning Rule R3")
            await capture_chat_case("(R6)", "fig03b_web_or_rule.png", "Winning Rule R6")
            await capture_chat_case("Fallback", "fig04_web_fallback.png", "Fallback Triggered")

            # Re-select R6 scenario before opening Analyzer so Module 1 & Module 3 highlight an active TRUE R6 match!
            await cdp.eval_js(
                """(() => {
                    const b = Array.from(document.querySelectorAll('#chat-sample-row .chip-btn'))
                        .find(x => x.innerText.includes('(R6)'));
                    if (b) b.click();
                })()"""
            )
            await asyncio.sleep(1.0)

            # Switch to Discrete Maths Analyzer tab
            await cdp.eval_js("document.querySelector('#tab-analyzer-btn').click()")
            await asyncio.sleep(2.4)

            # Ensure R6 is selected for Module 1 truth table
            await cdp.eval_js(
                """(() => {
                    const sel = document.querySelector('#mod-m1 select.rule-select');
                    if (sel && sel.value !== 'R6') {
                        sel.value = 'R6';
                        sel.dispatchEvent(new Event('change'));
                    }
                })()"""
            )
            await asyncio.sleep(1.2)

            # fig05_truth_table_r6.png: Header + Keywords + Module Pills + Module 1 Card 1 (Truth Table R6)
            m1_c1_rect = await cdp.eval_js(
                """(() => {
                    const c1 = document.querySelector('#mod-m1 .card:nth-of-type(1)');
                    const r = c1.getBoundingClientRect();
                    return { bottom: Math.ceil(r.bottom + window.scrollY + 24) };
                })()"""
            )
            await cdp.capture_clip("fig05_truth_table_r6.png", 0, 0, 1360, m1_c1_rect["bottom"], scale=1.5)

            # fig06_equivalence_contradiction_report.png: Module 1 Card 2 (Equivalence, Contradiction, Overlap & Proofs)
            m1_c2_rect = await cdp.eval_js(
                """(() => {
                    const c2 = document.querySelector('#mod-m1 .card:nth-of-type(2)');
                    const r = c2.getBoundingClientRect();
                    return {
                        x: Math.max(0, Math.floor(r.left + window.scrollX - 24)),
                        y: Math.max(0, Math.floor(r.top + window.scrollY - 22)),
                        w: Math.ceil(r.width + 48),
                        h: Math.ceil(r.height + 44),
                    };
                })()"""
            )
            await cdp.capture_clip(
                "fig06_equivalence_contradiction_report.png",
                m1_c2_rect["x"],
                m1_c2_rect["y"],
                m1_c2_rect["w"],
                m1_c2_rect["h"],
                scale=1.5,
            )

            # fig07_coverage_probability_tables.png: Module 3 (Combinatorics, Coverage 122/128, Model Counts & Probabilities)
            await cdp.eval_js("document.querySelector('.mod-pill[data-mod=\"m3\"]').click()")
            await asyncio.sleep(1.2)
            m3_rect = await cdp.eval_js(
                """(() => {
                    const c = document.querySelector('#mod-m3 .card');
                    const r = c.getBoundingClientRect();
                    return {
                        x: 0,
                        y: 0,
                        w: 1360,
                        h: Math.ceil(r.bottom + window.scrollY + 28),
                    };
                })()"""
            )
            await cdp.capture_clip("fig07_coverage_probability_tables.png", 0, 0, 1360, m3_rect["h"], scale=1.5)

            assert len(cdp.errors) == 0, f"Console/JS errors on live site: {cdp.errors}"
            await cdp.close()
            print("All 8 live web UI screenshots captured cleanly with 0 console errors!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(user_data, ignore_errors=True)


def refresh_terminal_renders():
    venv_py = ROOT / ".venv" / "Scripts" / "python.exe"
    proc = subprocess.run(
        [str(venv_py), "-m", "pytest", "-v"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert proc.returncode == 0, f"pytest failed:\n{proc.stdout}\n{proc.stderr}"
    render_terminal_png(
        "pytest -v  (Exhaustive Verification Suite)",
        "pytest -v",
        proc.stdout,
        SHOTS / "fig14_pytest_passing.png",
    )
    render_terminal_png(
        "Workspace Directory Layout — DM_Chatbot_Project",
        "tree /F DM_Chatbot_Project",
        build_tree_text(),
        SHOTS / "fig15_project_folder_structure.png",
    )


if __name__ == "__main__":
    asyncio.run(capture_live_app())
    refresh_terminal_renders()

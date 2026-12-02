"""Generate real matplotlib/networkx diagrams, real Chrome screenshots of Streamlit, and real terminal renders."""

import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import websockets
from PIL import Image, ImageDraw, ImageFont

from chatbot.diagrams import (
    draw_architecture_diagram,
    draw_conversation_graph,
    draw_hasse_diagram,
    draw_parse_tree,
    draw_venn_diagram,
)
from chatbot.engine import load_knowledge_base

SHOTS = ROOT / "screenshots"
SHOTS.mkdir(exist_ok=True)
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"


def render_terminal_png(title: str, command_line: str, text: str, out_path: Path) -> None:
    """Render actual captured terminal text into a crisp dark-theme console PNG using Pillow."""
    font_candidates = [
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\lucon.ttf",
        r"C:\Windows\Fonts\cour.ttf",
    ]
    font_path = next((p for p in font_candidates if Path(p).exists()), None)
    font = ImageFont.truetype(font_path, 16) if font_path else ImageFont.load_default()
    title_font = ImageFont.truetype(font_path, 15) if font_path else ImageFont.load_default()

    lines = [f"PS C:\\...\\DM_Chatbot_Project> {command_line}", ""] + text.rstrip().splitlines()
    # Measure exact canvas size so zero text is clipped.
    tmp = Image.new("RGB", (10, 10))
    draw_tmp = ImageDraw.Draw(tmp)
    max_w = max(draw_tmp.textbbox((0, 0), line, font=font)[2] for line in lines)
    line_h = 23
    pad_x, pad_top, pad_bot = 28, 56, 26
    width = max(920, max_w + 2 * pad_x)
    height = pad_top + len(lines) * line_h + pad_bot

    img = Image.new("RGB", (width, height), color=(18, 22, 31))
    draw = ImageDraw.Draw(img)

    # Window title bar
    draw.rectangle([0, 0, width, 40], fill=(30, 36, 48))
    for i, col in enumerate([(239, 68, 68), (245, 158, 11), (34, 197, 94)]):
        cx = 22 + i * 22
        draw.ellipse([cx - 6, 14, cx + 6, 26], fill=col)
    draw.text((95, 11), title, fill=(203, 213, 225), font=title_font)

    y = pad_top
    for i, line in enumerate(lines):
        if i == 0:
            color = (125, 211, 252)
        elif "PASSED" in line or "passed" in line:
            color = (74, 222, 128)
        elif line.startswith("==="):
            color = (250, 204, 21)
        else:
            color = (226, 232, 240)
        draw.text((pad_x, y), line, fill=color, font=font)
        y += line_h

    img.save(out_path)
    print(f"Saved terminal render: {out_path.name}")


def generate_diagrams() -> None:
    """Save all matplotlib/networkx diagrams generated from live module outputs."""
    kb = load_knowledge_base()
    r6 = next(r for r in kb["rules"] if r["id"] == "R6")
    figs = [
        ("fig08_venn_diagram.png", draw_venn_diagram(kb)),
        ("fig09_hasse_diagram.png", draw_hasse_diagram(kb)),
        ("fig10_parse_tree_r6.png", draw_parse_tree(r6)),
        ("fig11_conversation_graph_bfs.png", draw_conversation_graph(kb)),
        ("fig16_architecture_pipeline.png", draw_architecture_diagram()),
    ]
    for fname, fig in figs:
        out = SHOTS / fname
        fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print(f"Saved diagram: {fname}")


def build_tree_text() -> str:
    """Walk the actual workspace directory to build a clean folder tree excluding .venv and caches."""
    skip = {".venv", "__pycache__", ".pytest_cache", ".git", ".vercel"}
    lines = ["DM_Chatbot_Project/"]

    def walk(directory: Path, prefix: str = "") -> None:
        entries = sorted(
            [p for p in directory.iterdir() if p.name not in skip],
            key=lambda p: (not p.is_dir(), p.name.lower()),
        )
        for idx, entry in enumerate(entries):
            is_last = idx == len(entries) - 1
            connector = "└── " if is_last else "├── "
            suffix = "/" if entry.is_dir() else ""
            lines.append(f"{prefix}{connector}{entry.name}{suffix}")
            if entry.is_dir():
                walk(entry, prefix + ("    " if is_last else "│   "))

    walk(ROOT)
    return "\n".join(lines)


def generate_terminal_captures() -> None:
    """Run real pytest and directory listing, then render the exact captured outputs to PNG."""
    proc = subprocess.run(
        [str(VENV_PY), "-m", "pytest", "-v"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0, f"pytest failed:\n{proc.stdout}\n{proc.stderr}"
    render_terminal_png(
        "Terminal Output (Real pytest Run)",
        r".\.venv\Scripts\pytest -v",
        proc.stdout,
        SHOTS / "fig14_pytest_passing.png",
    )

    tree_txt = build_tree_text()
    render_terminal_png(
        "Project Folder Structure (Real Directory Listing)",
        "tree /F (excluding .venv & caches)",
        tree_txt,
        SHOTS / "fig15_project_folder_structure.png",
    )


def wait_for_http(url: str, timeout: float = 30.0) -> None:
    """Poll a local HTTP URL until it responds with 200 OK."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"Timed out waiting for {url}")


async def cdp_capture_all(pages: list[tuple[str, str, str, int]]) -> None:
    """Connect to headless Chrome via DevTools Protocol and capture fully rendered real screenshots."""
    with urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=5) as resp:
        targets = json.loads(resp.read().decode("utf-8"))
    page_target = next(t for t in targets if t.get("type") == "page")
    ws_url = page_target["webSocketDebuggerUrl"]

    msg_id = 0
    async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
        async def send(method: str, params: dict | None = None) -> dict:
            nonlocal msg_id
            msg_id += 1
            await ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
            while True:
                raw = await ws.recv()
                data = json.loads(raw)
                if data.get("id") == msg_id:
                    return data.get("result", {})

        await send("Page.enable")
        for fname, url, wait_marker, height in pages:
            await send("Emulation.setDeviceMetricsOverride", {
                "width": 1440, "height": height, "deviceScaleFactor": 1.5, "mobile": False,
            })
            await send("Page.navigate", {"url": url})
            # Poll until Streamlit finishes rendering the expected page text (up to 25s for cold start).
            deadline = time.time() + 25.0
            while time.time() < deadline:
                res = await send("Runtime.evaluate", {
                    "expression": "document.body ? document.body.innerText : ''",
                    "returnByValue": True,
                })
                body_text = res.get("result", {}).get("value", "") or ""
                if wait_marker in body_text:
                    break
                await asyncio.sleep(0.5)
            await asyncio.sleep(2.2)
            await send("Runtime.evaluate", {"expression": "window.scrollTo(0, 0);"})
            await asyncio.sleep(0.4)
            shot = await send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            png_bytes = base64.b64decode(shot["data"])
            out = SHOTS / fname
            out.write_bytes(png_bytes)
            print(f"Saved real Streamlit browser screenshot: {fname} ({len(png_bytes) // 1024} KB)")


def capture_streamlit_screenshots() -> None:
    """Start Streamlit + headless Chrome, capture all required web UI screenshots, then cleanly shut down."""
    st_proc = subprocess.Popen(
        [
            str(VENV_PY), "-m", "streamlit", "run", str(ROOT / "chatbot" / "app_web.py"),
            "--server.port", "8511", "--server.headless", "true",
            "--browser.gatherUsageStats", "false",
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    user_data = tempfile.mkdtemp(prefix="chrome_dm_")
    chrome_proc = None
    try:
        wait_for_http("http://127.0.0.1:8511/_stcore/health", timeout=40.0)
        chrome_proc = subprocess.Popen(
            [
                str(CHROME),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                f"--user-data-dir={user_data}",
                "--remote-debugging-port=9222",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wait_for_http("http://127.0.0.1:9222/json/list", timeout=20.0)

        base = "http://127.0.0.1:8511/"
        q_url = lambda params: base + "?" + urllib.parse.urlencode(params)
        pages = [
            ("fig01_web_simple_question.png", q_url({"page": "chat", "q": "How do hostel rooms and mess work?"}), "Winning Rule R9", 1360),
            ("fig02_web_specificity_winner.png", q_url({"page": "chat", "q": "What is the lastdate for tuition dues with scholarship waiver?"}), "Winning Rule R2", 1500),
            ("fig03a_web_negation_rule.png", q_url({"page": "chat", "q": "What is the tuition fee?"}), "Winning Rule R3", 1380),
            ("fig03b_web_or_rule.png", q_url({"page": "chat", "q": "When is the scholarship cutoff date?"}), "Winning Rule R6", 1360),
            ("fig04_web_fallback.png", q_url({"page": "chat", "q": "Where is the campus cafeteria?"}), "Fallback Triggered", 1240),
            ("fig05_truth_table_r6.png", q_url({"page": "analyzer", "mod": "Module 1: Logic & Proofs", "sub": "Truth Table & Normal Forms", "rule": "R6"}), "Contrapositive", 1040),
            ("fig06_equivalence_contradiction_report.png", q_url({"page": "analyzer", "mod": "Module 1: Logic & Proofs", "sub": "Equivalence & Contradiction Report"}), "Mutually Exclusive", 1220),
            ("fig07_coverage_probability_tables.png", q_url({"page": "analyzer", "mod": "Module 3: Combinatorics & Probability"}), "P(R11 | library)", 1580),
        ]
        only = set(sys.argv[1:])
        if only:
            pages = [p for p in pages if p[0] in only]
        asyncio.run(cdp_capture_all(pages))
    finally:
        if chrome_proc is not None:
            chrome_proc.terminate()
            chrome_proc.wait(timeout=10)
        st_proc.terminate()
        st_proc.wait(timeout=10)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--tree-only":
        render_terminal_png(
            "Project Folder Structure (Real Directory Listing)",
            "tree /F (excluding .venv & caches)",
            build_tree_text(),
            SHOTS / "fig15_project_folder_structure.png",
        )
    elif len(sys.argv) > 1:
        capture_streamlit_screenshots()
    else:
        generate_diagrams()
        capture_streamlit_screenshots()
        generate_terminal_captures()
    print("All requested screenshots generated successfully!")

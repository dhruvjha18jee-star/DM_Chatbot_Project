"""Unit and integration tests for the Vercel PEP-3333 WSGI entrypoint (api/index.py)."""

import io
import json

from api.index import app


def _call_wsgi(path: str, query: str = "", method: str = "GET", body: bytes = b""):
    captured = []

    def start_response(status, headers):
        captured.append((status, dict(headers)))

    environ = {
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "REQUEST_METHOD": method,
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
    }
    raw = b"".join(app(environ, start_response))
    return captured[0][0], captured[0][1], raw


def test_wsgi_root_and_health():
    status, headers, raw = _call_wsgi("/")
    assert status == "200 OK"
    assert "text/html" in headers["Content-Type"]
    assert b"Discrete Mathematics Rule-Based FAQ Chatbot" in raw

    status, _, raw = _call_wsgi("/api/health")
    assert status == "200 OK"
    data = json.loads(raw)
    assert data == {"status": "ok", "rules": 12, "keywords": 7}

    # Test Vercel rewrite style (?__route=health)
    status, _, raw = _call_wsgi("/api/index", "__route=health")
    assert status == "200 OK" and json.loads(raw)["status"] == "ok"


def test_wsgi_chat_get_post_and_edge_cases():
    # GET specificity match
    status, _, raw = _call_wsgi("/api/chat", "q=What+is+the+tuition+fee?")
    assert status == "200 OK"
    d = json.loads(raw)
    assert d["winner"] == "R3" and d["reason"] == "specificity"

    # POST JSON match
    payload = json.dumps({"question": "When is the scholarship cutoff date?"}).encode("utf-8")
    status, _, raw = _call_wsgi("/api/chat", method="POST", body=payload)
    assert status == "200 OK"
    assert json.loads(raw)["winner"] == "R6"

    # POST invalid JSON -> 400
    status, _, _ = _call_wsgi("/api/chat", method="POST", body=b"{bad")
    assert status == "400 Bad Request"

    # Empty / punctuation-only -> clean fallback
    status, _, raw = _call_wsgi("/api/chat", "q=???!!!")
    assert status == "200 OK"
    assert json.loads(raw)["winner"] is None


def test_wsgi_analyze_all_modules():
    status, _, raw = _call_wsgi("/api/index", "__route=analyze&rule=R6")
    assert status == "200 OK"
    d = json.loads(raw)
    assert d["selected_rule"]["id"] == "R6"
    assert d["module1"]["equivalent_rules"] == [["R1", "R12"]] or d["module1"]["equivalent_rules"] == [("R1", "R12")]
    assert d["module3"]["coverage"]["covered_enumeration"] == 122
    assert "module5" not in d


def test_six_example_options_truth_tables_and_dynamic_analyzer():
    from urllib.parse import urlencode

    samples = [
        ("How do hostel rooms and mess work?", "R9", ["R9"], "100", "hostel"),
        ("What is the lastdate for tuition dues with scholarship waiver?", "R2", ["R1", "R2", "R4", "R6", "R12"], "111", "scholarship"),
        ("What is the tuition fee?", "R3", ["R3", "R4"], "101", "fee"),
        ("When is the scholarship cutoff date?", "R6", ["R6"], "010", "deadline"),
        ("When is the fee payment deadline?", "R1", ["R1", "R4", "R12"], "111", "fee"),
        ("Where is the campus cafeteria?", None, [], "000", "deadline"),
    ]
    payloads = {}
    for q, exp_winner, exp_fired, exp_region, exp_bfs in samples:
        status, _, raw = _call_wsgi("/api/chat", urlencode({"q": q}))
        assert status == "200 OK"
        chat = json.loads(raw)
        assert chat["winner"] == exp_winner
        assert chat["fired_rules"] == exp_fired

        rule_param = exp_winner or "R6"
        status, _, a_raw = _call_wsgi("/api/analyze", urlencode({"rule": rule_param, "q": q}))
        assert status == "200 OK"
        an = json.loads(a_raw)
        payloads[q] = an
        assert "module5" not in an

        # Verify active query matches exact row in truth table
        cols = an["module1"]["truth_table_cols"]
        matched_rows = [
            row for row in an["module1"]["truth_table_rows"]
            if all(row["assignment"][c] == chat["assignment"][c] for c in cols)
        ]
        assert len(matched_rows) == 1
        expected_truth = exp_winner is not None
        assert matched_rows[0]["result"] is expected_truth

        # Verify Venn diagram, parse tree root eval, and BFS root all match
        assert sum(an["module2"]["venn3"].values()) == 128
        assert an["module2"]["venn_meta"]["active_region"] == exp_region
        assert an["module4"]["parse_tree"]["node_values"]["0"] is expected_truth
        assert an["module4"]["conversation_graph"]["bfs_root"] == exp_bfs

    # Confirm all 4 modules change across different example options (e.g., R9 vs R6)
    p_r9 = payloads["How do hostel rooms and mess work?"]
    p_r6 = payloads["When is the scholarship cutoff date?"]
    for mod in ("module1", "module2", "module3", "module4"):
        assert p_r9[mod] != p_r6[mod], f"{mod} did not update between R9 and R6!"


def test_wsgi_analyze_custom_venn_and_conv_graph_params():
    status, _, raw = _call_wsgi(
        "/api/index",
        "__route=analyze&rule=R9&venn=R9,R2,R11&bfs=library&sp_from=library&sp_to=scholarship",
    )
    assert status == "200 OK"
    d = json.loads(raw)
    assert [r["id"] for r in d["module2"]["venn_meta"]["rules"]] == ["R9", "R2", "R11"]
    assert sum(d["module2"]["venn3"].values()) == 128
    cg = d["module4"]["conversation_graph"]
    assert cg["bfs_root"] == "library"
    assert cg["dynamic_shortest_path"][0] == "library" and cg["dynamic_shortest_path"][-1] == "scholarship"
    assert len(cg["dynamic_shortest_path"]) - 1 == 3

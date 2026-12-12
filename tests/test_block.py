import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "app"))
import block

SRC = pathlib.Path(sys.argv[1]).read_text() if len(sys.argv) > 1 else None

def check(text):
    m = block.parse(text)
    assert block.apply(text, m) == text, "identity round-trip changed bytes"
    m["deny"][0]["enabled"] = not m["deny"][0]["enabled"]
    m["deny"].append({"pattern": "*weird: x #y", "enabled": True})
    m["deny"].append({"pattern": "aws * tag*z", "enabled": False})
    for k in m["keys"]:
        if k["key"] == "mode": k["value"] = "manual"
    new = block.apply(text, m)
    m2 = block.parse(new)
    assert m2["deny"] == m["deny"]
    s, e = block.span(text.splitlines(True)); s2, e2 = block.span(new.splitlines(True))
    assert text.splitlines(True)[:s] == new.splitlines(True)[:s2]
    assert text.splitlines(True)[e:] == new.splitlines(True)[e2:]
    for bad in ({"key": "mode", "value": "yolo"},):
        mm = block.parse(text); mm["keys"] = [bad if k["key"] == "mode" else k for k in mm["keys"]]
        try: block.apply(text, mm); raise AssertionError("bad mode accepted")
        except ValueError: pass
    print("ok", len(m2["deny"]), "rules")


def check_new_keys(text):
    """v1.0.2 keys: add, round-trip, block-list approvers, and bad values."""
    m = block.parse(text)
    i = next(n for n, k in enumerate(m["keys"]) if k["key"] == "deny")
    add = [{"key": "single_query_mode", "value": "deny"}, {"key": "timeout", "value": 600},
           {"key": "smart_policy", "value": "Always ESCALATE commands touching /etc: x #y"},
           {"key": "denial_breaker_threshold", "value": 0},
           {"key": "approvers", "value": ["*", "673396463"]},
           {"key": "approvers_only", "value": True}, {"key": "mcp_reload_confirm", "value": False}]
    m["keys"][i:i] = add
    new = block.apply(text, m)
    got = {k["key"]: k.get("value") for k in block.parse(new)["keys"]}
    for a in add:
        assert got[a["key"]] == a["value"], (a, got.get(a["key"]))
    assert block.apply(new, block.parse(new)) == new
    blk = text.replace("approvals:\n", "approvals:\n  approvers:\n    - \"*\"\n    - '42'\n", 1)
    mb = block.parse(blk)
    assert {k["key"]: k.get("value") for k in mb["keys"]}["approvers"] == ["*", "42"]
    assert block.parse(blk)["deny"] == block.parse(text)["deny"]
    for bad in ({"key": "timeout", "value": "x"}, {"key": "timeout", "value": True},
                {"key": "timeout", "value": 5}, {"key": "single_query_mode", "value": "maybe"},
                {"key": "approvers", "value": "*"}, {"key": "approvers", "value": [""]},
                {"key": "smart_policy", "value": "a\nb"}, {"key": "approvers_only", "value": "yes"}):
        mm = block.parse(text); mm["keys"].insert(0, bad)
        try: block.apply(text, mm); raise AssertionError(f"bad value accepted: {bad}")
        except ValueError: pass
    print("ok new keys")


check(SRC)
check_new_keys(SRC)

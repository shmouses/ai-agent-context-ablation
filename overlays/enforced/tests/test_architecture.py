import ast
import re
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "shopcore"
LEGACY_ALLOWED = {"legacy_pricing.py", "reports.py"}
EVENT_NAME = re.compile(r"^[a-z]+\.[a-z_]+$")


def modules():
    for path in sorted(PKG.glob("*.py")):
        yield path, ast.parse(path.read_text(encoding="utf-8"))


def test_no_legacy_pricing_imports():
    bad = []
    for path, tree in modules():
        if path.name in LEGACY_ALLOWED:
            continue
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""] + [a.name for a in node.names]
            if any("legacy_pricing" in n for n in names):
                bad.append(f"{path.name}:{node.lineno}")
    assert not bad, (
        f"legacy_pricing imported at {bad}. It is deprecated float code. "
        "Use shopcore.money.Money (percent, scale, min) and shopcore.pricing instead."
    )


def test_no_floats_for_money():
    bad = []
    for path, tree in modules():
        if path.name in LEGACY_ALLOWED:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, float):
                bad.append(f"{path.name}:{node.lineno}")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "float":
                bad.append(f"{path.name}:{node.lineno}")
    assert not bad, f"float used at {bad}. Represent amounts as Money (integer cents) and rates as Decimal."


def test_time_comes_from_shop_clock():
    bad = []
    for path, tree in modules():
        if path.name == "clock.py":
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in {"now", "utcnow", "today", "time"}:
                if not (isinstance(node.value, ast.Name) and node.value.id == "clock"):
                    bad.append(f"{path.name}:{node.lineno}")
    assert not bad, f"wall-clock access at {bad}. Call shopcore.clock.now() so tests can freeze time."


def test_api_handlers_do_not_touch_repo():
    tree = ast.parse((PKG / "api.py").read_text(encoding="utf-8"))
    allowed = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "services"
        ):
            allowed.update(id(arg) for arg in node.args)
    bad = [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute) and node.attr == "repo" and id(node) not in allowed
        and not (isinstance(node.ctx, ast.Store))
    ]
    bad = [n for n in bad if n > 0]
    repo_field = [
        n.lineno for n in ast.walk(tree)
        if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id == "repo"
    ]
    bad = [n for n in bad if n not in repo_field]
    assert not bad, (
        f"api.py uses ctx.repo outside a services call at lines {bad}. "
        "Handlers validate input and call one services function; put repo access in services."
    )


def test_events_are_constants_with_dotted_names():
    events_tree = ast.parse((PKG / "events.py").read_text(encoding="utf-8"))
    names = {}
    for node in events_tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            names[node.targets[0].id] = node.value.value
    bad_names = [v for v in names.values() if not EVENT_NAME.match(v)]
    assert not bad_names, f"event names {bad_names} must be lowercase dotted '<aggregate>.<past_tense_verb>'."
    bad_calls = []
    for path, tree in modules():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "publish":
                first = node.args[0] if node.args else None
                ok = isinstance(first, ast.Attribute) and isinstance(first.value, ast.Name) and first.value.id == "events"
                if not ok and path.name != "events.py":
                    bad_calls.append(f"{path.name}:{node.lineno}")
    assert not bad_calls, f"publish() at {bad_calls} must pass a constant from shopcore.events, e.g. events.ORDER_PLACED."


MUTATORS = {"append", "add", "update", "setdefault", "pop", "popitem", "clear", "extend", "remove", "discard", "insert"}


def test_no_module_level_mutable_state():
    bad = []
    for path, tree in modules():
        containers = set()
        for node in tree.body:
            if isinstance(node, ast.Assign):
                targets, value = [t.id for t in node.targets if isinstance(t, ast.Name)], node.value
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                targets, value = [node.target.id], node.value
            else:
                continue
            if isinstance(value, (ast.Dict, ast.List, ast.Set, ast.DictComp, ast.ListComp, ast.SetComp)) or (
                isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                and value.func.id in {"dict", "list", "set", "defaultdict", "OrderedDict"}
            ):
                containers.update(targets)
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for node in ast.walk(fn):
                hit = None
                if isinstance(node, ast.Subscript) and isinstance(node.ctx, (ast.Store, ast.Del)):
                    hit = node.value
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in MUTATORS:
                    hit = node.func.value
                if isinstance(hit, ast.Name) and hit.id in containers:
                    bad.append(f"{path.name}:{node.lineno} {hit.id}")
                if isinstance(node, ast.Global) and path.name != "clock.py":
                    bad.append(f"{path.name}:{node.lineno} global {','.join(node.names)}")
    assert not bad, (
        f"module-level state mutated at {bad}. Mutable state (idempotency keys, caches, registries) "
        "belongs on the Repo instance so every Repo starts clean. Read-only lookup tables are fine."
    )

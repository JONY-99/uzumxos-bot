import ast, re, sys, pathlib
import os; os.chdir(__import__("pathlib").Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from utils.i18n import STR

fmt = __import__("string").Formatter()
def placeholders(s): return {f for _, f, _, _ in fmt.parse(s) if f}

errors = []
# 1) both languages have the same keys and placeholders
assert set(STR["uz"]) == set(STR["ru"]), set(STR["uz"]) ^ set(STR["ru"])
for k in STR["uz"]:
    if placeholders(STR["uz"][k]) != placeholders(STR["ru"][k]):
        errors.append(f"placeholder mismatch uz/ru: {k}")

used = set()
for path in pathlib.Path(".").rglob("*.py"):
    if "utils/i18n.py" in str(path): continue
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call): continue
        fn = node.func.id if isinstance(node.func, ast.Name) else (node.func.attr if isinstance(node.func, ast.Attribute) else None)
        def consts(n):
            if isinstance(n, ast.Constant) and isinstance(n.value, str): return [n.value]
            if isinstance(n, ast.IfExp): return consts(n.body) + consts(n.orelse)
            return []
        keys = []; kws = None
        if fn == "t" and len(node.args) >= 2:
            keys = consts(node.args[1]); kws = {k.arg for k in node.keywords if k.arg}
        elif fn in ("notify_admin", "notify_employee") and len(node.args) >= 3:
            keys = consts(node.args[2]); kws = {k.arg for k in node.keywords if k.arg} - {"markup"}
        elif fn == "notify_btp_admins" and len(node.args) >= 4:
            keys = consts(node.args[3]); kws = {k.arg for k in node.keywords if k.arg} - {"photo", "markup_fn"}
            if any(k.arg is None for k in node.keywords): kws = None   # **dict — tekshirib bo'lmaydi
        elif fn == "variants" and node.args:
            keys = consts(node.args[0]); kws = set()
        for key in keys:
            used.add(key)
            if key not in STR["uz"]:
                errors.append(f"{path}:{node.lineno} missing key {key}"); continue
            if fn == "variants" or kws is None: continue
            need = placeholders(STR["uz"][key])
            if kws != need:
                errors.append(f"{path}:{node.lineno} key {key}: kwargs {sorted(kws)} != placeholders {sorted(need)}")
        continue
        if key is None: continue
        used.add(key)
        if key not in STR["uz"]:
            errors.append(f"{path}:{node.lineno} missing key {key}"); continue
        need = placeholders(STR["uz"][key])
        if fn == "variants": continue
        if kws != need and not (not kws and not need):
            errors.append(f"{path}:{node.lineno} key {key}: kwargs {sorted(kws)} != placeholders {sorted(need)}")

# positional-markup calls: notify_admin(bot, session, "key", markup, **kw) handled; dict-based keys
for k in ["reg_pending","reg_rejected","blocked"]: assert k in STR["uz"]
# dynamic families
EDITABLE = ("work_start","work_end","late_grace","break_norm","break_interval_min")
for fam, vals in {"status_": ["pending","approved","rejected","blocked"], "bstatus_": ["pending","approved","rejected","active","finished","cancelled"],
                  "mode_": ["live","mock","off"], "set_": list(EDITABLE)}.items():
    for v in vals:
        if fam+v not in STR["uz"]: errors.append(f"missing dynamic key {fam+v}")
unused = set(STR["uz"]) - used
print("used keys:", len(used), "| unused:", sorted(unused))
print("\n".join(errors) or "ALL I18N OK")

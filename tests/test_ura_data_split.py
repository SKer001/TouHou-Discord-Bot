"""🌀 裏世界資料：符卡 / 狀態除了主檔，也讀每一代自己的檔案 (data/spells/*.json、data/statuses/*.json)"""
import json, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")
from Database.ura import data

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

REAL_DIR = data.DATA_DIR
real_spells, real_statuses = dict(data.spells()), dict(data.statuses())
# 每一代自己的檔案裡的 id (TH10.5 起)；拿掉之後 = 只有主檔
gen_ids = {}
for name in ("spells", "statuses"):
    gen_ids[name] = set()
    for path in data.split_files(name)[1:]:
        with open(path, encoding="utf-8") as f:
            gen_ids[name] |= {k for k in json.load(f) if not k.startswith("_")}
main_spells = {k: v for k, v in real_spells.items() if k not in gen_ids["spells"]}
main_statuses = {k: v for k, v in real_statuses.items() if k not in gen_ids["statuses"]}

# 真的資料：主檔 + 每一代的檔案合起來沒有重複 (有重複 data.spells() 就會丟錯)
check("real data loads", len(real_spells) > 0 and len(real_statuses) > 0)
for name in ("spells", "statuses"):
    files = data.split_files(name)
    check(f"{name}: main file first", os.path.basename(files[0]) == f"{name}.json")
    check(f"{name}: per-generation files sorted", files[1:] == sorted(files[1:], key=os.path.basename))
    with open(files[0], encoding="utf-8") as f:
        main = {k for k in json.load(f) if not k.startswith("_")}
    check(f"{name}: main ids all loaded", main <= set(real_spells if name == "spells" else real_statuses))

tmp = tempfile.mkdtemp()
def write(rel, obj):
    path = os.path.join(tmp, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)

try:
    shutil.copytree(REAL_DIR, tmp, dirs_exist_ok=True)
    data.DATA_DIR = tmp
    data.reload()
    # 只有主檔 (沒有資料夾) ➔ 跟原本一樣
    shutil.rmtree(os.path.join(tmp, "spells"), ignore_errors=True)
    shutil.rmtree(os.path.join(tmp, "statuses"), ignore_errors=True)
    check("no folder = main file only", data.spells() == main_spells and data.statuses() == main_statuses)

    # 每一代的檔案：照檔名排 (th10 < th105 < th11 < th12 < th123 < th13 < th20)，"_" 開頭的是說明
    data.reload()
    for gen in ("th20", "th11", "th105", "th123", "th13", "th12"):
        write(f"spells/{gen}.json", {"_說明": "x", f"sp_{gen}": {"gen": gen}})
    write("statuses/th11.json", {"_說明": "x", "st_th11": {"name": "測試", "good": True}})
    sp = data.spells()
    extra = [k for k in sp if k.startswith("sp_")]
    check(f"order fixed {extra}", extra == ["sp_th105", "sp_th11", "sp_th12", "sp_th123", "sp_th13", "sp_th20"])
    check("main spells kept, first", list(sp)[:len(main_spells)] == list(main_spells) and "_說明" not in sp)
    check("per-gen status loaded", data.statuses()["st_th11"]["good"] and "_說明" not in data.statuses())
    check("fest statuses still merged", any(v.get("fest") for v in data.statuses().values()))

    # id 重複 ➔ 報錯，寫出兩個檔
    data.reload()
    write("spells/th14.json", {"sp_th11": {"gen": "dup"}})
    try:
        data.spells(); check("duplicate between generations raises", False)
    except ValueError as e:
        check(f"duplicate between generations raises {e}", "sp_th11" in str(e) and "spells/th11.json" in str(e) and "spells/th14.json" in str(e))
    os.remove(os.path.join(tmp, "spells", "th14.json"))
    data.reload()
    first = next(iter(real_spells))
    write("spells/th15.json", {first: {"gen": "dup"}})
    try:
        data.spells(); check("duplicate with main file raises", False)
    except ValueError as e:
        check(f"duplicate with main file raises {e}", first in str(e) and "spells.json" in str(e) and "spells/th15.json" in str(e))
    os.remove(os.path.join(tmp, "spells", "th15.json"))
    data.reload()
    first_st = next(k for k in real_statuses if not real_statuses[k].get("fest"))
    write("statuses/th16.json", {first_st: {"name": "dup"}})
    try:
        data.statuses(); check("duplicate status raises", False)
    except ValueError as e:
        check(f"duplicate status raises {e}", first_st in str(e) and "statuses/th16.json" in str(e))
    os.remove(os.path.join(tmp, "statuses", "th16.json"))
    data.reload()
    write("spells/th17.json", ["not", "a", "dict"])
    try:
        data.spells(); check("non-object file raises", False)
    except ValueError as e:
        check(f"non-object file raises {e}", "spells/th17.json" in str(e))
finally:
    data.DATA_DIR = REAL_DIR
    data.reload()
    shutil.rmtree(tmp, ignore_errors=True)

check("restored", data.spells() == real_spells)
print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

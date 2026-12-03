"""TH09 幽香 (第一位 LR 守護者) 在深區為什麼那麼強 (2026-11-30)：同一隊同一個 seed，換階級 / 拿掉符卡 / 改數字

用法 (在專案根目錄)：python tools/ura_sim/th09/th09_yuuka.py [每格局數，預設 200] [輸出前綴]
輸出 tools/ura_sim/th09/out/<前綴>_out.txt (不要 commit)。全部打到第 10 區。
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th09_sim as S9   # noqa: E402
T = S9.T
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th09_yuuka"
U = T.U
TOP = lambda g: [("shinki", "LR", U), g, ("daiyousei", "SR", U)]
CASES = [   # (名稱, 守護位, 修改)
    ("夢子 SSR (對照)", ("yumeko", "SSR", U), None),
    ("美鈴 SSR (對照)", ("meiling", "SSR", U), None),
    ("幽香 LR", ("yuuka", "LR", U), None),
    ("幽香 LR 整招不放", ("yuuka", "LR", U), {"yuuka": {"b": 999}}),
    ("幽香 LR 拿掉太陽花田 (只嘲諷)", ("yuuka", "LR", U), "drop"),
    ("幽香 UR", ("yuuka", "UR", U), None),
    ("幽香 SSR", ("yuuka", "SSR", U), None),
    ("幽香 LR 減傷 25/30/35 (反擊 0.5/0.6/0.7)", ("yuuka", "LR", U), {"yuuka": {"tiers": [{"v": 0.25}, {"v": 0.3}, {"v": 0.35}]}}),
    ("幽香 LR 太陽花田 1 回合", ("yuuka", "LR", U), "one_turn"),
    ("幽香 LR 基礎 126/15/18 (職業 −10%)", ("yuuka", "LR", U), "base:126,15,18"),
    ("幽香 LR 基礎 132/15/19", ("yuuka", "LR", U), "base:132,15,19"),
    ("幽香 LR 基礎 138/15.5/19", ("yuuka", "LR", U), "base:138,15.5,19"),
]
ONLY = sys.argv[3] if len(sys.argv) > 3 else ""   # 只跑名稱有這幾個字的


def job(args):
    """over 可以是 {"_base": (hp, atk, def)}：子行程裡改幽香的基礎數值 (角色檔不動)"""
    over = args[4]
    if isinstance(over, dict) and "_base" in over:
        sys.path.insert(0, T.ROOT)
        os.chdir(T.ROOT)
        os.environ.setdefault("SHOW_UNRELEASED", "1")
        from Database.ura import data
        hp, atk, df = over["_base"]
        orig = data.characters   # characters() 每次重讀角色檔，所以包一層

        def chars():
            c = orig()
            c["yuuka"]["base"] = {"hp": hp, "atk": atk, "def": df}
            return c
        data.characters = chars
        args = args[:4] + (None,) + args[5:]
    return S9.job(args)


def patch(kind):
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    effs = [dict(e) for e in data.spells()["yuuka"]["effects"]]
    if kind == "drop":
        effs = [e for e in effs if e.get("status") != "sunflower_field"]
    elif kind == "one_turn":
        for e in effs:
            if e.get("status") == "sunflower_field":
                e["turns"] = 1
    return {"yuuka": {"effects": effs}}


if __name__ == "__main__":
    jobs = []
    for name, g, over in CASES:
        if ONLY and ONLY not in name:
            continue
        if isinstance(over, str) and over.startswith("base:"):
            over = {"_base": tuple(float(x) for x in over[5:].split(","))}
        elif isinstance(over, str):
            over = patch(over)
        jobs.append((name, TOP(g), "", False, over, [], 10, 4242))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    lines = [f"神綺LR/{r['name']:<34}/大妖精SR 1.0  平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
             + "  符卡/局 " + "、".join(f"{k} {v}" for k, v in r["casts"].items()) for r in res]
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

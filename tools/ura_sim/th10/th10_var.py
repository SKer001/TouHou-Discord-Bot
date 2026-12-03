"""TH10 風神錄・調數值用的比較 (2026-12-03)：荷取的光學迷彩、雛的基礎數值；同一隊同一個 seed，只換數字

用法 (在專案根目錄)：python tools/ura_sim/th10/th10_var.py [每格局數，預設 200] [輸出前綴]
輸出 tools/ura_sim/th10/out/<前綴>_out.txt (不要 commit)。
修改寫法：{"角色": {"tiers" / "b" / "cd" / "effects": ...}}，或 {"_base": {"角色": (hp, atk, def)}} 改基礎數值 (角色檔不動)。
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th10_sim as S10   # noqa: E402
T = S10.T
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th10_var"


def job(args):
    over = args[4]
    if isinstance(over, dict) and "_base" in over:
        sys.path.insert(0, T.ROOT)
        os.chdir(T.ROOT)
        os.environ.setdefault("SHOW_UNRELEASED", "1")
        from Database.ura import data
        bases = over["_base"]
        orig = data.characters   # characters() 每次重讀角色檔，所以包一層

        def chars():
            c = orig()
            for cid, (hp, atk, df) in bases.items():
                c[cid]["base"] = {"hp": hp, "atk": atk, "def": df}
            return c
        data.characters = chars
        args = args[:4] + ({k: v for k, v in over.items() if k != "_base"} or None,) + args[5:]
    return S10.job(args)


CAMO = lambda c, b=8, cd=6: {"nitori": {"tiers": [{"s": 20, "c": c[0]}, {"s": 30, "c": c[1]}, {"s": 40, "c": c[2]}], "b": b, "cd": cd}}
CASES = [   # (名稱, 隊伍名稱 (th10_sim.TEAMS), 修改)
    ("R 靈夢隊 靈夢UR (對照)", "R 靈夢隊 靈夢UR", None),
    ("R·荷取UR 照設計 (1・1・2 次、8 B / 冷卻 6)", "R·荷取UR", None),
    ("R·荷取UR 整招不放", "R·荷取UR", {"nitori": {"b": 999}}),
    ("R·荷取UR 1・1・1 次", "R·荷取UR", CAMO((1, 1, 1))),
    ("R·荷取UR 1・1・2 次、冷卻 9", "R·荷取UR", CAMO((1, 1, 2), cd=9)),
    ("R·荷取UR 1・1・1 次、冷卻 9", "R·荷取UR", CAMO((1, 1, 1), cd=9)),
    ("A·荷取SR 照設計", "A·荷取SR", None),
    ("A·露易絲SR (對照)", "A·露易絲SR", None),
    ("G·美鈴SR (對照)", "G·美鈴SR", None),
    ("G·夢子SR (對照)", "G·夢子SR", None),
    ("G·雛SR 照設計 132/15.5/21.5", "G·雛SR", None),
    ("G·雛SR 144/15.5/21.5", "G·雛SR", {"_base": {"hina": (144, 15.5, 21.5)}}),
    ("G·雛SR 150/15/22", "G·雛SR", {"_base": {"hina": (150, 15, 22)}}),
    ("G·雛SR 整招不放", "G·雛SR", {"hina": {"b": 999}}),
]

if __name__ == "__main__":
    jobs = []
    for name, team, over in CASES:
        seed = 1000 + list(S10.TEAMS).index(team)   # 同一隊同一個 seed
        jobs.append((name, S10.TEAMS[team], "", False, over, [], 8, seed))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    lines = [f"{r['name']:<40} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
             + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}"
             + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else "") for r in res]
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

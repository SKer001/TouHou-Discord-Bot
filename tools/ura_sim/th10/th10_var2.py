"""TH10 風神錄・第二批比較 (2026-12-03)：荷取各階級放進靈夢隊、守矢合奏拆開 (回血 vs 傷害)、早苗 / 秋穰子低階回血

用法 (在專案根目錄)：python tools/ura_sim/th10/th10_var2.py [每格局數，預設 200] [輸出前綴]
輸出 tools/ura_sim/th10/out/<前綴>_out.txt (不要 commit)。修改寫法同 th10_var.py。
「觸發/局」多了 outside_cast (選門時放了幾次荷取的符卡)、end_sanity / end_wipe (幾局因為常識度歸零 / 全隊倒下結束)。
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th10_sim as S10   # noqa: E402
import th10_var as V   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th10_var2"
M, S, U = S10.M, S10.S, S10.U
RT = S10.RT
CAMO1 = V.CAMO((1, 1, 1))
NO_DMG = {   # 合奏照樣 × 1.2，但神奈子 / 諏訪子的傷害倍率先 ÷ 1.2 ➔ 等於「合奏不放大傷害」
    "kanako": {"tiers": [{"m": 1.2 / 1.2, "b": 3}, {"m": 1.5 / 1.2, "b": 4}, {"m": 1.8 / 1.2, "b": 5}]},
    "suwako": {"tiers": [{"m": 2.5 / 1.2, "p": 0.04}, {"m": 3.0 / 1.2, "p": 0.05}, {"m": 3.5 / 1.2, "p": 0.06}]},
}
LOW = lambda cid, a=None: {cid: {"tiers": [dict({"h": h}, **({"a": x} if a else {})) for h, x in zip((0.2, 0.22, 0.25), a or (0, 0, 0))]}}
CASES = [   # (名稱, 隊伍, 修改, 規則, seed)
    ("R 靈夢隊 靈夢UR (對照)", RT(("reimu", "UR", S)), None, [], 7100),
    ("R·紫UR (對照)", RT(("yukari", "UR", S)), None, [], 7100),
    ("R·小町UR (對照)", RT(("komachi", "UR", S)), None, [], 7100),
    ("R·荷取SR 照設計 (1 次)", RT(("nitori", "SR", S)), None, [], 7100),
    ("R·荷取SSR 照設計 (1 次)", RT(("nitori", "SSR", S)), None, [], 7100),
    ("R·荷取UR 照設計 (2 次)", RT(("nitori", "UR", S)), None, [], 7100),
    ("R·荷取UR 1 次", RT(("nitori", "UR", S)), CAMO1, [], 7100),
    ("R·荷取UR 整招不放", RT(("nitori", "UR", S)), {"nitori": {"b": 999}}, [], 7100),
    ("Y2 守矢 UR×3 0.9 照設計", S10.TEAMS["Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9"], None, [], 7200),
    ("Y2 守矢 合奏不放大傷害", S10.TEAMS["Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9"], NO_DMG, [], 7200),
    ("Y2 守矢 關掉合奏", S10.TEAMS["Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9"], None, ["no_ensemble"], 7200),
    ("Y3 守矢 UR/LR/LR 1.0 照設計", S10.TEAMS["Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0"], None, [], 7300),
    ("Y3 守矢 合奏不放大傷害", S10.TEAMS["Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0"], NO_DMG, [], 7300),
    ("Y3 守矢 關掉合奏", S10.TEAMS["Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0"], None, ["no_ensemble"], 7300),
    ("A·大妖精SR (對照)", S10.TEAMS["A 一般隊 魔理沙SR (大妖精SR)"], None, [], 7400),
    ("A·雪與舞SR (對照)", S10.TEAMS["A·雪與舞SR"], None, [], 7400),
    ("A·早苗SR 照設計 (15%)", S10.TEAMS["A·早苗SR"], None, [], 7400),
    ("A·早苗SR 回血 20/22/25", S10.TEAMS["A·早苗SR"], LOW("sanae", (0.15, 0.2, 0.25)), [], 7400),
    ("A·秋穰子SR 照設計 (20%)", S10.TEAMS["A·秋穰子SR"], None, [], 7400),
    ("A·秋穰子SR 回血 20/22/25", S10.TEAMS["A·秋穰子SR"], LOW("minoriko"), [], 7400),
    ("A·秋穰子SSR 照設計 (25%)", S10.A(("minoriko", "SSR", M)), None, [], 7400),
]

if __name__ == "__main__":
    jobs = [(n, t, "", False, o, r, 8, seed) for n, t, o, r, seed in CASES]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(V.job, jobs))
    lines = [f"{r['name']:<30} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
             + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}"
             + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else "") for r in res]
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

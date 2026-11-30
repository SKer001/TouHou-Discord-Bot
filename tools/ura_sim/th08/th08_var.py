"""TH08 永夜抄・調數值用的比較 (2026-11-30)：用 th08_sim.py 的 job()，同一個 seed 只換數值

用法 (在專案根目錄)：python tools/ura_sim/th08/th08_var.py [每格局數，預設 200] [輸出前綴]
輸出 tools/ura_sim/th08/out/<前綴>_out.txt (不要 commit)。
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th08_sim as T   # noqa: E402  (子行程也要 import 得到 job，所以用一般的 import)
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th08_var"

M, S, U = T.M, T.S, T.U
TEAMS = {
    "A·大妖精SR (對照)": T.TEAMS["A·大妖精SR"],
    "A·雪與舞SR (對照)": T.TEAMS["A·雪與舞SR"],
    "A·永琳SSR": T.TEAMS["A·永琳SSR"],
    "A·永琳UR": T.A(("eirin", "UR", M)),
    "E 頂尖 神綺LR (大妖精SR，對照)": T.TEAMS["E 頂尖 神綺LR"],
    "E·永琳LR (神綺LR/蕾米LR/永琳LR)": [("shinki", "LR", U), ("remilia", "LR", U), ("eirin", "LR", U)],
    "D 強隊 芙蘭UR (大妖精SR，對照)": T.TEAMS["D 強隊 芙蘭UR"],
    "D·永琳UR (芙蘭UR/夢子SSR/永琳UR)": [("flandre", "UR", S), ("yumeko", "SSR", S), ("eirin", "UR", S)],
}
EIRIN = {   # 名稱 ➔ 永琳的修改 (第三輪定案：回血 20 / 25 / 30%、12 B / 冷卻 6)
    "定案 20/25/30 12B/6": None,
    "10B/5": {"eirin": {"b": 10, "cd": 5}},
    "25/30/35": {"eirin": {"tiers": [{"h": 0.25}, {"h": 0.3}, {"h": 0.35}]}},
    "25/30/35 10B/5": {"eirin": {"tiers": [{"h": 0.25}, {"h": 0.3}, {"h": 0.35}], "b": 10, "cd": 5}},
    "25/28/30 (只補低階)": {"eirin": {"tiers": [{"h": 0.25}, {"h": 0.28}, {"h": 0.3}]}},
}
ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else None   # 只跑這幾個方案 (名稱開頭)

if __name__ == "__main__":
    jobs = []
    for i, (n, t) in enumerate(TEAMS.items()):
        for vname, over in EIRIN.items():
            if "對照" in n and over or ONLY and not any(vname.startswith(o) for o in ONLY):
                continue
            jobs.append((f"{n} | {vname}" if "永琳" in n else n, t, "", False, over, [], 8, 5000 + i))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(T.job, jobs))
    lines = [f"{r['name']:<52} " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
             + "  符卡/局 " + "、".join(f"{k} {v}" for k, v in r["casts"].items())
             + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else "") for r in res]
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

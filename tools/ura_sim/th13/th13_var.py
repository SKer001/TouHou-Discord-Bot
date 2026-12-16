"""TH13 補跑 (2026-12-16，玩法 session 子代理)：霍青娥回血太弱，試三個改法 (給使用者選，還沒改資料)

用法 (在專案根目錄)：SIM_WORKERS=3 python tools/ura_sim/th13/th13_var.py [每格局數，預設 200]
結果印在畫面上，另存 tools/ura_sim/th13/out/th13_var_out.json / .txt (不要 commit)。
(第 2 批 2026-12-16 跑 TH13_VAR=v3，第 3 批 TH13_VAR=v2n,v3n)
每格跟 th13_sim.py 照常那一格同一個 seed (同一隊、同一串亂數)，只差青娥的符卡：
  v1 = B 點 / 冷卻改成跟大妖精一樣 6 / 3，回血照設計〔20・25・30%〕
  v2 = B 點 / 冷卻 6 / 3，回血改成跟大妖精一樣〔30・35・40%〕
  v3 = B 點 / 冷卻 6 / 3，回血〔25・30・35%〕(v1、v2 中間)
  v2n / v3n = v2 / v3 再關掉合奏 (只跑 🧟 合奏隊，看合奏在青娥變強後值多少)
殭屍化、合奏照舊。只跑某幾個：TH13_VAR=v3 (逗號分隔)，輸出檔名變成 th13_var_v3_out.*
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th13_sim as S   # noqa: E402

VARS = {
    "v1 青娥 6B/冷卻3": {"seiga": {"b": 6, "cd": 3}},
    "v2 青娥 6B/冷卻3 回血30/35/40%": {"seiga": {"b": 6, "cd": 3, "tiers": [{"h": 0.3}, {"h": 0.35}, {"h": 0.4}]}},
    "v3 青娥 6B/冷卻3 回血25/30/35%": {"seiga": {"b": 6, "cd": 3, "tiers": [{"h": 0.25}, {"h": 0.3}, {"h": 0.35}]}},
}
ONLY = [x for x in os.environ.get("TH13_VAR", "").split(",") if x]
CELLS = ["A·青娥SR", "DS·青娥UR", "J2 邪仙 芙蘭UR/芳香UR/青娥UR 0.9"]
J2 = "J2 邪仙 芙蘭UR/芳香UR/青娥UR 0.9"
RULE_VARS = {   # 名稱: (用哪個改法, 規則開關, 隊伍)
    "v2n 青娥 6B/冷卻3 回血30/35/40% 關掉合奏": ("v2", ["no_ensemble"], [J2]),
    "v3n 青娥 6B/冷卻3 回血25/30/35% 關掉合奏": ("v3", ["no_ensemble"], [J2]),
}


def all_jobs():
    names = list(S.TEAMS)
    jobs = []
    for vname, over in VARS.items():
        if ONLY and vname.split()[0] not in ONLY:
            continue
        for n in CELLS:
            jobs.append((f"{n} | {vname}", S.TEAMS[n], "", False, over, [], 8, 1000 + names.index(n)))
    for vname, (base, rules_on, cells) in RULE_VARS.items():
        if ONLY and vname.split()[0] not in ONLY:
            continue
        over = next(v for k, v in VARS.items() if k.split()[0] == base)
        for n in cells:
            jobs.append((f"{n} | {vname}", S.TEAMS[n], "", False, over, list(rules_on), 8, 1000 + names.index(n)))
    return jobs


if __name__ == "__main__":
    jobs = all_jobs()
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 3), max_tasks_per_child=1) as ex:
        res = list(ex.map(S.job, jobs))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    prefix = "th13_var" + ("_" + "_".join(ONLY) if ONLY else "")
    with open(os.path.join(HERE, "out", f"{prefix}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = [f"{r['name']:<52} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
             + f"  錢中位 {r['pocket_med'] // 1000}K 平均 {r['pocket_mean'] // 1000}K  符卡/局 "
             + "、".join(f"{k} {v}" for k, v in r["casts"].items())
             + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else "") for r in res]
    open(os.path.join(HERE, "out", f"{prefix}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

"""TH19 補跑 (2026-12-16)：自動玩家放日狹美的方式 + 同職業「整招不放」的對照 (用 th19_sim.py 的隊伍、同一個 seed)

用法 (在專案根目錄)：python tools/ura_sim/th19/th19_var.py [每格局數，預設 200]
結果印在畫面上，另存 tools/ura_sim/th19/out/th19_var_out.json / .txt (不要 commit)。
- smart_hisami：日狹美只在「有 BOSS / 精英 / 寶箱怪、而且血最多那隻 (自動玩家選的目標) 還沒有 👣 無處可逃」時放
  (自動玩家原本是 2 隻以上或有強敵就放，同一隻一直重放，無處可逃整場有效、不會變多 ➔ 只剩常識度，B 點被吃掉)。
- 「整招不放」對照：梅露蘭、愛麗絲 (增益輔助)、米斯蒂婭 (弱化嚮導)、美鈴 (守護者)，看同職業不放符卡是不是也比較好 (自動玩家的問題)。
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th19_sim as base   # noqa: E402

T = base.T
STRONG = ("boss", "elite", "mimic")


def job(args):
    """th19_sim.job 加上 smart_hisami 規則"""
    if "smart_hisami" in args[5]:
        sys.path.insert(0, T.ROOT)
        os.chdir(T.ROOT)
        os.environ.setdefault("SHOW_UNRELEASED", "1")
        from Database.ura import combat, status
        orig = combat.spell_ready

        def ready(run, u, in_battle=True):
            why = orig(run, u, in_battle)
            if why is None and u.get("cid") == "hisami" and in_battle and run.get("battle"):
                foes = combat.living(run["battle"]["foes"])
                if not any(f["kind"] in STRONG for f in foes):
                    return "只在有強敵時放"
                if foes and status.has(max(foes, key=lambda f: f["hp"]), "no_escape"):
                    return "目標已經無處可逃"
            return why
        combat.spell_ready = ready
    return base.job(args)


def build_jobs():
    idx = {n: i for i, n in enumerate(base.TEAMS)}
    seed = lambda n: 1000 + idx[n]   # 跟 th19_sim.py 照常那一格同一個 seed
    jobs = []
    for n in ("H 殘無UR/日狹美UR/大妖精SR 0.9", "H3 殘無SSR/日狹美SR/美鈴SR 0.65", "R·日狹美UR", "A·日狹美SR", "A·日狹美UR"):
        jobs.append((n, base.TEAMS[n], "", False, None, ["smart_hisami"], 8, seed(n)))
    for n in ("H 殘無UR/日狹美UR/大妖精SR 0.9", "H3 殘無SSR/日狹美SR/美鈴SR 0.65"):
        jobs.append((n, base.TEAMS[n], "", False, None, ["smart_hisami", "no_ensemble"], 8, seed(n)))
    for n, cid in (("A·梅露蘭SR", "merlin"), ("A·愛麗絲SR", "alice"), ("A·米斯蒂婭SR", "mystia"), ("G·美鈴SR", "meiling")):
        jobs.append((f"{n} | {cid} 整招不放", base.TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed(n)))
    return jobs


if __name__ == "__main__":
    t0 = time.time()
    jobs = build_jobs()
    print(f"{len(jobs)} 組 × {T.N} 局", flush=True)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    res = []
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 2), max_tasks_per_child=1) as ex:
        for r in ex.map(job, jobs):
            res.append(r)
            print(base.fmt(r), flush=True)
    print(f"用了 {round((time.time() - t0) / 60, 1)} 分鐘", flush=True)
    with open(os.path.join(HERE, "out", "th19_var_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    open(os.path.join(HERE, "out", "th19_var_out.txt"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(base.fmt(r) for r in res) + f"\n# 每格 {T.N} 局，用了 {round((time.time() - t0) / 60, 1)} 分鐘\n")

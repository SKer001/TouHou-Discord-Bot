"""TH18 補跑 (2026-12-16，玩法 session 子代理)：th18_sim.py 跑完後，寫數值表時缺的幾格

用法 (在專案根目錄)：SIM_WORKERS=3 python tools/ura_sim/th18/th18_var.py [每格局數，預設 200]
結果另存 tools/ura_sim/th18/out/th18_var_out.json / .txt (不會蓋掉 th18_sim_out.*；不要 commit)。
跟 th18_sim.py 同一套 (job / line / TEAMS)；比較用的格子跟 th18_sim.py 照常那一格同一個 seed (1000 + 隊伍順序)。
  - 🧭 高嶺 強隊補師位：照常放 (常識度 ≤ 600) 但拿掉寶箱羅盤 (th18_sim.py 只有「一冷卻好就放」的拿掉版)
  - 🛡️ UR / SSR 守護者對照：慧音UR (G、DG 兩隊)、美鈴SSR (G 隊)
  - 🐱 三花一有機會就放 (mike_always：符卡種類當成探索，自動玩家只要放得出來就放)，賽錢 × 1.3 / × 1.0 各一格
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th18_sim as S   # noqa: E402

PREFIX = "th18_var"


def job(args):
    """mike_always：讀好資料之後把三花的符卡種類改成探索 (自動玩家看到有 money_mult 的探索招就放)"""
    rules_on = args[5]
    if "mike_always" not in rules_on:
        return S.job(args)
    try:
        S._preflight()
        from Database.ura import data
        data.spells()["mike"] = {**data.spells()["mike"], "kind": "explore"}
        return S._job(args)
    except Exception as e:
        import traceback
        return {"name": args[0], "error": f"{type(e).__name__}: {e}\n" + traceback.format_exc()}


def build_jobs():
    S._preflight()
    idx = {n: i for i, n in enumerate(S.TEAMS)}
    G, DG = S.G, S.DG
    M, U_ = S.M, S.S
    jobs = []
    n = "DS·高嶺SSR (芙蘭UR/夢子SSR/高嶺SSR)"
    jobs.append((f"{n} | 拿掉 takane 的 compass", S.TEAMS[n], "", False, S.without("takane", "compass"), [], 8, 1000 + idx[n]))
    for i, (name, team) in enumerate((("G·慧音UR", G(("keine", "UR", M))),
                                      ("DG·慧音UR (芙蘭UR/慧音UR/大妖精SR)", DG(("keine", "UR", U_))),
                                      ("G·美鈴SSR", G(("meiling", "SSR", M))))):
        jobs.append((name, team, "", False, None, [], 8, 5000 + i))
    from Database.ura import data
    money1 = {"mike": {"effects": [{**e, "value": 1.0} if e["do"] == "money_mult" else e for e in data.spells()["mike"]["effects"]]}}
    for n in ("G·三花SR", "DG·三花SSR (芙蘭UR/三花SSR/大妖精SR)"):
        seed = 1000 + idx[n]
        jobs.append((f"{n} | 三花一有機會就放", S.TEAMS[n], "", False, None, ["mike_always"], 8, seed))
        jobs.append((f"{n} | 三花一有機會就放、賽錢 × 1.0", S.TEAMS[n], "", False, money1, ["mike_always"], 8, seed))
    return jobs


if __name__ == "__main__":
    jobs = build_jobs()
    workers = int(os.environ.get("SIM_WORKERS") or 3)
    print(f"{len(jobs)} 格，每格 {S.T.N} 局，{workers} 個行程", flush=True)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    partial = os.path.join(HERE, "out", f"{PREFIX}_partial.jsonl")
    open(partial, "w", encoding="utf-8").close()
    t0 = time.time()
    res = [None] * len(jobs)
    with ProcessPoolExecutor(max_workers=workers, max_tasks_per_child=1) as ex:
        futs = {ex.submit(job, j): i for i, j in enumerate(jobs)}
        for done, f in enumerate(as_completed(futs), 1):
            i = futs[f]
            try:
                r = f.result()
            except Exception as e:
                r = {"name": jobs[i][0], "error": f"{type(e).__name__}: {e}"}
            res[i] = r
            with open(partial, "a", encoding="utf-8", newline="\n") as fp:
                fp.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"[{done}/{len(jobs)} {time.time() - t0:.0f}s] {S.line(r)}", flush=True)
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = [S.line(r) for r in res]
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"\n==== 全部 ({time.time() - t0:.0f}s) ====")
    print("\n".join(lines))

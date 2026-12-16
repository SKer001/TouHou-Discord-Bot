"""TH17 補跑 (2026-12-16，玩法 session 子代理)：🐔 久侘歌的提燈一局多帶回多少錢 (錢的平均也記下來)

用法 (在專案根目錄)：SIM_WORKERS=3 python tools/ura_sim/th17/th17_var.py [每格局數，預設 200]
結果印在畫面上，另存 tools/ura_sim/th17/out/th17_var_out.json / .txt (不要 commit)。
每格跟 th17_sim.py 照常那一格同一個 seed (同一隊、同一串亂數)，只差下面寫的地方：
  R·久侘歌UR 照常       = 重跑一次 (主模擬只存錢的中位數，這次多記平均)
  R·久侘歌UR 拿掉提燈   = 符卡只回常識度，不給 🏮 提燈 (沒有斥候效果 ➔ 沒有隱藏寶箱門、看不穿門)
                          ⚠️ 自動玩家「沒有斥候效果就放」➔ 拿掉提燈後每次冷卻好就放，放得比照常多、B 點被吃掉更多 (跟照常比會多算)
  R·久侘歌UR 整招不放   = 久侘歌完全不放符卡 (B 點 999)：「提燈 + 常識度 + 花掉的 B 點」整個的價值，比錢用這一格
  R 靈夢隊 靈夢UR 照常  = 嚮導 UR 的對照 (同上，多記平均)；R·荷取UR 照常 同上
  A·久侘歌SR 照常 / 拿掉提燈 = SR (提燈 2 關) 在沒補師的 A 隊 (魔理沙SR / 美鈴SR / 久侘歌SR)
「隱藏寶箱門」= 一局產生幾扇 🔍 隱藏寶箱門 (有斥候效果時第 1～8 關 rules.HIDDEN_CHEST_CHANCE)。
只跑某幾個：TH17_VAR=名字裡的字 (逗號分隔)，輸出檔名變成 th17_var_<字>_out.*
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import th17_sim as X   # noqa: E402

POCKETS = []
HIDDEN = [0]


def patch_player(s, rules_on):
    """th17_sim 的自動玩家補丁 + 記每局帶回的錢"""
    X_patch(s, rules_on)
    orig_play = s.play

    def play(*a, **k):
        r = orig_play(*a, **k)
        POCKETS.append(r["pocket"])
        return r
    s.play = play


X_patch = X.patch_player


def job(args):
    """X.job 加上：每局的錢 (平均)、隱藏寶箱門幾扇"""
    X.patch_player = patch_player
    from Database.ura import run as R
    orig_gen = R.gen_doors

    def gen_doors(run, floor, rng):
        doors = orig_gen(run, floor, rng)
        HIDDEN[0] += sum(1 for d in doors if d.get("hidden"))
        return doors
    R.gen_doors = gen_doors
    res = X.job(args)
    n = len(POCKETS)
    res["pocket_mean"] = round(sum(POCKETS) / n) if n else 0
    res["ev"]["hidden_chest"] = round(HIDDEN[0] / n, 2) if n else 0
    return res


def all_jobs():
    names = list(X.TEAMS)
    seed = lambda n: 1000 + names.index(n)   # noqa: E731
    k, r, n, a = "R·久侘歌UR", "R 靈夢隊 靈夢UR", "R·荷取UR", "A·久侘歌SR"
    return [
        (f"{k} | 照常", X.TEAMS[k], "", False, None, [], 8, seed(k)),
        (f"{k} | 拿掉提燈", X.TEAMS[k], "", False, X.without("kutaka", "lantern"), [], 8, seed(k)),
        (f"{k} | 整招不放", X.TEAMS[k], "", False, {"kutaka": {"b": 999}}, [], 8, seed(k)),
        (f"{r} | 照常", X.TEAMS[r], "", False, None, [], 8, seed(r)),
        (f"{n} | 照常", X.TEAMS[n], "", False, None, [], 8, seed(n)),
        (f"{a} | 照常", X.TEAMS[a], "", False, None, [], 8, seed(a)),
        (f"{a} | 拿掉提燈", X.TEAMS[a], "", False, X.without("kutaka", "lantern"), [], 8, seed(a)),
        (f"{a} | 整招不放", X.TEAMS[a], "", False, {"kutaka": {"b": 999}}, [], 8, seed(a)),
    ]


if __name__ == "__main__":
    only = [x for x in os.environ.get("TH17_VAR", "").split(",") if x]
    jobs = [j for j in all_jobs() if not only or any(k in j[0] for k in only)]
    print(f"{len(jobs)} 格 × {X.T.N} 局", flush=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 3), max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    prefix = "th17_var" + ("_" + "_".join(only) if only else "")
    with open(os.path.join(HERE, "out", f"{prefix}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        lines.append(f"{r['name']:<28} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  錢中位 {r['pocket_med']:,}  錢平均 {r['pocket_mean']:,}  符卡/局 全部 {r['casts_total']}："
                     + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, "out", f"{prefix}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

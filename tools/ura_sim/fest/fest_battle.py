"""🎪 活動戰鬥難度比較 (2026-12-07；2026-12-17 加永夜異變)：同一隊、滿血、同一區，打一場活動戰鬥 (小怪 / 精英 / 活動 BOSS)，比各活動的勝率和剩下的血

用法 (在專案根目錄)：python tools/ura_sim/fest/fest_battle.py [每格場數，預設 400]
自動玩家照 tools/ura_sim/spells.py 的 battle_turn (會放符卡、用道具)；戰鬥在 🎪 房間裡打，環境效果照活動。
小怪 = 隨機 2 隻；精英 = 精英 + 1 隻小怪；活動 BOSS = 單獨 (HP ×6、ATK ×1.5、DEF ×1.4，當成 BOSS 戰)。
"""
import importlib.util
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 400


def job(args):
    label, team, fest, zone, kind, seed = args
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    from Database.ura import combat, data, run as R
    f = data.fests()[fest]
    rng = random.Random(seed)
    wins, hp_left, rounds = 0, [], []
    for _ in range(N):
        chars = data.characters()
        cards = [({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
                 for i, (cid, r, c) in enumerate(team)]
        run = R.new_run(str(rng.random()), cards, dict(s.BAGS["一般"]), 0, rng, live_fests=[fest])
        run["floor"] = (zone - 1) * 10 + 5
        run["room"] = {"type": kind, "fest": fest}
        if kind == "battle":
            foes, fkind, boss = [rng.choice(f["normals"]) for _ in range(2)], "normal", False
        elif kind == "elite":
            foes, fkind, boss = [f["elite"], rng.choice(f["normals"])], "elite", False
        else:
            foes, fkind, boss = [f["boss"]], "elite", True
        combat.start(run, fkind, foes, rng, fest_boss=boss)
        guard = 0
        while run["phase"] == "battle" and guard < 500:
            guard += 1
            r0 = run["battle"]["round"]
            s.battle_turn(run, rng)
        won = run.get("result") != "failed" and guard < 500
        wins += won
        alive_hp = sum(max(0, m["hp"]) for m in run["party"])
        hp_left.append(alive_hp / sum(combat.max_hp(m) for m in run["party"]) if won else 0)
    return {"label": label, "fest": fest, "zone": zone, "kind": kind, "win": wins / N, "hp": statistics.mean(hp_left)}


M, S = 0.65, 0.9
A = [("marisa", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)]
D = [("flandre", "UR", S), ("yumeko", "SSR", S), ("daiyousei", "SR", S)]
AS = [("marisa", "SR", M), ("koakuma", "SR", M), ("daiyousei", "SR", M)]   # 🔍 有斥候 (小惡魔) 的一般隊：永夜的打空斥候不受影響
KINDS = {"battle": "小怪", "elite": "精英", "boss": "活動 BOSS"}
FESTS = {"th06_scarlet_mist": "紅霧", "th07_spring_snow": "春雪", "th08_endless_night": "永夜"}

if __name__ == "__main__":
    jobs = []
    for team_name, team, zones in (("一般隊 SR 0.65", A, (1, 3, 5)), ("斥候隊 SR 0.65", AS, (3, 5)), ("強隊 UR 0.9", D, (5, 7))):
        for zone in zones:
            for kind in KINDS:
                for fest in FESTS:
                    jobs.append((team_name, team, fest, zone, kind, 100 * zone + len(kind)))   # 各活動同一個 seed
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    by = {}
    for r in res:
        by.setdefault((r["label"], r["zone"], r["kind"]), {})[r["fest"]] = r
    for (label, zone, kind), d in by.items():
        print(f"{label} 第 {zone} 區 {KINDS[kind]:<6}：" + " ／ ".join(f"{FESTS[f]} 勝 {d[f]['win']:.0%}・剩血 {d[f]['hp']:.0%}" for f in FESTS))

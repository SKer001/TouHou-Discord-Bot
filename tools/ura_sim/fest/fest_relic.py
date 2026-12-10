"""🎪 活動法具值多少 (2026-12-07，春雪異變)：同一場活動戰鬥，裝 / 不裝法具比勝率和剩下的血

用法 (在專案根目錄)：python tools/ura_sim/fest/fest_relic.py [每格場數，預設 300]
- 自動玩家照 tools/ura_sim/spells.py 的 battle_turn；另外 BOSS 戰每回合一開始對 BOSS 用御札 (紫的隙間)，用到次數沒了。
- 被動法具 (春度的加護 / 吸血鬼的契約) 直接裝在指定的隊友身上。
"""
import importlib.util
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300


def job(args):
    label, team, fest, zone, kind, relics, seed = args
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    from Database.ura import combat, data, run as R
    f = data.fests()[fest]
    rng = random.Random(seed)
    wins, hp_left = 0, []
    for _ in range(N):
        chars = data.characters()
        cards = [({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
                 for i, (cid, r, c) in enumerate(team)]
        run = R.new_run(str(rng.random()), cards, dict(s.BAGS["一般"]), 0, rng, live_fests=[fest])
        run["floor"] = (zone - 1) * 10 + 5
        run["room"] = {"type": kind, "fest": fest}
        for idx, rid, tier, left in relics:   # left = 御札次數 (None = 照法具資料)
            rd = data.relics()[rid]
            rel = {"rid": rid, "tier": tier}
            if rd["type"] == "ofuda":
                rel["left"] = left if left is not None else rd["uses"][tier]
            R._equip(run["party"][idx], rel)
            if left is not None:
                rel["left"] = left
        if kind == "battle":
            foes, fkind, boss = [rng.choice(f["normals"]) for _ in range(2)], "normal", False
        else:
            foes, fkind, boss = [f["boss"]], "elite", True
        combat.start(run, fkind, foes, rng, fest_boss=boss)
        guard = 0
        while run["phase"] == "battle" and guard < 500:
            guard += 1
            b = run["battle"]
            if boss and not b["ofuda_used"]:
                for m in combat.living(run["party"]):
                    rel = m.get("relic")
                    if rel and data.relics()[rel["rid"]]["type"] == "ofuda" and rel.get("left", 0) > 0:
                        tgt = combat.living(b["foes"])
                        if tgt and not combat.use_ofuda(run, m["uid"], tgt[0]["uid"], rng):
                            break
            s.battle_turn(run, rng)
        won = run.get("result") != "failed" and guard < 500
        wins += won
        hp_left.append(sum(max(0, m["hp"]) for m in run["party"]) / sum(combat.max_hp(m) for m in run["party"]) if won else 0)
    return {"label": label, "win": wins / N, "hp": statistics.mean(hp_left)}


M, S = 0.65, 0.9
A = [("marisa", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)]
D = [("flandre", "UR", S), ("yumeko", "SSR", S), ("daiyousei", "SR", S)]
GAP, GRACE, VAMP = "fest_yukari_gap_relic", "fest_spring_grace_relic", "fest_vampire_pact"
SETUPS = {   # 名稱 ➔ [(隊友位置, 法具, 等級 0/1/2, 御札次數)]
    "不裝": [],
    "紫的隙間 1 次": [(1, GAP, 0, 1)],
    "紫的隙間 3 次": [(1, GAP, 2, 3)],
    "紫的隙間 4 次 (嚮導 +1)": [(1, GAP, 2, 4)],
    "春度的加護 20% (守護者)": [(1, GRACE, 2, None)],
    "吸血鬼的契約 25% (攻擊手)": [(0, VAMP, 2, None)],
}

if __name__ == "__main__":
    jobs = []
    for team_name, team, zone, kind in (("強隊 UR 0.9", D, 5, "boss"), ("強隊 UR 0.9", D, 7, "boss"),
                                        ("一般隊 SR 0.65", A, 3, "boss"), ("一般隊 SR 0.65", A, 5, "battle")):
        for sname, setup in SETUPS.items():
            if kind == "battle" and "隙間" in sname:
                continue
            jobs.append((f"{team_name} 第 {zone} 區 {'活動 BOSS' if kind == 'boss' else '小怪'}｜{sname}", team,
                         "th07_spring_snow", zone, kind, setup, 500 + zone))
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    for r in res:
        print(f"{r['label']}：勝 {r['win']:.0%}・剩血 {r['hp']:.0%}")

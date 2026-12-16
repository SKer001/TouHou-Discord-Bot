"""🦉 我方被夜盲 + 永夜打空疊起來的最糟情況 (2026-12-17，永夜異變)：人少的隊伍打 2～3 隻同一種妖精，比三個活動

用法 (在專案根目錄)：python tools/ura_sim/fest/fest_blind.py [每格場數，預設 400]
- 永夜環境：我方普攻、單體招 10% 打空 (🔍 斥候不受影響)；螢火蟲群的螢光亂舞打中再夜盲 20% 2 回合 (冷卻 3) ➔ 最多 30% 打空，
  加上螢火蟲本身閃避 15% (斥候活著減半)。
- 對照：紅霧妖精 (紅霧環境每回合 −2% HP；惡作劇 ATK −15%)、冬之妖精 (春雪 ATK −10%；雪球凍住 1 回合)，三種妖精同數值。
- 記勝率、剩血、平均幾回合、我方單體攻擊打空的比例 (只算 🦉 打空，不算 💨 閃避)。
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
    label, team, fest, foe, count, zone, seed = args
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    from Database.ura import combat, data, run as R
    cnt = {"try": 0, "miss": 0}
    orig_deal, orig_log = combat.deal, combat._log

    def deal(run, attacker, target, mult, rng, **kw):
        if kw.get("single") and attacker is not None and attacker.get("side") == combat.ALLY and target.get("alive"):
            cnt["try"] += 1
        return orig_deal(run, attacker, target, mult, rng, **kw)

    def log(run, text):
        if "看不清楚，打空了" in text and any(text.startswith(f"🦉 {m['name']} ") for m in run["party"]):
            cnt["miss"] += 1
        return orig_log(run, text)
    combat.deal, combat._log = deal, log
    rng = random.Random(seed)
    wins, hp_left, rounds = 0, [], []
    for _ in range(N):
        chars = data.characters()
        cards = [({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
                 for i, (cid, r, c) in enumerate(team)]
        run = R.new_run(str(rng.random()), cards, dict(s.BAGS["一般"]), 0, rng, live_fests=[fest])
        run["floor"] = (zone - 1) * 10 + 5
        run["room"] = {"type": "battle", "fest": fest}
        combat.start(run, "normal", [foe] * count, rng)
        guard = 0
        rounds_now = 0
        while run["phase"] == "battle" and guard < 500:
            guard += 1
            rounds_now = run["battle"]["round"]
            s.battle_turn(run, rng)
        won = run.get("result") != "failed" and guard < 500
        wins += won
        hp_left.append(sum(max(0, m["hp"]) for m in run["party"]) / sum(combat.max_hp(m) for m in run["party"]) if won else 0)
        rounds.append(rounds_now)
    return {"label": label, "win": wins / N, "hp": statistics.mean(hp_left), "rounds": statistics.mean(rounds),
            "miss": cnt["miss"] / cnt["try"] if cnt["try"] else 0}


M = 0.65
TEAMS = {"1 人 (魔理沙 SR)": [("marisa", "SR", M)],
         "1 人 斥候 (小惡魔 SR)": [("koakuma", "SR", M)],
         "2 人 (魔理沙 SR / 大妖精 SR)": [("marisa", "SR", M), ("daiyousei", "SR", M)],
         "3 人 一般隊": [("marisa", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
         "3 人 有斥候 (魔理沙 / 小惡魔 / 大妖精)": [("marisa", "SR", M), ("koakuma", "SR", M), ("daiyousei", "SR", M)]}
FOES = (("th06_scarlet_mist", "scarlet_fairy", "紅霧妖精"), ("th07_spring_snow", "winter_fairy", "冬之妖精"),
        ("th08_endless_night", "night_firefly_swarm", "螢火蟲群"))

if __name__ == "__main__":
    jobs = []
    for tname, team in TEAMS.items():
        for zone in (1, 3, 5):
            for count in (2, 3):
                for fest, foe, fname in FOES:
                    jobs.append((f"{tname} 第 {zone} 區 {fname} ×{count}", team, fest, foe, count, zone, 70 * zone + count))
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    for r in res:
        print(f"{r['label']}：勝 {r['win']:.0%}・剩血 {r['hp']:.0%}・{r['rounds']:.1f} 回合・我方單體攻擊打空 {r['miss']:.0%}")

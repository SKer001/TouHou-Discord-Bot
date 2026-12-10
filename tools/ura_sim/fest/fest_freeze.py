"""❄️ 我方被凍住的最糟情況 (2026-12-07，春雪異變)：人少的隊伍打 2～3 隻冬之妖精，跟紅霧妖精比

用法 (在專案根目錄)：python tools/ura_sim/fest/fest_freeze.py [每格場數，預設 400]
冬之妖精的雪球會凍住一位 1 回合 (冷卻 3)；還沒動的人全被凍住 ➔ 我方這回合整個跳過 (那回合也不能用道具、御札、逃跑)。
紅霧妖精同數值，招式是 ATK −15% (不會凍住)。記勝率、剩血、平均幾回合、一場被整回合跳過幾次。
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
    skipped = {"n": 0}
    orig_log = combat._log

    def log(run, text):
        if "全隊都動不了" in text:
            skipped["n"] += 1
        return orig_log(run, text)
    combat._log = log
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
        while run["phase"] == "battle" and guard < 500:
            guard += 1
            rounds_now = run["battle"]["round"]
            s.battle_turn(run, rng)
        won = run.get("result") != "failed"
        wins += won
        hp_left.append(sum(max(0, m["hp"]) for m in run["party"]) / sum(combat.max_hp(m) for m in run["party"]) if won else 0)
        rounds.append(rounds_now)
    return {"label": label, "win": wins / N, "hp": statistics.mean(hp_left), "rounds": statistics.mean(rounds), "skip": skipped["n"] / N}


M = 0.65
TEAMS = {"1 人 (魔理沙 SR)": [("marisa", "SR", M)], "2 人 (魔理沙 SR / 大妖精 SR)": [("marisa", "SR", M), ("daiyousei", "SR", M)],
         "3 人 一般隊": [("marisa", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)]}

if __name__ == "__main__":
    jobs = []
    for tname, team in TEAMS.items():
        for zone in (1, 3, 5):
            for count in (2, 3):
                for fest, foe, fname in (("th06_scarlet_mist", "scarlet_fairy", "紅霧妖精"), ("th07_spring_snow", "winter_fairy", "冬之妖精")):
                    jobs.append((f"{tname} 第 {zone} 區 {fname} ×{count}", team, fest, foe, count, zone, 70 * zone + count))
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    for r in res:
        print(f"{r['label']}：勝 {r['win']:.0%}・剩血 {r['hp']:.0%}・{r['rounds']:.1f} 回合・整回合跳過 {r['skip']:.2f} 次")

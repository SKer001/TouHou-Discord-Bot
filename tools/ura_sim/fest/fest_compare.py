"""🎪 全部活動一起比 (2026-12-22，花映塚～獸王園的 11 個活動)：戰鬥難度、活動法具值多少，直接讀活動檔，新增活動不用改這支

用法 (在專案根目錄)：
  python tools/ura_sim/fest/fest_compare.py battle [每格場數，預設 300] [只跑 id 有這幾個字的活動，逗號分隔] [boss = 只跑 BOSS]
  python tools/ura_sim/fest/fest_compare.py relic  [每格場數，預設 200] [同上]
自動玩家、敵人組合跟 fest_battle.py 一樣 (小怪 = 隨機 2 隻；精英 = 精英 + 1 隻小怪；活動 BOSS 單獨)。
relic：每個活動的兩件法具各裝一個 (最高階)，在紅霧 / 春雪 / 永夜 / 自己的活動裡打，比沒裝時多剩多少血；
對照組用現有的法具 (紫的隙間、吸血鬼的契約、春度的加護、永遠之術、赤眼催眠)。
"""
import importlib.util
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, ROOT)
MODE = sys.argv[1] if len(sys.argv) > 1 else "battle"
N = int(sys.argv[2]) if len(sys.argv) > 2 else (300 if MODE == "battle" else 200)
ONLY = [x for x in (sys.argv[3] if len(sys.argv) > 3 else "").split(",") if x]

M, S = 0.65, 0.9
TEAMS = {   # 位置 0 = 攻擊手、1 = 守護者 (斥候隊是斥候、嚮導隊是嚮導)、2 = 輔助
    "一般隊": [("marisa", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
    "斥候隊": [("marisa", "SR", M), ("koakuma", "SR", M), ("daiyousei", "SR", M)],
    "強隊": [("flandre", "UR", S), ("yumeko", "SSR", S), ("daiyousei", "SR", S)],
}
GRID = [("一般隊", 1), ("一般隊", 3), ("一般隊", 5), ("斥候隊", 3), ("斥候隊", 5), ("強隊", 5), ("強隊", 7)]
KINDS = {"battle": "小怪", "elite": "精英", "boss": "BOSS"}
if len(sys.argv) > 4 and MODE == "battle":   # 第 4 個參數 boss = 只跑活動 BOSS 的三格 (調平衡用，快很多)
    KINDS, GRID = {"boss": "BOSS"}, [("一般隊", 5), ("強隊", 5), ("強隊", 7)]
RELIC_FIGHTS = [("強隊", 5, "boss"), ("強隊", 7, "boss"), ("一般隊", 3, "boss"), ("一般隊", 5, "elite")]
OLD_RELICS = ["fest_vampire_pact", "fest_maid_watch", "fest_spring_grace_relic", "fest_yukari_gap_relic", "fest_eternity_relic", "fest_mind_shaker_relic"]


def job(args):
    team, fest, zone, kind, relic, seed = args
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    from Database.ura import combat, data, run as R, status
    f = data.fests()[fest]
    rng = random.Random(seed)
    wins, hp_left = 0, []
    for _ in range(N):
        chars = data.characters()
        cards = [({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
                 for i, (cid, r, c) in enumerate(TEAMS[team])]
        run = R.new_run(str(rng.random()), cards, dict(s.BAGS["一般"]), 0, rng, live_fests=[fest])
        run["floor"] = (zone - 1) * 10 + 5
        run["room"] = {"type": kind, "fest": fest}
        if relic:
            rd = data.relics()[relic]
            rel = {"rid": relic, "tier": 2}
            if rd["type"] == "ofuda":
                rel["left"] = rd["uses"][2]
            slot = {"atk": 0, "guard": 1, "sup": 2}.get(rd.get("class"), 1)   # 裝在合的職業身上；沒有斥候 / 嚮導就給守護者
            R._equip(run["party"][slot], rel)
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
            b = run["battle"]
            if relic and not b["ofuda_used"]:
                for m in combat.living(run["party"]):
                    rel = m.get("relic")
                    if not rel or data.relics()[rel["rid"]]["type"] != "ofuda" or rel.get("left", 0) <= 0:
                        continue
                    act = data.relics()[rel["rid"]]["active"]
                    sid = act.get("status")
                    if sid and act.get("target") == "allies" and any(status.has(u, sid) for u in combat.living(run["party"])):
                        continue   # 效果還在就不重複用
                    tgt = [t for t in sorted(combat.living(b["foes"]), key=lambda x: -combat.eff_atk(x, b))
                           if not (sid and act.get("target") == "enemy_one" and status.has(t, sid))]
                    if tgt and not combat.use_ofuda(run, m["uid"], tgt[0]["uid"], rng):
                        break
            s.battle_turn(run, rng)
        won = run.get("result") != "failed" and guard < 500
        wins += won
        hp_left.append(sum(max(0, m["hp"]) for m in run["party"]) / sum(combat.max_hp(m) for m in run["party"]) if won else 0)
    return (team, fest, zone, kind, relic), wins / N, statistics.mean(hp_left)


def main():
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    os.chdir(ROOT)
    from Database.ura import data
    from Database.events import load_events
    names = {k: v["name"].replace("異變", "") for k, v in load_events().items()}
    fests = [f for f in sorted(data.fests()) if not ONLY or any(o in f for o in ONLY)]
    cell = lambda r: f"{r[1]:.0%}・{r[2]:.0%}"
    if MODE == "battle":
        jobs = [(t, f, z, k, None, 100 * z + len(k)) for f in fests for t, z in GRID for k in KINDS]   # 各活動同一個 seed
        with ProcessPoolExecutor(max_workers=10) as ex:
            res = {r[0]: r for r in ex.map(job, jobs)}
        for k in KINDS:
            print(f"\n【{KINDS[k]}】勝率・剩血")
            print("| 活動 | " + " | ".join(f"{t}{z}區" for t, z in GRID) + " |\n|" + "---|" * (len(GRID) + 1))
            for f in fests:
                print(f"| {names.get(f, f)} | " + " | ".join(cell(res[(t, f, z, k, None)]) for t, z in GRID) + " |")
    else:
        rel = [r for r in data.relics() if any(r in (data.fests()[f].get("relics") or {}) for f in fests)]
        home = {r: f for f in data.fests() for r in (data.fests()[f].get("relics") or {})}
        base = sorted(data.fests())[:3]
        plan = {}
        for r in dict.fromkeys(OLD_RELICS + rel):
            if r in home:
                plan[r] = list(dict.fromkeys(base + [home[r]]))
        jobs = [(t, f, z, k, r, 500 + z) for r, fs in plan.items() for f in fs for t, z, k in RELIC_FIGHTS]
        jobs += [(t, f, z, k, None, 500 + z) for f in sorted({f for fs in plan.values() for f in fs}) for t, z, k in RELIC_FIGHTS]
        with ProcessPoolExecutor(max_workers=10) as ex:
            res = {r[0]: r for r in ex.map(job, jobs)}
        print("| 法具 | " + " | ".join(f"{t}{z}區{KINDS[k]}" for t, z, k in RELIC_FIGHTS) + " | 平均多剩血 |\n|" + "---|" * (len(RELIC_FIGHTS) + 2))
        for r, fs in plan.items():
            cols, alld = [], []
            for t, z, k in RELIC_FIGHTS:
                dw = statistics.mean(res[(t, f, z, k, r)][1] - res[(t, f, z, k, None)][1] for f in fs)
                dh = statistics.mean(res[(t, f, z, k, r)][2] - res[(t, f, z, k, None)][2] for f in fs)
                cols.append(f"勝 {dw:+.0%}・血 {dh:+.0%}")
                alld.append(dh)
            print(f"| {data.relics()[r]['name']} ({names.get(home[r], home[r])}) | " + " | ".join(cols) + f" | {statistics.mean(alld):+.1%} |")


if __name__ == "__main__":
    main()

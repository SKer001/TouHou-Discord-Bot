"""🎪 活動關卡模擬 (2026-12-07 春雪異變建檔用；2026-12-17 加永夜異變)：活動進行中出發，一局能做多少裏世界活動任務、活動關卡跟紅霧異變比強度

用法 (在專案根目錄)：python tools/ura_sim/fest/fest_sim.py [每格局數，預設 300] [輸出前綴] [只跑名稱有這幾個字的 / all]
  all = 每個活動檔各跑兩種玩法，印成一張表 (2026-12-22；直接讀 Events/，新增活動不用改)
輸出 tools/ura_sim/fest/out/<前綴>_out.txt / .json (不要 commit)。
- 自動玩家跟 tools/ura_sim/spells.py 一樣 (選門、放符卡、用道具)，另外：
  - 撤離：打完第 EVAC 區的 BOSS 就撤離 (一般玩家不會一直往下打)；全滅 / 常識度歸零就是失敗。
  - 刷活動：有 🎪 門就先走 (想做活動任務的玩家)；不刷的話照原本的選門順序。
- 每局記：打倒的活動小怪 / 精英 / 活動 BOSS、遇到活動 BOSS 幾次、撤離時帶出幾個活動寶物、有沒有成功撤離。
- 14 天做不做得完：把每局的結果隨機抽 N 局加起來 (N = 一天幾局 × 14)，看每個任務做完的機率。
"""
import importlib.util
import json
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "fest_sim"


def job(args):
    name, team, bag_name, fest, evac_zone, prefer_fest, seed = args[:7]
    keep_fest = len(args) > 7 and args[7]   # 背包滿了也要撿活動寶物 (丟素材 / 道具 / 一般寶物換)
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    from Database.ura import combat, data, rules, run as R
    f = data.fests()[fest]
    normals, elite, boss = set(f["normals"]), f["elite"], f["boss"]
    fest_treasures = {t[0] for lst in f.get("treasures", {}).values() for t in lst}
    boss_seen = {"n": 0}
    orig_start = combat.start

    def start(run, kind, foe_ids, rng, fest_boss=False):
        if fest_boss:
            boss_seen["n"] += 1
        return orig_start(run, kind, foe_ids, rng, fest_boss=fest_boss)
    combat.start = start
    dropped = {"n": 0}   # 掉了幾個活動寶物 (背包滿了自動玩家不會丟東西換，所以「帶出」會偏少；這個當上限)
    orig_stash = R.stash

    def stash(run, loot):
        dropped["n"] += sum(1 for t in loot.get("treasures", []) if (t if isinstance(t, str) else t.get("id")) in fest_treasures)
        return orig_stash(run, loot)
    R.stash = stash
    orig_pick = s.pick_door

    def pick_door(run):
        if prefer_fest:
            for i, d in enumerate(run["doors"]):
                if d.get("fest") and d["type"] != "boss":
                    return i
        return orig_pick(run)

    def grab_fest(run):
        """待撿的活動寶物：先丟素材，再丟道具，最後丟一般寶物，騰出位置撿起來 (真人想做任務會這樣做)"""
        for i in range(len(run["pending"]) - 1, -1, -1):
            p = run["pending"][i]
            if p["kind"] != "treasures" or (p["key"] if isinstance(p["key"], str) else p["key"].get("id")) not in fest_treasures:
                continue
            for _ in range(20):
                if R.take_pending(run, i) is None:
                    break
                bag = run["bag"]
                if bag["materials"]:
                    R.discard(run, "materials", next(iter(bag["materials"])))
                elif bag["items"]:
                    R.discard(run, "items", next(iter(bag["items"])))
                else:
                    js = [j for j, t in enumerate(bag["treasures"]) if (t if isinstance(t, str) else t.get("id")) not in fest_treasures]
                    if not js:
                        break
                    R.discard(run, "treasures", js[0])

    def play(rng):
        chars = data.characters()
        cards = [({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
                 for i, (cid, r, c) in enumerate(team)]
        run = R.new_run(str(rng.random()), cards, dict(s.BAGS[bag_name]), 0, rng, live_fests=[fest])
        guard = 0
        while run["phase"] != "ended" and guard < 20000:
            guard += 1
            ph = run["phase"]
            if keep_fest and run["pending"]:
                grab_fest(run)
            s.equip_relics(run)
            if ph == "doors":
                s.use_sanity_items(run, rng)
                s.use_outside(run, rng)
                R.choose_door(run, pick_door(run), rng)
            elif ph == "battle":
                s.battle_turn(run, rng)
            elif ph == "chest":
                room = run["room"]
                if not room.get("opened") and (not room.get("locked") or run["bag"]["items"].get("chest_key")):
                    R.open_chest(run, rng)
                if run["phase"] == "chest":
                    R.leave_room(run, rng)
            elif ph == "event":
                pend = run["room"].get("pending_choice")
                if pend:   # 🎪 交易 (藍的帳本 / 小惡魔) 錢夠就買；其他特殊事件照 spells.py 不做
                    buy = data.events().get(pend, {}).get("effect", {}).get("do") == "buy_fest_treasure"
                    R.event_choice(run, buy, rng)
                R.leave_room(run, rng)
            elif ph in ("trap", "merchant"):
                R.leave_room(run, rng)
            elif ph == "boss_clear":
                if run["boss_cleared"] >= evac_zone:
                    R.evacuate(run)
                else:
                    R.continue_after_boss(run, rng)
        return run

    rng = random.Random(seed)
    rows = []
    for _ in range(N):
        boss_seen["n"] = dropped["n"] = 0
        r = play(rng)
        kills = r.get("kills", {})
        ok = r["result"] == "evacuated"
        tre = sum(1 for t in r["bag"]["treasures"] if (t if isinstance(t, str) else t.get("id")) in fest_treasures) if ok else 0
        rows.append({"normal": sum(kills.get(e, 0) for e in normals), "elite": kills.get(elite, 0), "boss": kills.get(boss, 0),
                     "boss_seen": boss_seen["n"], "treasure": tre, "treasure_drop": dropped["n"] if ok else 0, "evac": int(ok), "zone": r["boss_cleared"], "floor": r["floor"]})
    return {"name": name, "fest": fest, "evac_zone": evac_zone, "prefer_fest": prefer_fest, "rows": rows}


QUESTS = {"normal": 15, "elite": 3, "boss": 1, "treasure": 3, "treasure_drop": 3, "evac": 3}
QNAME = {"normal": "小怪 15", "elite": "精英 3", "boss": "活動 BOSS 1", "treasure": "活動寶物 3", "treasure_drop": "(上限：背包夠放) 寶物 3", "evac": "撤離 3"}


def finish_rate(rows, runs, k, trials=4000, seed=7):
    rng = random.Random(seed)
    got = 0
    for _ in range(trials):
        tot = sum(rng.choice(rows)[k] for _ in range(runs))
        got += tot >= QUESTS[k]
    return got / trials


def all_rate(rows, runs, trials=4000, seed=7, skip="treasure_drop"):
    """5 個任務全做完的機率；skip="treasure" = 當作會留位置撿活動寶物 (照掉落數算)"""
    rng = random.Random(seed)
    got = 0
    for _ in range(trials):
        picks = [rng.choice(rows) for _ in range(runs)]
        got += all(sum(p[k] for p in picks) >= QUESTS[k] for k in QUESTS if k != skip)
    return got / trials


def print_table(res):
    """all 模式：一個活動一行，兩種玩法並排 (7 局 = 活動一輪 7 天、一天 1 局)"""
    cell = {}
    for r in res:
        ev, how = r["name"].split("｜")
        m = {k: statistics.mean(x[k] for x in r["rows"]) for k in ("normal", "elite", "boss", "evac")}
        cell.setdefault(ev, []).append(f"{m['evac']:.0%} | {m['normal']:.1f} / {m['elite']:.1f} / {m['boss']:.2f} | {all_rate(r['rows'], 7, skip='treasure'):.0%} | {all_rate(r['rows'], 14, skip='treasure'):.0%}")
    out = ["| 活動 | 一般隊 (打完第 3 區撤離) 撤離成功 | 一局打倒 小怪 / 精英 / BOSS | 7 局做完 5 個裏世界任務 | 14 局 | 強隊 (打完第 5 區撤離) 撤離成功 | 小怪 / 精英 / BOSS | 7 局 | 14 局 |", "|" + "---|" * 9]
    print("\n".join(out + [f"| {ev} | " + " | ".join(c) + " |" for ev, c in cell.items()]))


M, S = 0.65, 0.9
A = [("marisa", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)]
D = [("flandre", "UR", S), ("yumeko", "SSR", S), ("daiyousei", "SR", S)]
CASES = [   # (名稱, 隊伍, 背包, 活動, 打完第幾區撤離, 有 🎪 門先走)
    ("一般隊 一般背包 第3區撤離", A, "一般", "th07_spring_snow", 3, False),
    ("一般隊 一般背包 第3區撤離 刷活動", A, "一般", "th07_spring_snow", 3, True),
    ("一般隊 一般背包 第5區撤離 刷活動", A, "一般", "th07_spring_snow", 5, True),
    ("強隊 重裝 第5區撤離 刷活動", D, "重裝", "th07_spring_snow", 5, True),
    ("紅霧 一般隊 一般背包 第3區撤離", A, "一般", "th06_scarlet_mist", 3, False),
    ("紅霧 一般隊 一般背包 第3區撤離 刷活動", A, "一般", "th06_scarlet_mist", 3, True),
    ("紅霧 一般隊 一般背包 第5區撤離 刷活動", A, "一般", "th06_scarlet_mist", 5, True),
    ("紅霧 強隊 重裝 第5區撤離 刷活動", D, "重裝", "th06_scarlet_mist", 5, True),
    ("永夜 一般隊 一般背包 第3區撤離", A, "一般", "th08_endless_night", 3, False),
    ("永夜 一般隊 一般背包 第3區撤離 刷活動", A, "一般", "th08_endless_night", 3, True),
    ("永夜 一般隊 一般背包 第5區撤離 刷活動", A, "一般", "th08_endless_night", 5, True),
    ("永夜 強隊 重裝 第5區撤離 刷活動", D, "重裝", "th08_endless_night", 5, True),
]
KEEP = [   # 背包滿了也撿活動寶物 (驗證「帶出寶物」偏少是不是背包的關係)
    ("一般隊 一般背包 第3區撤離 刷活動 留寶物", A, "一般", "th07_spring_snow", 3, True),
    ("一般隊 一般背包 第5區撤離 刷活動 留寶物", A, "一般", "th07_spring_snow", 5, True),
    ("強隊 重裝 第5區撤離 刷活動 留寶物", D, "重裝", "th07_spring_snow", 5, True),
    ("紅霧 一般隊 一般背包 第3區撤離 刷活動 留寶物", A, "一般", "th06_scarlet_mist", 3, True),
    ("紅霧 一般隊 一般背包 第5區撤離 刷活動 留寶物", A, "一般", "th06_scarlet_mist", 5, True),
    ("紅霧 強隊 重裝 第5區撤離 刷活動 留寶物", D, "重裝", "th06_scarlet_mist", 5, True),
    ("永夜 一般隊 一般背包 第3區撤離 刷活動 留寶物", A, "一般", "th08_endless_night", 3, True),
    ("永夜 一般隊 一般背包 第5區撤離 刷活動 留寶物", A, "一般", "th08_endless_night", 5, True),
    ("永夜 強隊 重裝 第5區撤離 刷活動 留寶物", D, "重裝", "th08_endless_night", 5, True),
]

ONLY = sys.argv[3] if len(sys.argv) > 3 else ""   # 只跑名稱有這幾個字的

if ONLY == "all":
    CASES, KEEP, ONLY = [], [], ""
    for fn in sorted(os.listdir(os.path.join(ROOT, "Events"))):
        if fn.endswith(".json"):
            ev = json.load(open(os.path.join(ROOT, "Events", fn), encoding="utf-8"))
            CASES += [(f"{ev['name']}｜一般隊 第3區撤離", A, "一般", ev["id"], 3, True), (f"{ev['name']}｜強隊 第5區撤離", D, "重裝", ev["id"], 5, True)]
    TABLE = True
else:
    TABLE = False

if __name__ == "__main__":
    jobs = [(n, t, b, f, z, p, 9000 + (i % 4)) for i, (n, t, b, f, z, p) in enumerate(CASES) if not ONLY or ONLY in n]
    jobs += [(n, t, b, f, z, p, 9001 + i % 3, True) for i, (n, t, b, f, z, p) in enumerate(KEEP) if not ONLY or ONLY in n]   # 春雪 / 紅霧 / 永夜同一組 seed
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS", 8)), max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    json.dump(res, open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if TABLE:
        print_table(res)
        sys.exit()
    lines = []
    for r in res:
        rows = r["rows"]
        avg = {k: statistics.mean(x[k] for x in rows) for k in ("normal", "elite", "boss", "boss_seen", "treasure", "treasure_drop", "evac")}
        win = avg["boss"] / avg["boss_seen"] if avg["boss_seen"] else 0
        lines.append(f"{r['name']}：一局平均 小怪 {avg['normal']:.2f}、精英 {avg['elite']:.2f}、活動 BOSS 遇到 {avg['boss_seen']:.2f} / 打倒 {avg['boss']:.2f}"
                     f" (勝率 {win:.0%})、帶出寶物 {avg['treasure']:.2f} (掉了 {avg['treasure_drop']:.2f})、撤離 {avg['evac']:.0%}、平均打完第 {statistics.mean(x['zone'] for x in rows):.1f} 區")
        for runs in (7, 14, 28):
            lines.append(f"    {runs} 局內做完：" + "、".join(f"{QNAME[k]} {finish_rate(rows, runs, k):.0%}" for k in QUESTS)
                         + f"｜5 個全做完 {all_rate(rows, runs):.0%}")
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

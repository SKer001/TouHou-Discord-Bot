"""🎪 活動法具值多少 (2026-12-07 春雪異變；2026-12-17 加永夜異變)：同一場活動戰鬥，裝 / 不裝法具比勝率和剩下的血

用法 (在專案根目錄)：python tools/ura_sim/fest/fest_relic.py [每格場數，預設 300] [活動 th07 / th08，預設 th08]
- 自動玩家照 tools/ura_sim/spells.py 的 battle_turn；另外每回合一開始用御札 (用到次數沒了)：
  BOSS 戰對 BOSS 用；多隻敵人的戰鬥對 ATK 最高的那隻用 (🎯 赤眼催眠 2026-12-17 改成「幻覺」：身上還有幻覺的敵人不重複用)。
  2026-12-07 春雪那次只在 BOSS 戰用御札。
- 被動法具 (春度的加護 / 吸血鬼的契約 / 永遠之術) 直接裝在指定的隊友身上。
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
    label, team, fest, zone, kind, relics, seed, multi_ofuda, patch = args
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    from Database.ura import combat, data, run as R, status
    for sid, mods in (patch or {}).items():   # 只改這個行程裡的資料 (data 有快取)
        data.statuses()[sid]["mods"].update(mods)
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
        elif kind == "elite":
            foes, fkind, boss = [f["elite"], rng.choice(f["normals"])], "elite", False
        else:
            foes, fkind, boss = [f["boss"]], "elite", True
        combat.start(run, fkind, foes, rng, fest_boss=boss)
        guard = 0
        while run["phase"] == "battle" and guard < 500:
            guard += 1
            b = run["battle"]
            if (boss or multi_ofuda) and not b["ofuda_used"]:
                for m in combat.living(run["party"]):
                    rel = m.get("relic")
                    if rel and data.relics()[rel["rid"]]["type"] == "ofuda" and rel.get("left", 0) > 0:
                        tgt = sorted(combat.living(b["foes"]), key=lambda x: -combat.eff_atk(x, b))
                        sid = data.relics()[rel["rid"]]["active"].get("status")
                        if sid == "wave_confusion" and not boss and len(tgt) < 2:
                            continue
                        if sid == "fest_red_eyes":   # 🎯 幻覺還在的敵人不重複用
                            tgt = [t for t in tgt if not status.has(t, sid)]
                        if not tgt:
                            continue
                        if not combat.use_ofuda(run, m["uid"], tgt[0]["uid"], rng):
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
ETER, EYE = "fest_eternity_relic", "fest_mind_shaker_relic"
SETUPS = {   # 名稱 ➔ [(隊友位置, 法具, 等級 0/1/2, 御札次數)]；位置 0 = 攻擊手 (魔理沙 / 芙蘭)、1 = 守護者 (美鈴 / 夢子)、2 = 輔助 (大妖精)
    "th07": {
        "不裝": [],
        "紫的隙間 1 次": [(1, GAP, 0, 1)],
        "紫的隙間 3 次": [(1, GAP, 2, 3)],
        "紫的隙間 4 次 (嚮導 +1)": [(1, GAP, 2, 4)],
        "春度的加護 20% (守護者)": [(1, GRACE, 2, None)],
        "吸血鬼的契約 25% (攻擊手)": [(0, VAMP, 2, None)],
    },
    "th08": {
        "不裝": [],
        "赤眼催眠 1 次": [(1, EYE, 0, 1)],
        "赤眼催眠 3 次": [(1, EYE, 2, 3)],
        "赤眼催眠 4 次 (斥候 +1)": [(1, EYE, 2, 4)],
        "赤眼催眠 3 次 (打空降到 40%)": [(1, EYE, 2, 3)],
        "永遠之術 20% (攻擊手)": [(0, ETER, 2, None)],
        "永遠之術 25% (守護者 +5%)": [(1, ETER, 2, None)],
        "永遠之術 全隊 3 個 (20 / 25 / 20%)": [(0, ETER, 2, None), (1, ETER, 2, None), (2, ETER, 2, None)],
        "紫的隙間 3 次 (春雪)": [(1, GAP, 2, 3)],
        "吸血鬼的契約 25% (紅霧，攻擊手)": [(0, VAMP, 2, None)],
    },
}
PATCHES = {"赤眼催眠 3 次 (打空降到 40%)": {"fest_red_eyes": {"miss_pct": 0.4}}}   # 名稱 ➔ {狀態 id: {mods 欄位: 值}}，只改這個模擬
FEST = {"th07": "th07_spring_snow", "th08": "th08_endless_night"}
WHICH = sys.argv[2] if len(sys.argv) > 2 else "th08"

if __name__ == "__main__":
    jobs = []
    fights = [("強隊 UR 0.9", D, 5, "boss"), ("強隊 UR 0.9", D, 7, "boss"), ("一般隊 SR 0.65", A, 3, "boss"), ("一般隊 SR 0.65", A, 5, "battle")]
    if WHICH == "th08":
        fights += [("一般隊 SR 0.65", A, 5, "elite"), ("強隊 UR 0.9", D, 7, "elite")]
    names = {"boss": "活動 BOSS", "battle": "小怪", "elite": "精英"}
    for team_name, team, zone, kind in fights:
        for sname, setup in SETUPS[WHICH].items():
            if WHICH == "th07" and kind == "battle" and "隙間" in sname:
                continue
            jobs.append((f"{team_name} 第 {zone} 區 {names[kind]}｜{sname}", team, FEST[WHICH], zone, kind, setup, 500 + zone,
                         WHICH == "th08", PATCHES.get(sname)))
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    for r in res:
        print(f"{r['label']}：勝 {r['win']:.0%}・剩血 {r['hp']:.0%}")

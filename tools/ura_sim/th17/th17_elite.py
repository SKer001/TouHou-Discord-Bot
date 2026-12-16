"""TH17：只打精英戰的小模擬 (潤美的石之嬰兒、八千慧的失去鬥志對精英值多少；2026-12-10)

用法 (在專案根目錄)：python tools/ura_sim/th17/th17_elite.py [每格場數，預設 300]
每格：魔理沙 SR / 美鈴 SR / X (完整度 0.65)，滿血、不帶道具，直接開一場精英戰 (精英 + 0～2 隻小弟，主題隨機)，
第 1～5 區各打 N 場 ➔ 贏的機率、剩下的 HP 比例 (全隊合計)、打幾回合、敵人「動不了」幾次。
自動玩家同 th17_sim.py (潤美只丟非 BOSS)。單一行程。
"""
import copy
import importlib.util
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300

from Database.ura import combat, data, rules, run as R   # noqa: E402
spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
sys.argv = sys.argv[:1] + ["1"]   # th08_sim 讀 argv[1] 當局數 (這裡用不到)
import th17_sim as X   # noqa: E402
X.patch_player(s, [])

M = 0.65
CANDS = [("rumia", "SR"), ("mugetsu", "SR"), ("rika", "SR"), ("urumi", "R"), ("urumi", "SR"), ("urumi", "SSR"),
         ("yachie", "SR"), ("yachie", "UR"), ("momiji", "SR")]
SHORT = {"urumi": [{"t": [1, 1]}, {"t": [1, 1]}, {"t": [1, 2]}]}


def fight(team, zone, rng):
    chars = data.characters()
    cards = [({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
             for i, (cid, r, c) in enumerate(team)]
    run = R.new_run(str(rng.random()), cards, {}, pocket=0, rng=rng)
    run["floor"] = (zone - 1) * 10 + 5
    z = rng.choice(data.zones())
    foes = [z["elite"]] + [rng.choice(z["normals"]) for _ in range(rules.weighted_count(0, 2, rng))]
    combat.start(run, "elite", foes, rng)
    b = run["battle"]
    guard = 0
    while run["phase"] == "battle" and run["battle"] is b and guard < 500:
        guard += 1
        s.battle_turn(run, rng)
    win = all(not f["alive"] for f in b["foes"])
    hp = sum(max(0, m["hp"]) for m in run["party"]) / sum(combat.max_hp(m) for m in run["party"])
    stuck = sum("動不了" in x for x in b["log"])
    return win, hp, b["round"], stuck


def row(label, x, short=False):
    sp = data.spells()
    saved = copy.deepcopy(sp.get("urumi"))
    if short:
        sp["urumi"] = {**sp["urumi"], "tiers": SHORT["urumi"]}
    out = []
    for zone in (1, 2, 3, 4, 5):
        rng = random.Random(7000 + zone)
        res = [fight([("marisa", "SR", M), ("meiling", "SR", M), (x[0], x[1], M)], zone, rng) for _ in range(N)]
        out.append((sum(r[0] for r in res) / N, sum(r[1] for r in res) / N, sum(r[2] for r in res) / N, sum(r[3] for r in res) / N))
    sp["urumi"] = saved
    print(f"{label:<22}" + "  ".join(f"{z}區 勝{w:.0%} 剩血{h:.0%} {rd:.1f}回 動不了{st:.1f}" for z, (w, h, rd, st) in zip(range(1, 6), out)), flush=True)


if __name__ == "__main__":
    print(f"精英戰 魔理沙SR/美鈴SR/X 0.65，每格 {N} 場")
    for cid, r in CANDS:
        row(f"{data.characters()[cid]['name']} {r}", (cid, r))
    row("潤美 SR〔1・1・1～2〕", ("urumi", "SR"), short=True)
    row("潤美 SSR〔1・1・1～2〕", ("urumi", "SSR"), short=True)

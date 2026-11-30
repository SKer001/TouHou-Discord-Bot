"""TH08 永夜抄數值模擬 (2026-11-30)：每組一個新行程 (max_tasks_per_child=1，主題 / 數值 / 規則的修改不會帶到下一組)

用法 (在專案根目錄)：python tools/ura_sim/th08/th08_sim.py [每格局數，預設 200] [輸出前綴]
結果印在畫面上，另存 tools/ura_sim/th08/out/<前綴>_out.json / .txt (不要 commit)。需要 Python 3.11 以上。
跟 TH07 的 th07_sim4.py 一樣的做法，多記新機制觸發幾次 (打空、改打同伴、撐住 / 復活、延長)。
RULES = 建檔時自己定、要給使用者決定的規則 (比較用)：
  revive_unlimited  撐住 / 復活不限「一場一次」(放幾次救幾次)
  lone_skip         波長錯亂的敵人沒有同伴時浪費這次行動 (預設：照常行動)
  extend_all        輝夜的延長也算凍住 / 睡著 / 無敵
  old_single        敵人的攻擊不算單體 (修好之前：疾風、夜盲對敵人的攻擊都沒用)
"""
import copy
import importlib.util
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th08_sim"
ZONES = (3, 4, 5, 6, 7, 8, 10)
EVENTS = {"miss": "打空了", "confuse": "攻擊了同伴", "hold": "撐住了", "revive": "復活了", "extend": "個狀態延長"}   # 延長：只算真的有延長到的 (沒有可以延長的不算)


def job(args):
    name, team, theme, aoe, over, rules_on, max_zone, seed = args
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    from Database.ura import combat, data, rules, status, run as R
    s.AOE_SOLO = aoe
    sp = data.spells()
    for cid, patch in (over or {}).items():
        new = copy.deepcopy(sp[cid])
        for k in ("tiers", "b", "cd", "effects"):   # effects：整個換掉 (拿掉某個效果看它值多少)
            if k in patch:
                new[k] = patch[k]
        sp[cid] = new
    if "revive_unlimited" in rules_on:
        combat.saved_this_battle = lambda run, u: False
    if "extend_all" in rules_on:
        rules.EXTEND_SKIP_FLAGS = ()
    if "lone_skip" in rules_on:
        orig_act = combat._foe_act

        def act(run, foe, rng):
            if status.has_flag(foe, "confuse") and not [f for f in combat.living(run["battle"]["foes"]) if f is not foe]:
                status.remove(foe, "wave_confusion")
                return
            return orig_act(run, foe, rng)
        combat._foe_act = act
    if "old_single" in rules_on:
        orig_deal = combat.deal

        def deal(run, attacker, target, mult, rng, **kw):
            if attacker is not None and attacker.get("side") == combat.ENEMY and not kw.get("counter"):
                kw["single"] = False
            return orig_deal(run, attacker, target, mult, rng, **kw)
        combat.deal = deal
    if theme:
        R.zone_theme = lambda run, zone: data.zone_by_id(theme)
    casts, ev = {}, {k: 0 for k in EVENTS}
    orig_log = combat._log

    def log(run, text):
        for k, key in EVENTS.items():
            if key in text:
                ev[k] += 1
        return orig_log(run, text)
    combat._log = log
    orig = R.battle_action

    def counting(run, act, rng, **kw):
        if act == "spell":
            u = next((m for m in run["party"] if m["uid"] == kw.get("uid")), None)
            res = orig(run, act, rng, **kw)
            if u is not None and res is None:
                casts[u["cid"]] = casts.get(u["cid"], 0) + 1
            return res
        return orig(run, act, rng, **kw)
    R.battle_action = counting
    rng = random.Random(seed)
    cleared, pocket, floors = [], [], []
    for _ in range(N):
        r = s.play(team, dict(s.BAGS["重裝"]), rng, max_zone)
        cleared.append(r["boss_cleared"])
        pocket.append(r["pocket"])
        floors.append(r["floor"])
    return {"name": name, "theme": theme or "隨機", "aoe": aoe, "rules": rules_on, "max_zone": max_zone,
            "p": {z: sum(c >= z for c in cleared) / N for z in ZONES if z <= max_zone},
            "pocket_med": sorted(pocket)[N // 2], "floor_med": sorted(floors)[N // 2], "floor_mean": round(sum(floors) / N, 1),
            "casts": {k: round(v / N, 1) for k, v in casts.items()}, "ev": {k: round(v / N, 2) for k, v in ev.items() if v}}


M, S, U = 0.65, 0.9, 1.0
A = lambda x: [("marisa", "SR", M), ("meiling", "SR", M), x]     # 換輔助 / 嚮導位
G = lambda x: [("marisa", "SR", M), x, ("daiyousei", "SR", M)]   # 換守護位
C = lambda x: [("marisa", "SR", M), ("meiling", "SR", M), x]     # 換斥候位 (沒補師)
D = lambda x: [x, ("yumeko", "SSR", S), ("daiyousei", "SR", S)]  # 強隊換攻擊手
E = lambda x: [x, ("remilia", "LR", U), ("daiyousei", "SR", U)]  # 頂尖換神綺
B = lambda x: [x, ("meiling", "SR", M), ("yuki_mai", "SR", M)]   # 全體隊換琪露諾
TEAMS = {
    # 對照
    "A 一般隊 魔理沙SR": [("marisa", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
    "C 沒補師 露米婭SR": C(("rumia", "SR", M)),
    "C·橙SR": C(("chen", "SR", M)),
    "D 強隊 芙蘭UR": D(("flandre", "UR", S)),
    "D·妖夢UR": D(("youmu", "UR", S)),
    "D·幽幽子UR": D(("yuyuko", "UR", S)),
    "E 頂尖 神綺LR": E(("shinki", "LR", U)),
    "E·幽幽子LR": E(("yuyuko", "LR", U)),
    "B 全體隊 琪露諾SR": B(("cirno", "SR", M)),
    "B·幽幽子SSR": B(("yuyuko", "SSR", M)),
    # ⚔️ 攻擊手：輝夜、妹紅
    "D·輝夜UR": D(("kaguya", "UR", S)),
    "D·妹紅UR": D(("mokou", "UR", S)),
    "E·輝夜LR": E(("kaguya", "LR", U)),
    "E·妹紅LR": E(("mokou", "LR", U)),
    "B·輝夜SSR": B(("kaguya", "SSR", M)),
    "A·妹紅SSR (對照魔理沙SR)": [("mokou", "SSR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
    # 🛡️ 守護者：慧音 (SR 最低檔、UR 白澤會淨化)
    "G·美鈴SR": G(("meiling", "SR", M)),
    "G·夢子SR": G(("yumeko", "SR", M)),
    "G·慧音SR": G(("keine", "SR", M)),
    "G·慧音UR (白澤)": G(("keine", "UR", M)),
    # 💚 輔助：永琳 (SSR 是她的最低檔)
    "A·大妖精SR": A(("daiyousei", "SR", M)),
    "A·雪與舞SR": A(("yuki_mai", "SR", M)),
    "A·莉莉SR": A(("lily_white", "SR", M)),
    "A·永琳SSR": A(("eirin", "SSR", M)),
    # 🔍 斥候：莉格露、鈴仙
    "C·莉格露SR": C(("wriggle", "SR", M)),
    "C·鈴仙SR": C(("reisen", "SR", M)),
    # 🧭 嚮導：米斯蒂婭、因幡帝
    "A·露易絲SR": A(("luize", "SR", M)),
    "A·莉莉卡SR": A(("lyrica", "SR", M)),
    "A·米斯蒂婭SR": A(("mystia", "SR", M)),
    "A·因幡帝SR": A(("tewi", "SR", M)),
    # 🌕 永夜抄隊
    "F 永遠亭 輝夜SSR/永琳SSR/鈴仙SR": [("kaguya", "SSR", M), ("eirin", "SSR", M), ("reisen", "SR", M)],
    "F2 永遠亭 0.9 輝夜UR/永琳UR/鈴仙SSR": [("kaguya", "UR", S), ("eirin", "UR", S), ("reisen", "SSR", S)],
    "K 竹林 妹紅SSR/慧音SR/永琳SSR": [("mokou", "SSR", M), ("keine", "SR", M), ("eirin", "SSR", M)],
    "K2 竹林 0.9 妹紅UR/慧音UR/永琳UR": [("mokou", "UR", S), ("keine", "UR", S), ("eirin", "UR", S)],
    "L 夜雀 米斯蒂婭SR/莉格露SR/因幡帝SR": [("mystia", "SR", M), ("wriggle", "SR", M), ("tewi", "SR", M)],
    "M 輝夜SSR/梅露蘭SR/美鈴SR (延長強化)": [("kaguya", "SSR", M), ("merlin", "SR", M), ("meiling", "SR", M)],
    "N 頂尖 輝夜LR/妹紅LR/永琳LR": [("kaguya", "LR", U), ("mokou", "LR", U), ("eirin", "LR", U)],
    "N2 頂尖 妹紅LR/蕾米莉亞LR/永琳LR": [("mokou", "LR", U), ("remilia", "LR", U), ("eirin", "LR", U)],
}
BAMBOO = ["A 一般隊 魔理沙SR", "C 沒補師 露米婭SR", "D 強隊 芙蘭UR", "E 頂尖 神綺LR", "B 全體隊 琪露諾SR",
          "D·輝夜UR", "D·妹紅UR", "E·輝夜LR", "E·妹紅LR", "B·輝夜SSR", "G·慧音SR", "A·永琳SSR", "C·鈴仙SR", "A·米斯蒂婭SR",
          "F 永遠亭 輝夜SSR/永琳SSR/鈴仙SR", "K 竹林 妹紅SSR/慧音SR/永琳SSR", "N 頂尖 輝夜LR/妹紅LR/永琳LR"]
AOE = ["B 全體隊 琪露諾SR", "B·幽幽子SSR", "B·輝夜SSR", "D·幽幽子UR", "D·輝夜UR", "E·輝夜LR",
       "F 永遠亭 輝夜SSR/永琳SSR/鈴仙SR", "M 輝夜SSR/梅露蘭SR/美鈴SR (延長強化)", "N 頂尖 輝夜LR/妹紅LR/永琳LR"]
DEEP = ["E 頂尖 神綺LR", "E·幽幽子LR", "E·輝夜LR", "E·妹紅LR", "F2 永遠亭 0.9 輝夜UR/永琳UR/鈴仙SSR",
        "K2 竹林 0.9 妹紅UR/慧音UR/永琳UR", "N 頂尖 輝夜LR/妹紅LR/永琳LR", "N2 頂尖 妹紅LR/蕾米莉亞LR/永琳LR"]
RULE_VARIANTS = [   # (規則, 隊伍)：跟預設同一個 seed，只差規則
    ("revive_unlimited", ["D·妹紅UR", "E·妹紅LR", "A·永琳SSR", "K 竹林 妹紅SSR/慧音SR/永琳SSR", "N 頂尖 輝夜LR/妹紅LR/永琳LR"]),
    ("lone_skip", ["C·鈴仙SR", "F 永遠亭 輝夜SSR/永琳SSR/鈴仙SR"]),
    ("extend_all", ["M 輝夜SSR/梅露蘭SR/美鈴SR (延長強化)", "F 永遠亭 輝夜SSR/永琳SSR/鈴仙SR"]),
    ("old_single", ["C·橙SR", "A·米斯蒂婭SR"]),
]

if __name__ == "__main__":
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "bamboo", False, None, [], 8, 2000 + i) for i, n in enumerate(BAMBOO)]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    for rule, names in RULE_VARIANTS:
        jobs += [(n, TEAMS[n], "", False, None, [rule], 8, 1000 + list(TEAMS).index(n)) for n in names]
    os.makedirs(HERE, exist_ok=True)
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    with open(os.path.join(HERE, f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        tag = ("竹林" if r["theme"] == "bamboo" else "隨機") + (" 單BOSS也放全體" if r["aoe"] else "") \
            + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") + "".join(f" [{x}]" for x in r["rules"])
        lines.append(f"{tag:<22}{r['name']:<34} " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  關中位 {r['floor_med']}  錢中位 {r['pocket_med'] // 1000}K  符卡/局 "
                     + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

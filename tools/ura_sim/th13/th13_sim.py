"""TH13 神靈廟 (+ 秦心) 8 位數值模擬 (2026-12-10，玩法 session 子代理)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th13/th13_sim.py [每格局數，預設 200] [輸出前綴] [worker 數，預設 2]
結果印在畫面上，另存 tools/ura_sim/th13/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢 (口袋中位 / 平均、寶物賣價平均、撤離才算的平均帶回)、
開了幾個寶箱、龍脈叫出幾扇寶箱門、每位一局放幾次符卡、新機制觸發幾次。
規則開關 (rules 欄)：
  no_ensemble   合奏關掉 (看豪族亂舞 / 邪仙與殭屍值多少)
  gz_nodmg      ⚡ 豪族亂舞不放大傷害倍率 (神子的全體、屠自古的連打照原本倍率；ATK +、麻痺機率、常識度照樣 × 1.2)
  gz_two_ft     ⚡ 豪族亂舞改兩人「布都、屠自古」(神子的符卡不放大)
  gz_two_mf     ⚡ 豪族亂舞改兩人「神子、布都」(第三格可以帶補師)
  futo_eager    自動玩家：布都的符卡一好就放 (預設跟其他嚮導一樣常識度 ≤ 600 才放)，看龍脈最多能多叫幾扇寶箱門
  raw_ai        不修自動玩家：芳香的符卡要選敵人，tools/ura_sim/spells.py 的守護者分支沒給目標，2 隻以上就放不出來
                (預設在這裡補：沒給目標就打血最多的那隻)
「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉新機制那一段。
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th13_sim"
WORKERS = int(sys.argv[3]) if len(sys.argv) > 3 else 2
EVENTS = {"ensemble": "！效果 ×", "rise": "殭屍化：", "paralysis": "麻痺", "dodge": "閃開了", "drain": "吸血"}
NOTES = {"end_sanity": "常識度歸零", "end_wipe": "全隊倒下"}


def job(args):
    """T.job 加上：合奏 / 自動玩家的規則開關、錢 (平均、寶物、撤離才算)、寶箱與龍脈的計數"""
    T.EVENTS = EVENTS
    rules_on = args[5]
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import combat, data, rules, status, run as R
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    if "gz_two_ft" in rules_on:
        rules.ENSEMBLES["gouzoku"] = {**rules.ENSEMBLES["gouzoku"], "members": ("futo", "tojiko")}
        data.spells()["miko"] = {k: v for k, v in data.spells()["miko"].items() if k != "ensemble"}
    if "gz_two_mf" in rules_on:
        rules.ENSEMBLES["gouzoku"] = {**rules.ENSEMBLES["gouzoku"], "members": ("miko", "futo")}
    if "futo_eager" in rules_on:   # explore 的符卡有 money_mult 時自動玩家一好就放；× 1.0 = 不影響錢
        sp = dict(data.spells()["futo"])
        sp["effects"] = sp["effects"] + [{"do": "money_mult", "value": 1.0}]
        data.spells()["futo"] = sp
    if "gz_nodmg" in rules_on:   # 神子 / 屠自古在合奏中放的傷害除回 1.2 (= 傷害倍率不放大)
        orig_cast, orig_deal, state = combat.cast, combat.deal, {"div": 1.0}

        def cast(run, uid, target_uid, rng):
            u = combat.find_unit(run, uid)
            ens = combat.ensemble_mult(run, data.spells()[u["cid"]]) if u else 1
            state["div"] = ens if u and u["cid"] in ("miko", "tojiko") else 1.0
            try:
                return orig_cast(run, uid, target_uid, rng)
            finally:
                state["div"] = 1.0

        def deal(run, attacker, target, mult, rng, **kw):
            if state["div"] != 1.0 and attacker is not None and attacker.get("side") == combat.ALLY:
                mult = mult / state["div"]
            return orig_deal(run, attacker, target, mult, rng, **kw)
        combat.cast, combat.deal = cast, deal
    if "raw_ai" not in rules_on:   # 芳香 (選一隻敵人的守護者招)：自動玩家沒給目標 ➔ 打血最多的那隻
        orig_action = R.battle_action

        def battle_action(run, act, rng, **kw):
            if act == "spell" and kw.get("target") is None and run.get("battle"):
                u = combat.find_unit(run, kw.get("uid"))
                foes = combat.living(run["battle"]["foes"])
                if u and foes and data.spells()[u["cid"]]["target"] == "enemy_one":
                    kw["target"] = max(foes, key=lambda f: f["hp"])["uid"]
            return orig_action(run, act, rng, **kw)
        R.battle_action = battle_action
    cnt = {k: 0 for k in NOTES}
    cnt.update(chest_open=0, vein_chest=0)
    orig_note = R.note

    def note(run, text):
        for k, key in NOTES.items():
            if key in text:
                cnt[k] += 1
        return orig_note(run, text)
    R.note = note
    orig_open = R.open_chest

    def open_chest(run, rng, *a, **kw):
        before = run["pocket"]
        res = orig_open(run, rng, *a, **kw)
        if run["pocket"] > before:
            cnt["chest_open"] += 1
        return res
    R.open_chest = open_chest
    orig_consume = status.consume_flag

    def consume_flag(u, flag):
        got = orig_consume(u, flag)
        if got and flag == "force_chest":
            cnt["vein_chest"] += 1
        return got
    status.consume_flag = consume_flag
    runs = []
    orig_new = R.new_run

    def new_run(*a, **kw):
        r = orig_new(*a, **kw)
        runs.append(r)
        return r
    R.new_run = new_run
    res = T.job(args)
    price = data.treasure_prices() if hasattr(data, "treasure_prices") else data._load("treasures")["sell_price"]

    def treasure_value(r):
        tot = 0
        for t in r["bag"]["treasures"]:
            info = data.treasure_info(t if isinstance(t, str) else (t.get("id") or t.get("tid")))
            tot += price.get(info["rarity"], 0) if info else 0
        return tot
    n = len(runs) or 1
    res["pocket_mean"] = round(sum(r["pocket"] for r in runs) / n)
    res["treasure_mean"] = round(sum(treasure_value(r) for r in runs) / n)
    res["brought_mean"] = round(sum((r["pocket"] + treasure_value(r)) for r in runs if r.get("result") != "failed") / n)
    for k, v in cnt.items():
        if v:
            res["ev"][k] = round(v / T.N, 2)
    res["casts_total"] = round(sum(res["casts"].values()), 1)
    return res


def without(cid, drop):
    """符卡拿掉 drop 那一段 (狀態 id 或 do)"""
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    return {cid: {"effects": [e for e in data.spells()[cid]["effects"] if e.get("status") != drop and e["do"] != drop]}}


M, S, U = T.M, T.S, T.U
A, G, C, D, E, B = T.A, T.G, T.C, T.D, T.E, T.B
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]          # 靈夢隊換靈夢 (嚮導 UR)
K = lambda x: [x, ("meiling", "SR", M), ("daiyousei", "SR", M)]            # 一般隊換魔理沙 (攻擊手 SR)
DG = lambda x: [("flandre", "UR", S), x, ("daiyousei", "SR", S)]           # 強隊換守護位 (夢子 SSR)
DS = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]             # 強隊換補師位 (大妖精 SR)
TEAMS = {
    # 對照
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·雪與舞SR": T.TEAMS["A·雪與舞SR"],
    "A·永琳SSR": T.TEAMS["A·永琳SSR"],
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·小町SR": A(("komachi", "SR", M)),
    "A·荷取SR": A(("nitori", "SR", M)),
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·橙SR": T.TEAMS["C·橙SR"],
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·雛SR": G(("hina", "SR", M)),
    "G·幽香SSR": G(("yuuka", "SSR", M)),
    "D 強隊 芙蘭UR (夢子SSR/大妖精SR)": T.TEAMS["D 強隊 芙蘭UR"],
    "D·神奈子UR": D(("kanako", "UR", S)),
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·神奈子LR": E(("kanako", "LR", U)),
    "B 全體隊 琪露諾SR": T.TEAMS["B 全體隊 琪露諾SR"],
    "B·神奈子SSR": B(("kanako", "SSR", M)),
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·荷取UR": RT(("nitori", "UR", S)),
    "DG·幽香UR": DG(("yuuka", "UR", S)),
    "DS·永琳UR": DS(("eirin", "UR", S)),
    # 🧭 嚮導：響子 (R～SSR)、布都 (SR～UR)
    "A·響子SR": A(("kyouko", "SR", M)),
    "A·布都SR": A(("futo", "SR", M)),
    "R·響子SSR": RT(("kyouko", "SSR", S)),
    "R·布都UR": RT(("futo", "UR", S)),
    # 🛡️ 守護者：芳香 (SR～UR)、貒藏 (SSR～LR)
    "G·芳香SR": G(("yoshika", "SR", M)),
    "G·貒藏SSR": G(("mamizou", "SSR", M)),
    "DG·芳香UR": DG(("yoshika", "UR", S)),
    "DG·貒藏UR": DG(("mamizou", "UR", S)),
    # 💚 輔助：青娥 (SR～UR)
    "A·青娥SR": A(("seiga", "SR", M)),
    "A·青娥UR": A(("seiga", "UR", M)),
    "DS·青娥UR": DS(("seiga", "UR", S)),
    # 🔍 斥候：屠自古 (N～SR)
    "C·屠自古SR": C(("tojiko", "SR", M)),
    # ⚔️ 攻擊手：神子 (SSR～LR)、秦心 (SR～UR)
    "D·神子UR": D(("miko", "UR", S)),
    "D·秦心UR": D(("kokoro", "UR", S)),
    "E·神子LR": E(("miko", "LR", U)),
    "B·神子SSR": B(("miko", "SSR", M)),
    "B·秦心SR": B(("kokoro", "SR", M)),
    "K·秦心SR (換魔理沙)": K(("kokoro", "SR", M)),
    # ⚡ 豪族亂舞 (神子 / 布都 / 屠自古)、🧟 邪仙與殭屍 (青娥 / 芳香)
    "H 豪族 神子SSR/布都SR/屠自古SR 0.65": [("miko", "SSR", M), ("futo", "SR", M), ("tojiko", "SR", M)],
    "H2 豪族 神子UR/布都UR/屠自古SR 0.9": [("miko", "UR", S), ("futo", "UR", S), ("tojiko", "SR", S)],
    "H3 豪族 神子LR/布都UR/屠自古SR 1.0": [("miko", "LR", U), ("futo", "UR", U), ("tojiko", "SR", U)],
    "H2·對照 神子UR/荷取UR/橙SSR 0.9": [("miko", "UR", S), ("nitori", "UR", S), ("chen", "SSR", S)],
    "H2·兩人 神子UR/布都UR/大妖精SR 0.9": [("miko", "UR", S), ("futo", "UR", S), ("daiyousei", "SR", S)],
    "Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9 (參考)": [("sanae", "UR", S), ("kanako", "UR", S), ("suwako", "UR", S)],
    "J 邪仙 魔理沙SR/芳香SR/青娥SR 0.65": [("marisa", "SR", M), ("yoshika", "SR", M), ("seiga", "SR", M)],
    "J2 邪仙 芙蘭UR/芳香UR/青娥UR 0.9": [("flandre", "UR", S), ("yoshika", "UR", S), ("seiga", "UR", S)],
}
AOE = ["B 全體隊 琪露諾SR", "B·神子SSR", "B·秦心SR", "D·神子UR", "D·秦心UR", "H2 豪族 神子UR/布都UR/屠自古SR 0.9"]
DEEP = ["E 頂尖 神綺LR", "E·神子LR", "H3 豪族 神子LR/布都UR/屠自古SR 1.0"]
VARIANTS = [   # (規則, 隊伍)：跟照常同一個 seed，只差規則
    ("no_ensemble", ["H 豪族 神子SSR/布都SR/屠自古SR 0.65", "H2 豪族 神子UR/布都UR/屠自古SR 0.9", "H3 豪族 神子LR/布都UR/屠自古SR 1.0",
                     "J 邪仙 魔理沙SR/芳香SR/青娥SR 0.65", "J2 邪仙 芙蘭UR/芳香UR/青娥UR 0.9"]),
    ("gz_nodmg", ["H2 豪族 神子UR/布都UR/屠自古SR 0.9", "H3 豪族 神子LR/布都UR/屠自古SR 1.0"]),
    ("gz_two_ft", ["H2 豪族 神子UR/布都UR/屠自古SR 0.9", "H3 豪族 神子LR/布都UR/屠自古SR 1.0"]),
    ("gz_two_mf", ["H2·兩人 神子UR/布都UR/大妖精SR 0.9"]),
    ("futo_eager", ["A·布都SR", "R·布都UR"]),
    ("raw_ai", ["G·芳香SR"]),
]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 不比這個), 額外規則, 也比整招不放)
    ("A·響子SR", "kyouko", "echo", [], True),
    ("A·布都SR", "futo", "dragon_vein", [], True),
    ("R·布都UR", "futo", "dragon_vein", [], False),
    ("A·布都SR", "futo", "dragon_vein", ["futo_eager"], False),
    ("R·布都UR", "futo", "dragon_vein", ["futo_eager"], False),
    ("G·芳香SR", "yoshika", None, [], True),
    ("A·青娥SR", "seiga", "jiangshi_rise", [], False),
    ("C·屠自古SR", "tojiko", "paralysis", [], False),
    ("D·神子UR", "miko", "buff_atk", [], False),
    ("G·貒藏SSR", "mamizou", "ten_transform", [], False),
    ("D·秦心UR", "kokoro", "debuff_atk", [], False),
]


def all_jobs():
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    for rule, names in VARIANTS:
        jobs += [(n, TEAMS[n], "", False, None, [rule], 8, 1000 + list(TEAMS).index(n)) for n in names]
    for n, cid, drop, extra, whole in ABLATE:
        seed = 1000 + list(TEAMS).index(n)   # 跟上面照常那一格同一個 seed
        if whole:
            jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if drop:
            over = without(cid, drop)
            if "futo_eager" in extra:   # over 會整個換掉 effects，一好就放的記號要一起放進去
                over[cid]["effects"].append({"do": "money_mult", "value": 1.0})
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, over, list(extra), 8, seed))
    return jobs


if __name__ == "__main__":
    jobs = all_jobs()
    only = os.environ.get("TH13_ONLY")   # 只跑名稱含這些字的 (逗號分隔；試跑用)
    if only:
        jobs = [j for j in jobs if any(k in j[0] for k in only.split(","))]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or WORKERS), max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        tag = ("隨機" + (" 單BOSS也放全體" if r["aoe"] else "") + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "")
               + "".join(f" [{x}]" for x in r["rules"]))
        lines.append(f"{tag:<18}{r['name']:<44} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  錢中位 {r['pocket_med'] // 1000}K 平均 {r['pocket_mean'] // 1000}K 寶物 {r['treasure_mean'] // 1000}K"
                     + f" 帶回 {r['brought_mean'] // 1000}K  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

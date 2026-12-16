"""TH12 星蓮船 + 12.5 姬海棠果 + 12.8 光之三妖精 數值模擬 (2026-12-10)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th12/th12_sim.py [每格局數，預設 200] [輸出前綴] [只跑名字含這些字的組，逗號分開]
結果印在畫面上，另存 tools/ura_sim/th12/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢 (口袋) 中位 / 平均、寶物賣價平均、開了幾個寶箱、每位一局放幾次符卡。
選門時的符卡 (娜茲玲的寶箱羅盤、斯塔的千里眼)：自動玩家 (tools/ura_sim/spells.py) 只會放光學迷彩，
這裡另外補：隊伍身上沒有那個狀態、符卡可以放就在選門時放 (跟荷取一樣的放法)。
規則開關 (rules 欄)：
  no_ensemble   合奏關掉 (看光之三妖精 / 聖輦船值多少)
  fairies_two   ✨ 光之三妖精改成「三位裡有兩位在隊上 (活著)」就有 (守矢一家的前例：改兩人)
  base:<id>=HP/ATK/DEF   那位角色的基礎數值換成這組 (只在這一格，比較用)
「不放大傷害倍率」(聖輦船) 用 over 把村紗的傷害倍率寫死成那一檔的數字 (弱化・DEF 照樣放大)。
2026-12-16 補跑：名字有「★」的格 (白蓮帶補師 / 梅露蘭對照、三妖精 0.9 的對照隊、娜茲玲 R、鵺的基礎數值)，
  python tools/ura_sim/th12/th12_sim.py 200 th12_extra ★   (SIM_WORKERS=3)
"""
import json
import os
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th12_sim"
ONLY = [x for x in (sys.argv[3].split(",") if len(sys.argv) > 3 else []) if x]
EVENTS = {"ensemble": "！效果 ×", "miss": "打空了", "dodge": "閃開了", "seal": "🔒 ", "skip": "動不了"}
OUTSIDE = {"nazrin": "force_chest", "star": "peek_next"}   # 選門時放：隊伍身上沒有這個 flag 才放 (照角色定，拿掉那一段時照樣放)


def job(args):
    """T.job 加上：no_ensemble / fairies_two 規則、選門時放娜茲玲 / 斯塔、錢的平均、寶物賣價、開寶箱次數"""
    T.EVENTS = EVENTS
    rules_on = args[5]
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import combat, data, rules, status, run as R
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    if "fairies_two" in rules_on:
        orig_ens = combat.ensemble_mult

        def ensemble_mult(run, sp):
            if sp.get("ensemble") == "three_fairies":
                e = rules.ENSEMBLES["three_fairies"]
                here = {m["cid"] for m in combat.living(run["party"])}
                return e["mult"] if len(set(e["members"]) & here) >= 2 else 1.0
            return orig_ens(run, sp)
        combat.ensemble_mult = ensemble_mult
    for rr in rules_on:
        if rr.startswith("base:"):   # base:nue=86/31/8.6
            bcid, vals = rr[5:].split("=")
            hp, atk, df = (float(x) for x in vals.split("/"))
            orig_chars = data.characters

            def characters(_o=orig_chars, _c=bcid, _v=(hp, atk, df)):
                out = _o()
                out[_c]["base"] = {"hp": _v[0], "atk": _v[1], "def": _v[2]}
                return out
            data.characters = characters
    cnt = {"outside_cast": 0, "chest_open": 0}
    runs = []
    orig_new = R.new_run

    def new_run(*a, **kw):
        r = orig_new(*a, **kw)
        runs.append(r)
        return r
    R.new_run = new_run
    orig_outside = R.cast_outside

    outside_by = {}

    def cast_outside(run, uid, rng):
        why = orig_outside(run, uid, rng)
        if why is None:
            cnt["outside_cast"] += 1
            cid = combat.find_unit(run, uid)["cid"]
            outside_by[cid] = outside_by.get(cid, 0) + 1
        return why
    R.cast_outside = cast_outside
    orig_choose = R.choose_door

    def choose_door(run, idx, rng):   # 選門前：娜茲玲 / 斯塔的符卡 (隊伍身上沒有那個狀態就放)
        for m in combat.living(run["party"]):
            flag = OUTSIDE.get(m["cid"])
            if flag and not status.has_flag(run["team"], flag) and combat.spell_ready(run, m, in_battle=False) is None:
                R.cast_outside(run, m["uid"], rng)
        return orig_choose(run, idx, rng)
    R.choose_door = choose_door
    orig_chest = R.open_chest

    def open_chest(run, rng, force=False):
        mimic = (run.get("room") or {}).get("mimic")
        why = orig_chest(run, rng, force)
        if why is None and not mimic:
            cnt["chest_open"] += 1
        return why
    R.open_chest = open_chest
    res = T.job(args)
    price = data.treasure_prices()
    pockets = [r["pocket"] for r in runs]
    treas = [sum(price[t["rarity"]] for t in r["bag"]["treasures"]) for r in runs]
    res["pocket_mean"] = round(statistics.mean(pockets)) if pockets else 0
    res["treasure_mean"] = round(statistics.mean(treas)) if treas else 0
    for k, v in cnt.items():
        res["ev"][k] = round(v / T.N, 2)
    for cid, v in outside_by.items():   # 選門時放的也算進「符卡/局」
        res["casts"][cid] = round(res["casts"].get(cid, 0) + v / T.N, 1)
    res["casts_total"] = round(sum(res["casts"].values()), 1)
    return res


def without(cid, drops):
    """符卡拿掉 drops 那幾段 (狀態 id 或 do)"""
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    return {cid: {"effects": [e for e in data.spells()[cid]["effects"] if e.get("status") not in drops and e["do"] not in drops]}}


def murasa_fixed(tier):
    """🚢 聖輦船「不放大傷害倍率」：村紗的傷害倍率寫死成那一檔 (弱化・DEF 照樣 × 1.2)"""
    m = (2.5, 3.0, 3.5)[tier]
    return {"murasa": {"effects": [{"do": "damage", "mult": m},
                                   {"do": "apply", "status": "debuff_def", "to": "hit", "value": "$d", "turns": 3}]}}


M, S, U = T.M, T.S, T.U
A, G, C, D, E, B = T.A, T.G, T.C, T.D, T.E, T.B
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]   # 靈夢隊換靈夢
D2 = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]       # 強隊換補師
E2 = lambda x: [("shinki", "LR", U), ("remilia", "LR", U), x]        # 頂尖換補師
TEAMS = {
    # 對照
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·雪與舞SR": T.TEAMS["A·雪與舞SR"],
    "A·莉莉SR": T.TEAMS["A·莉莉SR"],
    "A·永琳SSR": T.TEAMS["A·永琳SSR"],
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·莉莉卡SR": T.TEAMS["A·莉莉卡SR"],
    "A·因幡帝SR": T.TEAMS["A·因幡帝SR"],
    "A·荷取SR": A(("nitori", "SR", M)),
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·莉格露SR": T.TEAMS["C·莉格露SR"],
    "C·鈴仙SR": T.TEAMS["C·鈴仙SR"],
    "C·小惡魔SR": C(("koakuma", "SR", M)),
    "C·椛SR": C(("momiji", "SR", M)),
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "G·雛SR": G(("hina", "SR", M)),
    "D 強隊 芙蘭UR": T.TEAMS["D 強隊 芙蘭UR"],
    "D·妖夢UR": T.TEAMS["D·妖夢UR"],
    "D·幽幽子UR": T.TEAMS["D·幽幽子UR"],
    "D·諏訪子UR": D(("suwako", "UR", S)),
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·幽幽子LR": T.TEAMS["E·幽幽子LR"],
    "B 全體隊 琪露諾SR": T.TEAMS["B 全體隊 琪露諾SR"],
    "B·幽幽子SSR": T.TEAMS["B·幽幽子SSR"],
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·荷取UR": RT(("nitori", "UR", S)),
    "D2 強隊補師 大妖精SR (芙蘭UR/夢子SSR/?)": D2(("daiyousei", "SR", S)),
    "D2·永琳UR": D2(("eirin", "UR", S)),
    "D2·早苗UR": D2(("sanae", "UR", S)),
    "E2 頂尖補師 大妖精SR (神綺LR/蕾米LR/?)": E2(("daiyousei", "SR", U)),
    "E2·永琳LR": E2(("eirin", "LR", U)),
    # 💚 輔助：桑尼 (N～SR)、白蓮 (SSR～LR)
    "A·桑尼R": A(("sunny", "R", M)),
    "A·桑尼SR": A(("sunny", "SR", M)),
    "A·白蓮SSR": A(("byakuren", "SSR", M)),
    "D2·白蓮UR": D2(("byakuren", "UR", S)),
    "E2·白蓮LR": E2(("byakuren", "LR", U)),
    # 🛡️ 守護者：小傘 (R～SSR)、一輪 (SR～UR)
    "G·小傘SR": G(("kogasa", "SR", M)),
    "G·小傘SSR": G(("kogasa", "SSR", M)),
    "G·一輪SR": G(("ichirin", "SR", M)),
    "G·一輪UR": G(("ichirin", "UR", M)),
    # 🧭 嚮導：娜茲玲 (R～SSR)、斯塔 (N～SR)
    "A·娜茲玲SR": A(("nazrin", "SR", M)),
    "A·娜茲玲SSR": A(("nazrin", "SSR", M)),
    "A·斯塔SR": A(("star", "SR", M)),
    "R·娜茲玲SSR": RT(("nazrin", "SSR", S)),
    # 🔍 斥候：果 (SR～UR)、露娜 (N～SR)
    "C·果SR": C(("hatate", "SR", M)),
    "C·果UR": C(("hatate", "UR", M)),
    "C·露娜SR": C(("luna", "SR", M)),
    # ⚔️ 攻擊手：村紗、寅丸星 (SR～UR)、鵺 (SSR～LR)
    "A·村紗SR (對照魔理沙SR)": [("murasa", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
    "A·寅丸星SR (對照魔理沙SR)": [("shou", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
    "D·村紗UR": D(("murasa", "UR", S)),
    "D·寅丸星UR": D(("shou", "UR", S)),
    "D·鵺UR": D(("nue", "UR", S)),
    "E·鵺LR": E(("nue", "LR", U)),
    "B·鵺SSR": B(("nue", "SSR", M)),
    # ✨ 光之三妖精 / 🚢 聖輦船
    "T 三妖精 SR×3 0.65": [("sunny", "SR", M), ("luna", "SR", M), ("star", "SR", M)],
    "T2 三妖精 SR×3 0.9": [("sunny", "SR", S), ("luna", "SR", S), ("star", "SR", S)],
    "T·對照 莉莉SR/露米婭SR/露易絲SR 0.65": [("lily_white", "SR", M), ("rumia", "SR", M), ("luize", "SR", M)],
    "T·對照 魔理沙SR/露娜SR/斯塔SR 0.65 (桑尼換魔理沙)": [("marisa", "SR", M), ("luna", "SR", M), ("star", "SR", M)],
    "P 聖輦船 村紗SR/一輪SR/大妖精SR 0.65": [("murasa", "SR", M), ("ichirin", "SR", M), ("daiyousei", "SR", M)],
    "P2 聖輦船 村紗UR/一輪UR/大妖精SR 0.9": [("murasa", "UR", S), ("ichirin", "UR", S), ("daiyousei", "SR", S)],
    "P3 命蓮寺 村紗UR/一輪UR/白蓮UR 0.9": [("murasa", "UR", S), ("ichirin", "UR", S), ("byakuren", "UR", S)],
    "P·對照 村紗UR/夢子SSR/白蓮UR 0.9": [("murasa", "UR", S), ("yumeko", "SSR", S), ("byakuren", "UR", S)],
    # ★ 2026-12-16 補跑 (放最後面：前面每格的 seed 不變)
    # 白蓮帶補師：排第一位 (自動玩家照隊伍順序放符卡)，對照同位置的梅露蘭 (增益型輔助)
    "★E·白蓮LR 換神綺 (白蓮LR/蕾米LR/大妖精SR)": E(("byakuren", "LR", U)),
    "★G·白蓮SSR 換美鈴 (白蓮SSR/魔理沙SR/大妖精SR)": [("byakuren", "SSR", M), ("marisa", "SR", M), ("daiyousei", "SR", M)],
    "★G·梅露蘭SSR 換美鈴 (梅露蘭SSR/魔理沙SR/大妖精SR)": [("merlin", "SSR", M), ("marisa", "SR", M), ("daiyousei", "SR", M)],
    # 三妖精 0.9 的對照：同職業組成 (輔助 / 斥候 / 嚮導) 和一般隊都用 0.9
    "★T2·對照 莉莉SR/露米婭SR/露易絲SR 0.9": [("lily_white", "SR", S), ("rumia", "SR", S), ("luize", "SR", S)],
    "★A 一般隊 0.9 魔理沙SR/美鈴SR/大妖精SR": [("marisa", "SR", S), ("meiling", "SR", S), ("daiyousei", "SR", S)],
    # 娜茲玲 R (寶箱羅盤 1 次)
    "★A·娜茲玲R": A(("nazrin", "R", M)),
}
AOE = ["B 全體隊 琪露諾SR", "B·幽幽子SSR", "B·鵺SSR", "D·幽幽子UR", "D·鵺UR", "E·鵺LR", "C·果UR"]
DEEP = ["E 頂尖 神綺LR", "E·幽幽子LR", "E·鵺LR", "E2·永琳LR", "E2·白蓮LR"]
ENSEMBLE_OFF = ["T 三妖精 SR×3 0.65", "T2 三妖精 SR×3 0.9", "P 聖輦船 村紗SR/一輪SR/大妖精SR 0.65",
                "P2 聖輦船 村紗UR/一輪UR/大妖精SR 0.9", "P3 命蓮寺 村紗UR/一輪UR/白蓮UR 0.9"]
PAL_NO_DMG = [("P 聖輦船 村紗SR/一輪SR/大妖精SR 0.65", 0), ("P2 聖輦船 村紗UR/一輪UR/大妖精SR 0.9", 2),
              ("P3 命蓮寺 村紗UR/一輪UR/白蓮UR 0.9", 2)]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪幾段 (None = 只比整招不放))
    ("A·娜茲玲SR", "nazrin", ["compass"]),
    ("A·娜茲玲SSR", "nazrin", ["compass"]),
    ("R·娜茲玲SSR", "nazrin", ["compass"]),
    ("A·寅丸星SR (對照魔理沙SR)", "shou", ["money_mult"]),
    ("D·寅丸星UR", "shou", ["money_mult"]),
    ("A·斯塔SR", "star", None),
    ("E·鵺LR", "nue", ["debuff_def", "debuff_atk", "night_blind"]),
    ("C·果UR", "hatate", ["scoop"]),
    ("D·村紗UR", "murasa", ["debuff_def"]),
    ("G·小傘SR", "kogasa", ["night_blind"]),
    ("A·桑尼SR", "sunny", ["gale"]),
    ("★E·白蓮LR 換神綺 (白蓮LR/蕾米LR/大妖精SR)", "byakuren", None),
    ("★G·白蓮SSR 換美鈴 (白蓮SSR/魔理沙SR/大妖精SR)", "byakuren", None),
    ("★A·娜茲玲R", "nazrin", None),
]
BASE_VAR = [("E·鵺LR", "nue", "86/31/8.6")]   # ★ 鵺 LR 頂尖隊偏低：基礎數值換成神奈子那一組 (+8% / +3% / +8%) 看差多少


def jobs_all():
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    jobs += [(n, TEAMS[n], "", False, None, ["no_ensemble"], 8, 1000 + list(TEAMS).index(n)) for n in ENSEMBLE_OFF]
    jobs += [(f"{n} | 村紗傷害不放大", TEAMS[n], "", False, murasa_fixed(t), [], 8, 1000 + list(TEAMS).index(n)) for n, t in PAL_NO_DMG]
    for n, cid, drop in ABLATE:
        seed = 1000 + list(TEAMS).index(n)   # 跟上面照常那一格同一個 seed
        jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {'、'.join(drop)}", TEAMS[n], "", False, without(cid, drop), [], 8, seed))
    for n, cid, stats in BASE_VAR:
        jobs.append((f"★{n} | {cid} 基礎 {stats}", TEAMS[n], "", False, None, [f"base:{cid}={stats}"], 8,
                     1000 + list(TEAMS).index(n)))
    return jobs


def fmt(r):
    tag = ("單BOSS也放全體" if r["aoe"] else "隨機") + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") \
        + "".join(f" [{x}]" for x in r["rules"])
    return (f"{tag:<16}{r['name']:<52} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
            + f"  錢中位 {r['pocket_med'] // 1000}K 平均 {r['pocket_mean'] // 1000}K 寶物 {r['treasure_mean'] // 1000}K"
            + f"  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
            + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))


if __name__ == "__main__":
    jobs = jobs_all()
    if ONLY:
        jobs = [j for j in jobs if any(k in j[0] for k in ONLY)]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 2), max_tasks_per_child=1) as ex:   # 另外 8 代同時在跑：只開 2 個
        res = list(ex.map(job, jobs))
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = [fmt(r) for r in res]
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

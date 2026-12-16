"""TH17 鬼形獸 8 位 (+ 17.5 尤魔) 數值模擬 (2026-12-10)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th17/th17_sim.py [每格局數，預設 200] [輸出前綴]
結果印在畫面上，另存 tools/ura_sim/th17/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢中位、每位一局放幾次符卡 (「全部」= 全隊合計)、觸發幾次。
平行幾個行程：環境變數 SIM_WORKERS (預設 2；單獨跑時設 10)。

自動玩家 (tools/ura_sim/spells.py) 這一代多教兩件事 (只在這個腳本裡改，不動共用的 spells.py)：
  - 🐄 潤美的石之嬰兒 BOSS 無效：只丟給「不是 BOSS、身上還沒有石之嬰兒」血最多的那隻；隊友血 < 45% 而且有補師時先讓補師
  - 🐔 久侘歌的提燈：選門時隊伍沒有斥候效果 (沒有活著的斥候、身上沒有提燈) 或常識度 <= 600 就放 (跟荷取的光學迷彩一樣在選門時放)
規則開關 (rules 欄)：
  no_ensemble   合奏關掉
  ens_no_dmg    🔱 畜生界三巨頭不放大傷害倍率 (早鬼的單體 / 全體、尤魔的全體；八千慧的弱化、尤魔的吸血照樣 × 1.2)
  ens_two       🔱 畜生界三巨頭改成兩人 (早鬼 + 尤魔)，第三格可以帶補師
  elite_first   選門時精英門最優先 (看潤美的石之嬰兒對精英戰值多少)
  save_b        B 點留給尤魔：尤魔的符卡冷卻好了、敵人 2 隻以上、B 點還不夠時，其他人不放符卡 (補師照放)
                (自動玩家照隊伍順序放第一個放得出來的符卡，15 B 的尤魔常常被早鬼 / 八千慧搶光 B 點)
「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉某一段 / 換數字。
"""
import importlib.util
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th17_sim"
EVENTS = {"stuck": "動不了", "revive": "復活了", "ensemble": "！效果 ×"}
NOTES = {"end_sanity": "常識度歸零", "end_wipe": "全隊倒下"}
DMG_KEYS = {"saki": ("m", "a"), "yuuma": ("m",)}   # ens_no_dmg：這些是傷害倍率


def patch_player(s, rules_on):
    """自動玩家：潤美、久侘歌的放法 (見最上面)；elite_first = 精英門最優先"""
    from Database.ura import combat, data, status, run as R
    if "elite_first" in rules_on:
        s.DOOR_PRIORITY["elite"] = -1
    orig_try, orig_outside = s.try_spell, s.use_outside

    def try_spell(run, actors, rng):
        u = next((m for m in actors if m["cid"] == "urumi"), None)
        rest = [m for m in actors if m["cid"] != "urumi"]
        if "save_b" in rules_on:
            y = next((m for m in combat.living(run["party"]) if m["cid"] == "yuuma"), None)
            if (y and y["cd"] == 0 and run["b"] < y["b_cost"]
                    and len(combat.living(run["battle"]["foes"])) >= 2):
                rest = [m for m in rest if m is y or s.heal_kind(m["cid"])]
                u = None
        if u is not None:
            foes = combat.living(run["battle"]["foes"])
            alive = combat.living(run["party"])
            healer = any(s.heal_kind(m["cid"]) for m in alive)
            low = healer and any(x["hp"] < combat.max_hp(x) * 0.45 for x in alive)
            pool = [f for f in foes if f["kind"] != "boss" and not status.has(f, "stone_baby")]
            danger = len(foes) >= 2 or any(f["kind"] in ("elite", "mimic") for f in foes)
            if (pool and danger and not low and combat.spell_ready(run, u) is None
                    and run["b"] >= u["b_cost"] + (6 if healer else 0)):
                tgt = max(pool, key=lambda f: f["hp"])
                if R.battle_action(run, "spell", rng, uid=u["uid"], target=tgt["uid"]) is None:
                    return True
        return orig_try(run, rest, rng)

    def use_outside(run, rng):
        orig_outside(run, rng)
        if run["phase"] != "doors":
            return
        for m in combat.living(run["party"]):
            if m["cid"] != "kutaka" or combat.spell_ready(run, m, in_battle=False) is not None:
                continue
            if not combat.has_scout(run) or run["sanity"] <= 600:
                R.cast_outside(run, m["uid"], rng)
            return
    s.try_spell, s.use_outside = try_spell, use_outside


def job(args):
    """T.job 加上：自動玩家的補丁、規則開關、run.note 的計數、選門時放的符卡次數"""
    T.EVENTS = EVENTS
    rules_on = args[5]
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import combat, data, rules, run as R
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    if "ens_two" in rules_on:
        rules.ENSEMBLES["beast_realm"] = {**rules.ENSEMBLES["beast_realm"], "members": ("saki", "yuuma")}
    if "ens_no_dmg" in rules_on:
        orig_cast = combat.cast

        def cast(run, uid, target_uid, rng):
            u = combat.find_unit(run, uid)
            sp = data.spells().get(u["cid"]) if u else None
            if not sp or u["cid"] not in DMG_KEYS or combat.ensemble_mult(run, sp) == 1:
                return orig_cast(run, uid, target_uid, rng)
            k, saved = combat.ensemble_mult(run, sp), sp["tiers"]
            sp["tiers"] = [{key: (v / k if key in DMG_KEYS[u["cid"]] else v) for key, v in t.items()} for t in saved]
            try:
                return orig_cast(run, uid, target_uid, rng)
            finally:
                sp["tiers"] = saved
        combat.cast = cast
    # 自動玩家的模組是 T.job 裡面才載入的 ➔ 攔 spec_from_file_location，載入完馬上補
    orig_sffl = importlib.util.spec_from_file_location

    def sffl(name, *a, **k):
        spec = orig_sffl(name, *a, **k)
        if name == "ura_sim_spells":
            orig_exec = spec.loader.exec_module

            def exec_module(mod):
                orig_exec(mod)
                patch_player(mod, rules_on)
            spec.loader.exec_module = exec_module
        return spec
    importlib.util.spec_from_file_location = sffl
    cnt = {k: 0 for k in NOTES}
    orig_note = R.note

    def note(run, text):
        for k, key in NOTES.items():
            if key in text:
                cnt[k] += 1
        return orig_note(run, text)
    R.note = note
    orig_outside = R.cast_outside

    def cast_outside(run, uid, rng):   # 選門時放的符卡 (久侘歌、荷取) 不經過 battle_action，另外數
        why = orig_outside(run, uid, rng)
        if why is None:
            cnt["outside_cast"] = cnt.get("outside_cast", 0) + 1
        return why
    R.cast_outside = cast_outside
    res = T.job(args)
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
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]   # 靈夢隊換靈夢
DT = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]     # 強隊換補師
TEAMS = {
    # 對照
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·米斯蒂婭SR": T.TEAMS["A·米斯蒂婭SR"],
    "A·小町SR": A(("komachi", "SR", M)),
    "A·荷取SR": A(("nitori", "SR", M)),
    "A·秋靜葉SR": A(("shizuha", "SR", M)),
    "A·愛麗絲SR": A(("alice", "SR", M)),
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·莉格露SR": T.TEAMS["C·莉格露SR"],
    "C·夢月SR": C(("mugetsu", "SR", M)),
    "C·里香SR": C(("rika", "SR", M)),
    "C·椛SR": C(("momiji", "SR", M)),
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "G·雛SR": G(("hina", "SR", M)),
    "G·慧音UR": G(("keine", "UR", M)),
    "D 強隊 芙蘭UR": T.TEAMS["D 強隊 芙蘭UR"],
    "D·妖夢UR": T.TEAMS["D·妖夢UR"],
    "D·幽幽子UR": T.TEAMS["D·幽幽子UR"],
    "D·神奈子UR": D(("kanako", "UR", S)),
    "D·萃香UR": D(("suika", "UR", S)),
    "DT·愛麗絲UR (芙蘭UR/夢子SSR/愛麗絲UR)": DT(("alice", "UR", S)),
    "DT·早苗UR (芙蘭UR/夢子SSR/早苗UR)": DT(("sanae", "UR", S)),
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·幽幽子LR": T.TEAMS["E·幽幽子LR"],
    "E·神奈子LR": E(("kanako", "LR", U)),
    "B 全體隊 琪露諾SR": T.TEAMS["B 全體隊 琪露諾SR"],
    "B·幽幽子SSR": T.TEAMS["B·幽幽子SSR"],
    "B·萃香SSR": B(("suika", "SSR", M)),
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·荷取UR": RT(("nitori", "UR", S)),
    # 🧭 嚮導：瓔花 (R～SSR)、久侘歌 (SR～UR)
    "A·瓔花SR": A(("eika", "SR", M)),
    "A·瓔花SSR": A(("eika", "SSR", M)),
    "A·久侘歌SR": A(("kutaka", "SR", M)),
    "R·久侘歌UR": RT(("kutaka", "UR", S)),
    # 🔍 斥候：潤美 (R～SSR)、八千慧 (SR～UR)
    "C·潤美SR": C(("urumi", "SR", M)),
    "C·潤美SSR": C(("urumi", "SSR", M)),
    "C·八千慧SR": C(("yachie", "SR", M)),
    "C·八千慧UR": C(("yachie", "UR", M)),
    # 🛡️ 守護者：磨弓 (SR～UR)
    "G·磨弓SR": G(("mayumi", "SR", M)),
    "G·磨弓UR": G(("mayumi", "UR", M)),
    # 💚 輔助：袿姬 (SSR～LR，沒有回血)
    "A·袿姬SSR": A(("keiki", "SSR", M)),
    "DT·袿姬UR (芙蘭UR/夢子SSR/袿姬UR)": DT(("keiki", "UR", S)),
    # ⚔️ 攻擊手：早鬼、尤魔 (SSR～LR)
    "D·早鬼UR": D(("saki", "UR", S)),
    "D·尤魔UR": D(("yuuma", "UR", S)),
    "E·早鬼LR": E(("saki", "LR", U)),
    "E·尤魔LR": E(("yuuma", "LR", U)),
    "B·早鬼SSR": B(("saki", "SSR", M)),
    "B·尤魔SSR": B(("yuuma", "SSR", M)),
    # 🏺 埴輪兵團 (袿姬 + 磨弓)
    "H 埴輪 魔理沙SR/磨弓SR/袿姬SSR 0.65": [("marisa", "SR", M), ("mayumi", "SR", M), ("keiki", "SSR", M)],
    "H·對照 魔理沙SR/美鈴SR/袿姬SSR 0.65": [("marisa", "SR", M), ("meiling", "SR", M), ("keiki", "SSR", M)],
    "H2 埴輪 芙蘭UR/磨弓UR/袿姬UR 0.9": [("flandre", "UR", S), ("mayumi", "UR", S), ("keiki", "UR", S)],
    "H2·對照 芙蘭UR/夢子SSR/袿姬UR 0.9": DT(("keiki", "UR", S)),
    # 🔱 畜生界三巨頭 (八千慧 + 早鬼 + 尤魔；斥候排最後，不然八千慧把 B 點用光)
    "Z 三巨頭 尤魔SSR/早鬼SSR/八千慧SR 0.65": [("yuuma", "SSR", M), ("saki", "SSR", M), ("yachie", "SR", M)],
    "Z2 三巨頭 尤魔UR/早鬼UR/八千慧UR 0.9": [("yuuma", "UR", S), ("saki", "UR", S), ("yachie", "UR", S)],
    "Z3 三巨頭 尤魔LR/早鬼LR/八千慧UR 1.0": [("yuuma", "LR", U), ("saki", "LR", U), ("yachie", "UR", U)],
    "Z2·對照 芙蘭UR/妖夢UR/鈴仙UR 0.9": [("flandre", "UR", S), ("youmu", "UR", S), ("reisen", "UR", S)],
    "Z3·對照 芙蘭LR/蕾米莉亞LR/鈴仙UR 1.0": [("flandre", "LR", U), ("remilia", "LR", U), ("reisen", "UR", U)],
    "Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9": [("sanae", "UR", S), ("kanako", "UR", S), ("suwako", "UR", S)],
    "Z2b 尤魔UR/早鬼UR/大妖精SR 0.9": [("yuuma", "UR", S), ("saki", "UR", S), ("daiyousei", "SR", S)],
    "Z3b 尤魔LR/早鬼LR/大妖精SR 1.0": [("yuuma", "LR", U), ("saki", "LR", U), ("daiyousei", "SR", U)],
    # 🏳️ 失去鬥志 + 全體弱化・ATK 相加 (芙蘭UR/露米婭SSR/八千慧UR)
    "S 芙蘭UR/露米婭SSR/八千慧UR 0.9": [("flandre", "UR", S), ("rumia", "SSR", S), ("yachie", "UR", S)],
}
AOE = ["B·尤魔SSR", "D·尤魔UR", "E·尤魔LR", "B·早鬼SSR", "D·早鬼UR", "Z2 三巨頭 尤魔UR/早鬼UR/八千慧UR 0.9"]
DEEP = ["E 頂尖 神綺LR", "E·早鬼LR", "E·尤魔LR", "Z3 三巨頭 尤魔LR/早鬼LR/八千慧UR 1.0", "Z3·對照 芙蘭LR/蕾米莉亞LR/鈴仙UR 1.0"]
RULE_VARIANTS = [   # (規則, 隊伍)：跟照常那一格同一個 seed
    ("no_ensemble", ["H 埴輪 魔理沙SR/磨弓SR/袿姬SSR 0.65", "H2 埴輪 芙蘭UR/磨弓UR/袿姬UR 0.9",
                     "Z 三巨頭 尤魔SSR/早鬼SSR/八千慧SR 0.65", "Z2 三巨頭 尤魔UR/早鬼UR/八千慧UR 0.9",
                     "Z3 三巨頭 尤魔LR/早鬼LR/八千慧UR 1.0"]),
    ("ens_no_dmg", ["Z 三巨頭 尤魔SSR/早鬼SSR/八千慧SR 0.65", "Z2 三巨頭 尤魔UR/早鬼UR/八千慧UR 0.9",
                    "Z3 三巨頭 尤魔LR/早鬼LR/八千慧UR 1.0"]),
    ("ens_two", ["Z2b 尤魔UR/早鬼UR/大妖精SR 0.9", "Z3b 尤魔LR/早鬼LR/大妖精SR 1.0"]),
    ("save_b", ["Z 三巨頭 尤魔SSR/早鬼SSR/八千慧SR 0.65", "Z2 三巨頭 尤魔UR/早鬼UR/八千慧UR 0.9",
                "Z3 三巨頭 尤魔LR/早鬼LR/八千慧UR 1.0", "D·尤魔UR"]),
    (("save_b", "no_ensemble"), ["Z 三巨頭 尤魔SSR/早鬼SSR/八千慧SR 0.65", "Z2 三巨頭 尤魔UR/早鬼UR/八千慧UR 0.9",
                                 "Z3 三巨頭 尤魔LR/早鬼LR/八千慧UR 1.0"]),
    (("save_b", "ens_no_dmg"), ["Z2 三巨頭 尤魔UR/早鬼UR/八千慧UR 0.9", "Z3 三巨頭 尤魔LR/早鬼LR/八千慧UR 1.0"]),
    ("elite_first", ["C 沒補師 露米婭SR", "C·夢月SR", "C·潤美SR", "C·潤美SSR", "C·八千慧UR"]),
]
OVERRIDES = [   # (隊伍, 標籤, 改法, 規則)
    ("S 芙蘭UR/露米婭SSR/八千慧UR 0.9", "八千慧改用共用的弱化・ATK (不相加)",
     {"yachie": {"effects": [{"do": "apply", "status": "debuff_atk", "to": "target", "value": "$v", "turns": 3}]}}, []),
    ("C·潤美SSR", "潤美〔1・1・1～2〕", {"urumi": {"tiers": [{"t": [1, 1]}, {"t": [1, 1]}, {"t": [1, 2]}]}}, ["elite_first"]),
    ("C·潤美SR", "潤美〔1・1・1～2〕", {"urumi": {"tiers": [{"t": [1, 1]}, {"t": [1, 1]}, {"t": [1, 2]}]}}, ["elite_first"]),
]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 只比整招不放))
    ("A·瓔花SR", "eika", "shield"),
    ("A·久侘歌SR", "kutaka", "lantern"),
    ("C·潤美SSR", "urumi", None),
    ("C·八千慧UR", "yachie", None),
    ("G·磨弓SR", "mayumi", "haniwa_repair"),
    ("A·袿姬SSR", "keiki", None),
    ("DT·袿姬UR (芙蘭UR/夢子SSR/袿姬UR)", "keiki", None),
    ("D·早鬼UR", "saki", "damage_all"),
    ("D·尤魔UR", "yuuma", "gluttony"),
]

if __name__ == "__main__":
    idx = {n: i for i, n in enumerate(TEAMS)}
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    for rule, names in RULE_VARIANTS:
        rl = list(rule) if isinstance(rule, tuple) else [rule]
        jobs += [(n, TEAMS[n], "", False, None, rl, 8, 1000 + idx[n]) for n in names]
    for n, tag, over, rules_on in OVERRIDES:
        jobs.append((f"{n} | {tag}", TEAMS[n], "", False, over, rules_on, 8, 1000 + idx[n]))
    for n, cid, drop in ABLATE:
        jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, 1000 + idx[n]))
        if drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], 8, 1000 + idx[n]))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    print(f"{len(jobs)} 格，每格 {T.N} 局", flush=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 2), max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        tag = "隨機" + (" 單BOSS也放全體" if r["aoe"] else "") \
            + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") + "".join(f" [{x}]" for x in r["rules"])
        lines.append(f"{tag:<18}{r['name']:<44} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

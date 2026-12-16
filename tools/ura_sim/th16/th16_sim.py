"""TH16 天空璋 7 位數值模擬 (2026-12-10 玩法 session 子代理)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th16/th16_sim.py [每格局數，預設 200] [輸出前綴] [只跑名字含這些字的格，逗號分隔]
結果印在畫面上，另存 tools/ura_sim/th16/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢中位、每位一局放幾次符卡 (「全部」= 全隊合計)、觸發幾次。
規則開關 (rules 欄，只在模擬裡改，不改正式資料)：
  no_ensemble    合奏關掉 (看 💃 瘋狂的背景舞者值多少)
  narumi_shield  成美的符卡當成 shield 讓自動玩家「危險時就放」(預設 explore：常識度 ≤ 600 才放，身代地藏很少用到)
  eternity_smart 愛塔妮緹只在敵人 2 隻以上時放 (預設：精英 / BOSS 一隻時也放，對 BOSS 沒用)
「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉某一段。
平行幾個行程：環境變數 SIM_WORKERS (預設 2；單獨跑時設 10)。
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th16_sim"
ONLY = [x for x in (sys.argv[3].split(",") if len(sys.argv) > 3 else []) if x]
EVENTS = {"jizo": "身代地藏：", "hold": "撐住了", "sleep": " 睡著", "stuck": "動不了", "counter": " 反擊 ",
          "ensemble": "！效果 ×", "bpoint": "🙏 B 點"}
NOTES = {"end_sanity": "常識度歸零", "end_wipe": "全隊倒下"}


def job(args):
    """T.job 加上：no_ensemble / narumi_shield / eternity_smart 規則、run.note 的計數"""
    T.EVENTS = EVENTS
    rules_on = args[5]
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import combat, data, rules, run as R
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    if "narumi_shield" in rules_on:
        data.spells()["narumi"] = {**data.spells()["narumi"], "kind": "shield"}
    if "eternity_smart" in rules_on:
        orig_ready = combat.spell_ready

        def spell_ready(run, u, in_battle=True):
            if (in_battle and u["cid"] == "eternity" and run.get("battle")
                    and len(combat.living(run["battle"]["foes"])) < 2):
                return "只剩一隻 (模擬：不放)"
            return orig_ready(run, u, in_battle)
        combat.spell_ready = spell_ready
    cnt = {k: 0 for k in NOTES}
    orig_note = R.note

    def note(run, text):
        for k, key in NOTES.items():
            if key in text:
                cnt[k] += 1
        return orig_note(run, text)
    R.note = note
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
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]     # 靈夢隊換嚮導
DG = lambda x: [("flandre", "UR", S), x, ("daiyousei", "SR", S)]      # 強隊換守護者
DS = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]        # 強隊換補師
TEAMS = {
    # 🔍 斥候 SR 0.65 (魔理沙 SR / 美鈴 SR / ?，沒補師)
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·鈴仙SR": T.TEAMS["C·鈴仙SR"],
    "C·椛SR": C(("momiji", "SR", M)),
    "C·愛塔妮緹SR": C(("eternity", "SR", M)),
    "C·愛塔妮緹SSR": C(("eternity", "SSR", M)),
    # 🛡️ 守護者 SR 0.65 (魔理沙 SR / ? / 大妖精 SR)
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "G·艾莉SR": G(("elly", "SR", M)),
    "G·合歡SR": G(("nemuno", "SR", M)),
    "G·合歡SSR": G(("nemuno", "SSR", M)),
    "G·阿吽SR": G(("aunn", "SR", M)),
    # 🛡️ 守護者 高階 0.9 (芙蘭 UR / ? / 大妖精 SR)
    "D 強隊 芙蘭UR (夢子SSR)": T.TEAMS["D 強隊 芙蘭UR"],
    "DG·慧音UR": DG(("keine", "UR", S)),
    "DG·幽香UR": DG(("yuuka", "UR", S)),
    "DG·合歡SSR": DG(("nemuno", "SSR", S)),
    "DG·阿吽UR": DG(("aunn", "UR", S)),
    # 🧭 嚮導 SR 0.65 (魔理沙 SR / 美鈴 SR / ?，換掉大妖精 ➔ 沒補師)
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·小町SR": A(("komachi", "SR", M)),
    "A·荷取SR": A(("nitori", "SR", M)),
    "A·成美SR": A(("narumi", "SR", M)),
    "A·里乃SR": A(("satono", "SR", M)),
    # 🧭 嚮導 UR 0.9 (靈夢隊：? / 美鈴 SSR / 大妖精 SR)
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·紫UR": RT(("yukari", "UR", S)),
    "R·荷取UR": RT(("nitori", "UR", S)),
    "R·成美UR": RT(("narumi", "UR", S)),
    "R·里乃UR": RT(("satono", "UR", S)),
    # 💚 輔助 SR 0.65 (魔理沙 SR / 美鈴 SR / ?)
    "A·雪與舞SR": T.TEAMS["A·雪與舞SR"],
    "A·永琳SSR": T.TEAMS["A·永琳SSR"],
    "A·早苗SR": A(("sanae", "SR", M)),
    "A·舞SR": A(("teireida_mai", "SR", M)),
    "A·舞UR": A(("teireida_mai", "UR", M)),
    # 💚 強隊換補師 0.9 (芙蘭 UR / 夢子 SSR / ?)
    "DS·永琳UR": DS(("eirin", "UR", S)),
    "DS·早苗UR": DS(("sanae", "UR", S)),
    "DS·舞UR": DS(("teireida_mai", "UR", S)),
    # ⚔️ 攻擊手
    "D·幽幽子UR": T.TEAMS["D·幽幽子UR"],
    "D·神奈子UR": D(("kanako", "UR", S)),
    "D·隱岐奈UR": D(("okina", "UR", S)),
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·幽幽子LR": T.TEAMS["E·幽幽子LR"],
    "E·隱岐奈LR": E(("okina", "LR", U)),
    "B·幽幽子SSR": T.TEAMS["B·幽幽子SSR"],
    "B·神奈子SSR": B(("kanako", "SSR", M)),
    "B·隱岐奈SSR": B(("okina", "SSR", M)),
    # 💃 瘋狂的背景舞者 (里乃、舞)
    "W 背景舞者 魔理沙SR/里乃SR/舞SR 0.65": [("marisa", "SR", M), ("satono", "SR", M), ("teireida_mai", "SR", M)],
    "W·對照 魔理沙SR/露易絲SR/舞SR 0.65": [("marisa", "SR", M), ("luize", "SR", M), ("teireida_mai", "SR", M)],
    "W2 背景舞者 芙蘭UR/里乃UR/舞UR 0.9": [("flandre", "UR", S), ("satono", "UR", S), ("teireida_mai", "UR", S)],
    "W2·對照 芙蘭UR/荷取UR/舞UR 0.9": [("flandre", "UR", S), ("nitori", "UR", S), ("teireida_mai", "UR", S)],
    "W3 後戶 隱岐奈LR/里乃UR/舞UR 1.0": [("okina", "LR", U), ("satono", "UR", U), ("teireida_mai", "UR", U)],
    # ⭐ 天空璋隊
    "T 天空璋 隱岐奈UR/阿吽UR/舞UR 0.9": [("okina", "UR", S), ("aunn", "UR", S), ("teireida_mai", "UR", S)],
    "T2 天空璋 隱岐奈LR/阿吽UR/成美UR 1.0": [("okina", "LR", U), ("aunn", "UR", U), ("narumi", "UR", U)],
}
AOE = ["D·幽幽子UR", "D·神奈子UR", "D·隱岐奈UR", "B·幽幽子SSR", "B·神奈子SSR", "B·隱岐奈SSR"]
DEEP = ["E 頂尖 神綺LR", "E·幽幽子LR", "E·隱岐奈LR", "W3 後戶 隱岐奈LR/里乃UR/舞UR 1.0", "T2 天空璋 隱岐奈LR/阿吽UR/成美UR 1.0"]
RULE_VARIANTS = [   # (規則, 隊伍)：跟照常同一個 seed，只差規則
    ("no_ensemble", ["W 背景舞者 魔理沙SR/里乃SR/舞SR 0.65", "W2 背景舞者 芙蘭UR/里乃UR/舞UR 0.9", "W3 後戶 隱岐奈LR/里乃UR/舞UR 1.0"]),
    ("narumi_shield", ["A·成美SR", "R·成美UR", "T2 天空璋 隱岐奈LR/阿吽UR/成美UR 1.0"]),
    ("eternity_smart", ["C·愛塔妮緹SR", "C·愛塔妮緹SSR"]),
]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 只比整招不放))
    ("C·愛塔妮緹SR", "eternity", None),
    ("G·合歡SR", "nemuno", "counter"),
    ("G·阿吽SR", "aunn", "shield"),
    ("A·成美SR", "narumi", "migawari_jizo"),
    ("R·成美UR", "narumi", "migawari_jizo"),
    ("R·里乃UR", "satono", "b_point"),
    ("A·舞SR", "teireida_mai", "buff_atk"),
    ("D·隱岐奈UR", "okina", "debuff_atk"),
]

if __name__ == "__main__":
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    for rule, names in RULE_VARIANTS:
        jobs += [(n, TEAMS[n], "", False, None, [rule], 8, 1000 + list(TEAMS).index(n)) for n in names]
    for n, cid, drop in ABLATE:
        seed = 1000 + list(TEAMS).index(n)   # 跟上面照常那一格同一個 seed
        jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], 8, seed))
    if ONLY:
        jobs = [j for j in jobs if any(k in j[0] for k in ONLY)]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    print(f"{len(jobs)} 格 × {T.N} 局", flush=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 2), max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        tag = ("單BOSS也放全體" if r["aoe"] else "隨機") + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") \
            + "".join(f" [{x}]" for x in r["rules"])
        lines.append(f"{tag:<18}{r['name']:<44} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

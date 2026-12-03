"""TH10 風神錄 8 位 + 萃香數值模擬 (2026-12-03)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th10/th10_sim.py [每格局數，預設 200] [輸出前綴]
結果印在畫面上，另存 tools/ura_sim/th10/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢中位、每位一局放幾次符卡 (「全部」= 全隊合計)、新機制觸發幾次。
規則開關 (rules 欄)：no_ensemble = 合奏關掉 (看秋之姊妹 / 守矢一家值多少)。
「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉新機制那一段。
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th10_sim"
EVENTS = {"bpoint": "🙏 B 點", "drop": "料理素材 ×", "ensemble": "！效果 ×", "counter": "反彈"}
NOTES = {"camo": "光學迷彩：悄悄繞過", "end_sanity": "常識度歸零", "end_wipe": "全隊倒下"}   # 一局怎麼結束的也從 note 數


def job(args):
    """T.job 加上：no_ensemble 規則、run.note 的計數 (光學迷彩繞過幾場)"""
    T.EVENTS = EVENTS
    rules_on = args[5]
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import rules, run as R
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    cnt = {k: 0 for k in NOTES}
    orig_note = R.note

    def note(run, text):
        for k, key in NOTES.items():
            if key in text:
                cnt[k] += 1
        return orig_note(run, text)
    R.note = note
    orig_outside = R.cast_outside

    def cast_outside(run, uid, rng):   # 選門時放的符卡 (荷取) 不經過 battle_action，另外數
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
TEAMS = {
    # 對照
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·雪與舞SR": T.TEAMS["A·雪與舞SR"],
    "A·莉莉SR": T.TEAMS["A·莉莉SR"],
    "A·永琳SSR": T.TEAMS["A·永琳SSR"],
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·小町SR": A(("komachi", "SR", M)),
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·莉格露SR": T.TEAMS["C·莉格露SR"],
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "D 強隊 芙蘭UR": T.TEAMS["D 強隊 芙蘭UR"],
    "D·妖夢UR": T.TEAMS["D·妖夢UR"],
    "D·幽幽子UR": T.TEAMS["D·幽幽子UR"],
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·幽幽子LR": T.TEAMS["E·幽幽子LR"],
    "B 全體隊 琪露諾SR": T.TEAMS["B 全體隊 琪露諾SR"],
    "B·幽幽子SSR": T.TEAMS["B·幽幽子SSR"],
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    # 💚 輔助 (換掉大妖精；秋靜葉 SR = 她的最高檔、秋穰子 SR = 中間、早苗 SR = 最低)
    "A·秋靜葉SR": A(("shizuha", "SR", M)),
    "A·秋穰子SR": A(("minoriko", "SR", M)),
    "A·早苗SR": A(("sanae", "SR", M)),
    "A·早苗UR": A(("sanae", "UR", M)),
    "D·早苗UR (芙蘭UR/夢子SSR/早苗UR)": [("flandre", "UR", S), ("yumeko", "SSR", S), ("sanae", "UR", S)],
    "D·永琳UR (芙蘭UR/夢子SSR/永琳UR)": [("flandre", "UR", S), ("yumeko", "SSR", S), ("eirin", "UR", S)],
    "D·雪與舞SR (芙蘭UR/夢子SSR/雪與舞SR)": [("flandre", "UR", S), ("yumeko", "SSR", S), ("yuki_mai", "SR", S)],
    # 🛡️ 守護者
    "G·雛SR": G(("hina", "SR", M)),
    # 🧭 嚮導
    "A·荷取SR": A(("nitori", "SR", M)),
    "R·荷取UR": RT(("nitori", "UR", S)),
    # 🔍 斥候
    "C·椛SR": C(("momiji", "SR", M)),
    # ⚔️ 攻擊手
    "D·神奈子UR": D(("kanako", "UR", S)),
    "D·諏訪子UR": D(("suwako", "UR", S)),
    "D·萃香UR": D(("suika", "UR", S)),
    "E·神奈子LR": E(("kanako", "LR", U)),
    "E·諏訪子LR": E(("suwako", "LR", U)),
    "E·萃香LR": E(("suika", "LR", U)),
    "B·神奈子SSR": B(("kanako", "SSR", M)),
    "B·萃香SSR": B(("suika", "SSR", M)),
    # 🍂 秋之姊妹 / ⛩️ 守矢一家
    "K 秋之姊妹 魔理沙SR/秋靜葉SR/秋穰子SR": [("marisa", "SR", M), ("shizuha", "SR", M), ("minoriko", "SR", M)],
    "K·對照 魔理沙SR/秋靜葉SR/大妖精SR": [("marisa", "SR", M), ("shizuha", "SR", M), ("daiyousei", "SR", M)],
    "Y 守矢 早苗SR/神奈子SSR/諏訪子SSR 0.65": [("sanae", "SR", M), ("kanako", "SSR", M), ("suwako", "SSR", M)],
    "Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9": [("sanae", "UR", S), ("kanako", "UR", S), ("suwako", "UR", S)],
    "Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0": [("sanae", "UR", U), ("kanako", "LR", U), ("suwako", "LR", U)],
    "Y·對照 早苗UR/芙蘭UR/妖夢UR 0.9": [("sanae", "UR", S), ("flandre", "UR", S), ("youmu", "UR", S)],
    # 🌀 山 (妖怪之山主題的隊)
    "M 妖怪之山 椛SR/荷取SR/雛SR": [("momiji", "SR", M), ("nitori", "SR", M), ("hina", "SR", M)],
}
MOUNTAIN = ["A 一般隊 魔理沙SR (大妖精SR)", "D 強隊 芙蘭UR", "E 頂尖 神綺LR", "D·神奈子UR", "D·諏訪子UR", "D·萃香UR",
            "A·早苗SR", "G·雛SR", "A·荷取SR", "C·椛SR", "Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9"]
AOE = ["B 全體隊 琪露諾SR", "B·神奈子SSR", "B·萃香SSR", "D·神奈子UR", "D·萃香UR", "E·萃香LR"]
DEEP = ["E 頂尖 神綺LR", "E·神奈子LR", "E·諏訪子LR", "E·萃香LR", "Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0"]
ENSEMBLE_OFF = ["K 秋之姊妹 魔理沙SR/秋靜葉SR/秋穰子SR", "Y 守矢 早苗SR/神奈子SSR/諏訪子SSR 0.65",
                "Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9", "Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0"]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 只比整招不放))
    ("A·秋靜葉SR", "shizuha", None),
    ("A·秋穰子SR", "minoriko", "drop_mult"),
    ("A·早苗SR", "sanae", "buff_atk"),
    ("G·雛SR", "hina", "misfortune_wheel"),
    ("A·荷取SR", "nitori", "camo"),
    ("C·椛SR", "momiji", "lantern"),
    ("D·神奈子UR", "kanako", "b_point"),
    ("Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9", "kanako", "b_point"),
    ("D·諏訪子UR", "suwako", "tatari"),
    ("D·萃香UR", "suika", "drunk"),
    ("B·萃香SSR", "suika", "drunk"),
]

if __name__ == "__main__":
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "mountain", False, None, [], 8, 2000 + i) for i, n in enumerate(MOUNTAIN)]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    jobs += [(n, TEAMS[n], "", False, None, ["no_ensemble"], 8, 1000 + list(TEAMS).index(n)) for n in ENSEMBLE_OFF]
    for n, cid, drop in ABLATE:
        seed = 1000 + list(TEAMS).index(n)   # 跟上面照常那一格同一個 seed
        jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], 8, seed))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=10, max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        tag = ("妖怪之山" if r["theme"] == "mountain" else "隨機") + (" 單BOSS也放全體" if r["aoe"] else "") \
            + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") + "".join(f" [{x}]" for x in r["rules"])
        lines.append(f"{tag:<18}{r['name']:<44} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

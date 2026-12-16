"""TH10.5 緋想天 (衣玖、天子) + TH11 地靈殿 8 位數值模擬 (2026-12-10，玩法 session 子代理)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th11/th11_sim.py [每格局數，預設 200] [輸出前綴] [--only=關鍵字,關鍵字]
結果印在畫面上，另存 tools/ura_sim/th11/out/<前綴>_out.json / .txt (不要 commit)。補跑幾格時要給別的前綴，不然會蓋掉完整那份。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢中位、每位一局放幾次符卡 (「全部」= 全隊合計)、新機制觸發幾次、誰倒下幾次。
規則開關 (rules 欄)：
  no_ensemble  合奏全部關掉 (看緋想天二人組 / 古明地姊妹 / 灼熱地獄的好友值多少)
  orin_buff    燐的符卡 kind 改 buff (自動玩家有危險就放；預設 explore = 常識度 600 以下才放，跟小町一樣)
  koishi_84    戀的基礎數值 78 / 31 / 8 ➔ 84 / 31 / 8.4 (2026-12-16 補跑：沒有守護者的 LR 隊裡戀偏低)
  orin_106     燐的基礎數值 98 / 19.5 / 11.8 ➔ 106 / 19.5 / 11.8 (2026-12-16 補跑：沒有守護者的隊裡燐比小町低)
「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉某一段。
平行幾個行程：環境變數 SIM_WORKERS (預設 2；單獨跑時設 10)。
"""
import copy
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "th11_sim"
ONLY = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")), "")
EVENTS = {"recall": "🧠 想起", "ensemble": "！效果 ×", "rekindle": "死灰復燃：", "revive": "復活了", "hold": "撐住了",
          "stun": "動不了", "counter": "反擊", "dodge": "閃開了"}
RECALL_RE = re.compile(r"🧠 想起：(.+?)的「")
DOWN_RE = re.compile(r"💀 (.+) 倒下了")


def job(args):
    """T.job 加上：no_ensemble / orin_buff 規則、覺想起了誰、誰倒下幾次"""
    T.EVENTS = EVENTS
    rules_on = args[5]
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import combat, data, rules
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    if "orin_buff" in rules_on:
        sp = data.spells()
        sp["orin"] = {**copy.deepcopy(sp["orin"]), "kind": "buff"}
    stats = {"koishi_84": ("koishi", {"hp": 84, "atk": 31, "def": 8.4}), "orin_106": ("orin", {"hp": 106, "atk": 19.5, "def": 11.8})}
    for key, (cid, base) in stats.items():   # 改基礎數值 (只改這個行程)
        if key in rules_on:
            orig_chars = data.characters

            def chars(orig=orig_chars, cid=cid, base=base):
                out = orig()
                out[cid]["base"] = dict(base)
                return out
            data.characters = chars
    cnt = {}
    orig_log = combat._log

    def log(run, text):
        m = RECALL_RE.search(text)
        if m:
            k = f"想起:{m.group(1)}"
            cnt[k] = cnt.get(k, 0) + 1
        m = DOWN_RE.search(text)
        if m:
            k = f"倒下:{m.group(1)}"
            cnt[k] = cnt.get(k, 0) + 1
        return orig_log(run, text)
    combat._log = log
    res = T.job(args)
    for k, v in sorted(cnt.items()):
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
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]       # 靈夢隊換靈夢 (嚮導 UR)
DS = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]          # 強隊換補師 0.9
GT = lambda x: [("flandre", "UR", S), x, ("daiyousei", "SR", S)]        # 強隊換守護者 0.9
GE = lambda x: [("shinki", "LR", U), x, ("daiyousei", "SR", U)]         # 頂尖 + 守護者 1.0
N = lambda x: [x, ("rumia", "SR", M), ("daiyousei", "SR", M)]           # 沒有守護者 (攻擊手 / 斥候 / 補師)
TEAMS = {
    # ---- 對照 ----
    "A 一般隊 魔理沙SR/美鈴SR/大妖精SR": A(("daiyousei", "SR", M)),
    "A·早苗SR": A(("sanae", "SR", M)),
    "A·早苗UR": A(("sanae", "UR", M)),
    "A·小町SR": A(("komachi", "SR", M)),
    "DS 強隊 芙蘭UR/夢子SSR/大妖精SR": DS(("daiyousei", "SR", S)),
    "DS·早苗UR": DS(("sanae", "UR", S)),
    "DS·永琳UR": DS(("eirin", "UR", S)),
    "C 沒補師 魔理沙SR/美鈴SR/露米婭SR": C(("rumia", "SR", M)),
    "C·莉格露SR": C(("wriggle", "SR", M)),
    "C·椛SR": C(("momiji", "SR", M)),
    "C·梅蒂欣SR": C(("medicine", "SR", M)),
    "G·美鈴SR": G(("meiling", "SR", M)),
    "G·慧音SR": G(("keine", "SR", M)),
    "G·夢子SR": G(("yumeko", "SR", M)),
    "G·蕾蒂SR": G(("letty", "SR", M)),
    "G·幽香SSR": G(("yuuka", "SSR", M)),
    "GT 強隊換守護者 夢子SSR": GT(("yumeko", "SSR", S)),
    "GT·幽香UR": GT(("yuuka", "UR", S)),
    "GE 頂尖 神綺LR/夢子SSR/大妖精SR": GE(("yumeko", "SSR", U)),
    "GE·幽香LR": GE(("yuuka", "LR", U)),
    "D 強隊 芙蘭UR/夢子SSR/大妖精SR": D(("flandre", "UR", S)),
    "D·魔理沙UR": D(("marisa", "UR", S)),
    "D·幽幽子UR": D(("yuyuko", "UR", S)),
    "D·萃香UR": D(("suika", "UR", S)),
    "E 頂尖 神綺LR/蕾米LR/大妖精SR": E(("shinki", "LR", U)),
    "E·幽幽子LR": E(("yuyuko", "LR", U)),
    "E·萃香LR": E(("suika", "LR", U)),
    "B 全體隊 琪露諾SR/美鈴SR/雪與舞SR": B(("cirno", "SR", M)),
    "B·幽幽子SSR": B(("yuyuko", "SSR", M)),
    "B·萃香SSR": B(("suika", "SSR", M)),
    "R 靈夢隊 靈夢UR/美鈴SSR/大妖精SR": RT(("reimu", "UR", S)),
    "R·小町UR": RT(("komachi", "UR", S)),
    "N 沒守護者 魔理沙SR/露米婭SR/大妖精SR": N(("marisa", "SR", M)),
    # ---- 💚 輔助：衣玖 (SR～UR)、覺 (SR～UR) ----
    "A·衣玖SR": A(("iku", "SR", M)),
    "A·衣玖UR": A(("iku", "UR", M)),
    "DS·衣玖UR": DS(("iku", "UR", S)),
    "A·覺SR": A(("satori", "SR", M)),
    "A·覺UR": A(("satori", "UR", M)),
    "DS·覺UR": DS(("satori", "UR", S)),
    # 覺 + 補師 / 強化型 (第三位換成覺 vs 換成別的)
    "S1 補師 魔理沙SR/大妖精SR/覺SR": [("marisa", "SR", M), ("daiyousei", "SR", M), ("satori", "SR", M)],
    "S1·對照 魔理沙SR/大妖精SR/美鈴SR": [("marisa", "SR", M), ("daiyousei", "SR", M), ("meiling", "SR", M)],
    "S1·對照 魔理沙SR/大妖精SR/早苗SR": [("marisa", "SR", M), ("daiyousei", "SR", M), ("sanae", "SR", M)],
    "S2 補師+強化 芙蘭UR/早苗UR/覺UR": [("flandre", "UR", S), ("sanae", "UR", S), ("satori", "UR", S)],
    "S2·對照 芙蘭UR/早苗UR/夢子SSR": [("flandre", "UR", S), ("sanae", "UR", S), ("yumeko", "SSR", S)],
    "S3 強化 芙蘭UR/梅露蘭SSR/覺UR": [("flandre", "UR", S), ("merlin", "SSR", S), ("satori", "UR", S)],
    "S3·對照 芙蘭UR/梅露蘭SSR/早苗UR": [("flandre", "UR", S), ("merlin", "SSR", S), ("sanae", "UR", S)],
    "S4 衣玖 芙蘭UR/衣玖UR/覺UR": [("flandre", "UR", S), ("iku", "UR", S), ("satori", "UR", S)],
    # ---- 🛡️ 守護者：天子 (SSR～LR)、帕露西 (R～SSR) ----
    "G·天子SSR": G(("tenshi", "SSR", M)),
    "GT·天子UR": GT(("tenshi", "UR", S)),
    "GE·天子LR": GE(("tenshi", "LR", U)),
    "G·帕露西SR": G(("parsee", "SR", M)),
    "G·帕露西SSR": G(("parsee", "SSR", M)),
    # ---- 🔍 斥候：琪斯美 (N～SR)、山女 (R～SSR) ----
    "C·琪斯美SR": C(("kisume", "SR", M)),
    "C·山女SR": C(("yamame", "SR", M)),
    # ---- 🧭 嚮導：燐 (SR～UR) ----
    "A·燐SR": A(("orin", "SR", M)),
    "R·燐UR": RT(("orin", "UR", S)),
    # ---- ⚔️ 攻擊手：勇儀 (SR～UR)、空、戀 (SSR～LR) ----
    "A·勇儀SR (對照魔理沙SR)": [("yuugi", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
    "N·勇儀SR": N(("yuugi", "SR", M)),
    "D·勇儀UR": D(("yuugi", "UR", S)),
    "D·空UR": D(("utsuho", "UR", S)),
    "D·戀UR": D(("koishi", "UR", S)),
    "E·空LR": E(("utsuho", "LR", U)),
    "E·戀LR": E(("koishi", "LR", U)),
    "B·空SSR": B(("utsuho", "SSR", M)),
    "B·戀SSR": B(("koishi", "SSR", M)),
    # ---- 🎻 合奏 ----
    "Q 緋想天 天子SSR/衣玖SR/魔理沙SR": [("tenshi", "SSR", M), ("iku", "SR", M), ("marisa", "SR", M)],
    "Q2 緋想天 天子UR/衣玖UR/芙蘭UR": [("tenshi", "UR", S), ("iku", "UR", S), ("flandre", "UR", S)],
    "Q2·對照 天子UR/大妖精SR/芙蘭UR": [("tenshi", "UR", S), ("daiyousei", "SR", S), ("flandre", "UR", S)],
    "K 古明地姊妹 戀UR/夢子SSR/覺UR": [("koishi", "UR", S), ("yumeko", "SSR", S), ("satori", "UR", S)],
    "K2 古明地姊妹 戀LR/覺UR/大妖精SR": [("koishi", "LR", U), ("satori", "UR", U), ("daiyousei", "SR", U)],
    "K2·對照 戀LR/蕾米LR/大妖精SR": E(("koishi", "LR", U)),
    "H 灼熱地獄 空UR/燐UR/大妖精SR": [("utsuho", "UR", S), ("orin", "UR", S), ("daiyousei", "SR", S)],
    "H·對照 空UR/小町UR/大妖精SR": [("utsuho", "UR", S), ("komachi", "UR", S), ("daiyousei", "SR", S)],
    "H2 灼熱地獄 空LR/燐UR/大妖精SR": [("utsuho", "LR", U), ("orin", "UR", U), ("daiyousei", "SR", U)],
    "Z 地靈殿 勇儀UR/帕露西SSR/覺UR": [("yuugi", "UR", S), ("parsee", "SSR", S), ("satori", "UR", S)],
    # ---- 2026-12-16 補跑 (加在最後，前面每一格的 seed 不變)：有補師、有攻擊手的隊伍裡比輔助 (換掉守護者那一格)；緋想天二人組帶補師 ----
    "GT·衣玖UR": GT(("iku", "UR", S)),
    "GT·覺UR": GT(("satori", "UR", S)),
    "GT·梅露蘭SSR": GT(("merlin", "SSR", S)),
    "Q3 緋想天 天子UR/衣玖UR/大妖精SR": [("tenshi", "UR", S), ("iku", "UR", S), ("daiyousei", "SR", S)],
    "H3 灼熱地獄 (另一個 seed) 空UR/燐UR/大妖精SR": [("utsuho", "UR", S), ("orin", "UR", S), ("daiyousei", "SR", S)],
    "H3·對照 (另一個 seed) 空UR/小町UR/大妖精SR": [("utsuho", "UR", S), ("komachi", "UR", S), ("daiyousei", "SR", S)],
}
AOE = ["B 全體隊 琪露諾SR/美鈴SR/雪與舞SR", "B·幽幽子SSR", "B·空SSR", "B·戀SSR", "D·幽幽子UR", "D·空UR", "D·戀UR", "E·空LR", "E·戀LR"]
DEEP = ["GE 頂尖 神綺LR/夢子SSR/大妖精SR", "GE·幽香LR", "GE·天子LR", "E 頂尖 神綺LR/蕾米LR/大妖精SR",
        "E·幽幽子LR", "E·空LR", "E·戀LR", "K2 古明地姊妹 戀LR/覺UR/大妖精SR", "H2 灼熱地獄 空LR/燐UR/大妖精SR"]
ENSEMBLE_OFF = ["Q 緋想天 天子SSR/衣玖SR/魔理沙SR", "Q2 緋想天 天子UR/衣玖UR/芙蘭UR", "K 古明地姊妹 戀UR/夢子SSR/覺UR",
                "K2 古明地姊妹 戀LR/覺UR/大妖精SR", "H 灼熱地獄 空UR/燐UR/大妖精SR", "H2 灼熱地獄 空LR/燐UR/大妖精SR",
                "Q3 緋想天 天子UR/衣玖UR/大妖精SR"]
KOISHI_84 = ["E·戀LR", "D·戀UR"]   # 戀的基礎數值改 84 / 31 / 8.4 (跟照常那一格同一個 seed；E·戀LR 另外跑到第 10 區那一格的 seed)
ORIN_106 = ["H 灼熱地獄 空UR/燐UR/大妖精SR", "H3 灼熱地獄 (另一個 seed) 空UR/燐UR/大妖精SR"]   # 燐的 HP 改 106 (跟照常那一格同一個 seed)
ORIN_BUFF = ["A·燐SR", "R·燐UR", "H 灼熱地獄 空UR/燐UR/大妖精SR"]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段；None = 整招不放)。到第 10 區的隊 (DEEP) 用 DEEP 那一格的 seed、打到第 10 區
    ("A·衣玖UR", "iku", None),
    ("DS·衣玖UR", "iku", None),
    ("A·覺SR", "satori", None),
    ("DS·覺UR", "satori", None),
    ("S1 補師 魔理沙SR/大妖精SR/覺SR", "satori", None),
    ("S2 補師+強化 芙蘭UR/早苗UR/覺UR", "satori", None),
    ("S3 強化 芙蘭UR/梅露蘭SSR/覺UR", "satori", None),
    ("GE·天子LR", "tenshi", None),
    ("GE·天子LR", "tenshi", "keystone"),
    ("GT·天子UR", "tenshi", "keystone"),
    ("G·帕露西SR", "parsee", "debuff_def"),
    ("C·琪斯美SR", "kisume", "dizzy"),
    ("C·山女SR", "yamame", None),
    ("A·燐SR", "orin", "rekindle"),
    ("R·燐UR", "orin", "rekindle"),
    ("A·勇儀SR (對照魔理沙SR)", "yuugi", "taunt"),
    ("N·勇儀SR", "yuugi", "taunt"),
    ("D·勇儀UR", "yuugi", "taunt"),
    ("D·空UR", "utsuho", "burn"),
    ("D·戀UR", "koishi", "unconscious"),
    # 2026-12-16 補跑
    ("GT·衣玖UR", "iku", None),
    ("GT·覺UR", "satori", None),
    ("GT·天子UR", "tenshi", None),
    ("GE·幽香LR", "yuuka", None),   # 第 10 區：天子 LR 整招不放反而比較好，看幽香是不是一樣 (自動玩家的 B 點分配)
    ("Q3 緋想天 天子UR/衣玖UR/大妖精SR", "iku", None),   # 天子嘲諷時衣玖的反擊值多少
]

if __name__ == "__main__":
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    jobs += [(n, TEAMS[n], "", False, None, ["no_ensemble"], 8, 1000 + list(TEAMS).index(n)) for n in ENSEMBLE_OFF]
    jobs += [(n, TEAMS[n], "", False, None, ["orin_buff"], 8, 1000 + list(TEAMS).index(n)) for n in ORIN_BUFF]
    jobs += [(n, TEAMS[n], "", False, None, ["koishi_84"], 8, 1000 + list(TEAMS).index(n)) for n in KOISHI_84]
    jobs += [(n, TEAMS[n], "", False, None, ["koishi_84"], 10, 4000 + DEEP.index(n)) for n in KOISHI_84 if n in DEEP]
    jobs += [(n, TEAMS[n], "", False, None, ["orin_106"], 8, 1000 + list(TEAMS).index(n)) for n in ORIN_106]
    for n, cid, drop in ABLATE:
        if n in DEEP:
            seed, mz = 4000 + DEEP.index(n), 10
        else:
            seed, mz = 1000 + list(TEAMS).index(n), 8   # 跟上面照常那一格同一個 seed
        if drop is None:
            jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], mz, seed))
        else:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], mz, seed))
    if ONLY:
        jobs = [j for j in jobs if any(k in j[0] or k in j[5] for k in ONLY.split(","))]   # 關鍵字比隊伍名稱，或規則開關 (例 koishi_84)
    print(f"{len(jobs)} 組，每組 {T.N} 局", flush=True)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 2), max_tasks_per_child=1) as ex:
        res = list(ex.map(job, jobs))
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = []
    for r in res:
        tag = "隨機" + (" 單BOSS也放全體" if r["aoe"] else "") + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") \
            + "".join(f" [{x}]" for x in r["rules"])
        lines.append(f"{tag:<18}{r['name']:<44} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
                     + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
                     + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))

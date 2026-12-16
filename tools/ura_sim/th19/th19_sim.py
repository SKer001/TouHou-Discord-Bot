"""TH19 獸王園 5 位數值模擬 (2026-12-10)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th19/th19_sim.py [每格局數，預設 200] [輸出前綴] [--smoke]
結果印在畫面上，另存 tools/ura_sim/th19/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢中位、每位一局放幾次符卡 (「全部」= 全隊合計)、狀態 / 機制觸發幾次。
- 比法照 th10 數值表 §4：新角色換進同職業現有角色的位置 (A 一般隊換大妖精 / 嚮導位、C 沒補師換斥候位、G 換守護位、
  D 強隊換攻擊手、E 頂尖換神綺、B 全體隊換琪露諾、R 靈夢隊換靈夢)。
- 規則開關 (rules 欄)：no_ensemble = 合奏關掉 (看 🌑 地獄的主從值多少)。
- 「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉某一段。
- --smoke：每組 5 局、只跑新角色那幾格，看符卡有沒有放 (不寫檔)。
"""
import copy
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
SMOKE = "--smoke" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
PREFIX = ARGS[1] if len(ARGS) > 1 else "th19_sim"
EVENTS = {"monkey": "🐒 幫忙攻擊", "trap": "捕獸夾", "stuck": "動不了", "drain": "吸血", "no_escape": "無處可逃",
          "confuse": "攻擊了同伴", "ensemble": "！效果 ×"}   # 動不了也包括凍住；吸血也包括蕾米莉亞
NOTES = {"end_sanity": "常識度歸零", "end_wipe": "全隊倒下"}


def job(args):
    """T.job 加上：no_ensemble 規則、run.note 的計數；壞掉 (別代的檔寫到一半) 就重跑一次"""
    for attempt in range(2):
        try:
            return _job(args)
        except Exception as e:   # noqa: BLE001
            if attempt:
                return {"name": args[0], "error": repr(e), "theme": args[2] or "隨機", "aoe": args[3], "rules": args[5],
                        "max_zone": args[6], "p": {}, "pocket_med": 0, "floor_mean": 0, "casts": {}, "ev": {}, "casts_total": 0}
            time.sleep(20)


def _job(args):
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
    res = T.job(args)
    for k, v in cnt.items():
        if v:
            res["ev"][k] = round(v / T.N, 2)
    res["casts_total"] = round(sum(res["casts"].values()), 1)
    return res


def _spell(cid):
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    return data.spells()[cid]


def without(cid, drop):
    """符卡拿掉 drop 那一段 (狀態 id 或 do)；drop = "drain" ➔ 傷害照打、不吸血"""
    eff = copy.deepcopy(_spell(cid)["effects"])
    if drop == "drain":
        for e in eff:
            e.pop("drain", None)
        return {cid: {"effects": eff}}
    return {cid: {"effects": [e for e in eff if e.get("status") != drop and e["do"] != drop]}}


M, S, U = T.M, T.S, T.U
A, G, C, D, E, B = T.A, T.G, T.C, T.D, T.E, T.B
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]          # 靈夢隊換靈夢 (嚮導 UR)
DS = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]             # 強隊換補師位 (輔助高階)
TEAMS = {
    # 💚 輔助：孫美天 (R～SSR) 換大妖精 (補師) ➔ 跟增益型的梅露蘭、愛麗絲、秋靜葉比
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·梅露蘭SR": A(("merlin", "SR", M)),
    "A·愛麗絲SR": A(("alice", "SR", M)),
    "A·秋靜葉SR": A(("shizuha", "SR", M)),
    "A·美天R": A(("biten", "R", M)),
    "A·美天SR": A(("biten", "SR", M)),
    "A·美天SSR": A(("biten", "SSR", M)),
    "DS·美天SSR (芙蘭UR/夢子SSR/美天SSR)": DS(("biten", "SSR", S)),
    "DS·愛麗絲UR (芙蘭UR/夢子SSR/愛麗絲UR)": DS(("alice", "UR", S)),
    "DS·梅露蘭SSR (芙蘭UR/夢子SSR/梅露蘭SSR)": DS(("merlin", "SSR", S)),
    # 🔍 斥候：三頭慧之子 (R～SSR) 換露米婭
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·橙SR": T.TEAMS["C·橙SR"],
    "C·莉格露SR": T.TEAMS["C·莉格露SR"],
    "C·椛SR": C(("momiji", "SR", M)),
    "C·慧之子R": C(("enoko", "R", M)),
    "C·慧之子SR": C(("enoko", "SR", M)),
    "C·慧之子SSR": C(("enoko", "SSR", M)),
    # 🛡️ 守護者：天火人血槍 (SR～UR) 換美鈴
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·雛SR": G(("hina", "SR", M)),
    "G·愛麗絲(妖)SR": G(("alice_th07", "SR", M)),
    "G·血槍SR": G(("chiyari", "SR", M)),
    "G·血槍SSR": G(("chiyari", "SSR", M)),
    "G·血槍UR": G(("chiyari", "UR", M)),
    # 🧭 嚮導：豫母都日狹美 (SR～UR) 換大妖精 / 換靈夢
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·米斯蒂婭SR": T.TEAMS["A·米斯蒂婭SR"],
    "A·小町SR": A(("komachi", "SR", M)),
    "A·荷取SR": A(("nitori", "SR", M)),
    "A·日狹美SR": A(("hisami", "SR", M)),
    "A·日狹美SSR": A(("hisami", "SSR", M)),
    "A·日狹美UR": A(("hisami", "UR", M)),
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·小町UR": RT(("komachi", "UR", S)),
    "R·日狹美UR": RT(("hisami", "UR", S)),
    # ⚔️ 攻擊手：日白殘無 (SSR～LR)
    "D 強隊 芙蘭UR": T.TEAMS["D 強隊 芙蘭UR"],
    "D·妖夢UR": T.TEAMS["D·妖夢UR"],
    "D·幽幽子UR": T.TEAMS["D·幽幽子UR"],
    "D·神奈子UR": D(("kanako", "UR", S)),
    "D·映姬UR": D(("eiki", "UR", S)),
    "D·殘無UR": D(("zanmu", "UR", S)),
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·幽幽子LR": T.TEAMS["E·幽幽子LR"],
    "E·神奈子LR": E(("kanako", "LR", U)),
    "E·映姬LR": E(("eiki", "LR", U)),
    "E·殘無LR": E(("zanmu", "LR", U)),
    "B 全體隊 琪露諾SR": T.TEAMS["B 全體隊 琪露諾SR"],
    "B·幽幽子SSR": T.TEAMS["B·幽幽子SSR"],
    "B·神奈子SSR": B(("kanako", "SSR", M)),
    "B·殘無SSR": B(("zanmu", "SSR", M)),
    # 🌑 地獄的主從 (殘無、日狹美)
    "H 殘無UR/日狹美UR/大妖精SR 0.9": [("zanmu", "UR", S), ("hisami", "UR", S), ("daiyousei", "SR", S)],
    "H·對照 殘無UR/小町UR/大妖精SR 0.9": [("zanmu", "UR", S), ("komachi", "UR", S), ("daiyousei", "SR", S)],
    "H2 地獄 殘無LR/日狹美UR/血槍UR 1.0": [("zanmu", "LR", U), ("hisami", "UR", U), ("chiyari", "UR", U)],
    "H3 殘無SSR/日狹美SR/美鈴SR 0.65": [("zanmu", "SSR", M), ("hisami", "SR", M), ("meiling", "SR", M)],
}
NEW = [n for n in TEAMS if any(k in n for k in ("美天", "慧之子", "血槍", "日狹美", "殘無"))]
AOE = ["D·神奈子UR", "D·殘無UR", "B·神奈子SSR", "B·殘無SSR", "C·慧之子SR"]
DEEP = ["E 頂尖 神綺LR", "E·殘無LR", "H2 地獄 殘無LR/日狹美UR/血槍UR 1.0"]
ENSEMBLE_OFF = ["H 殘無UR/日狹美UR/大妖精SR 0.9", "H2 地獄 殘無LR/日狹美UR/血槍UR 1.0", "H3 殘無SSR/日狹美SR/美鈴SR 0.65"]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 只比整招不放))
    ("A·美天SR", "biten", None),
    ("DS·美天SSR (芙蘭UR/夢子SSR/美天SSR)", "biten", None),
    ("C·慧之子SR", "enoko", "bear_trap"),
    ("G·血槍SR", "chiyari", "drain"),
    ("G·血槍SR", "chiyari", "taunt"),
    ("A·日狹美SR", "hisami", "no_escape"),
    ("H 殘無UR/日狹美UR/大妖精SR 0.9", "hisami", "no_escape"),
    ("D·殘無UR", "zanmu", "wave_confusion"),
]


def build_jobs():
    idx = {n: i for i, n in enumerate(TEAMS)}
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    jobs += [(n, TEAMS[n], "", False, None, ["no_ensemble"], 8, 1000 + idx[n]) for n in ENSEMBLE_OFF]
    done = set()
    for n, cid, drop in ABLATE:
        seed = 1000 + idx[n]   # 跟上面照常那一格同一個 seed
        if (n, cid) not in done:
            done.add((n, cid))
            jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], 8, seed))
    return jobs


def fmt(r):
    if r.get("error"):
        return f"{'錯誤':<16}{r['name']:<44} {r['error']}"
    tag = ("隨機" if r["theme"] == "隨機" else r["theme"]) + (" 單BOSS也放全體" if r["aoe"] else "") \
        + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") + "".join(f" [{x}]" for x in r["rules"])
    return (f"{tag:<16}{r['name']:<44} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
            + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
            + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))


if __name__ == "__main__":
    t0 = time.time()
    jobs = build_jobs()
    if SMOKE:
        jobs = [j for j in jobs if j[0] in NEW and j[4] is None and not j[3] and j[6] == 8 and not j[5]]
    print(f"{len(jobs)} 組 × {T.N} 局", flush=True)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    res = []
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 2), max_tasks_per_child=1) as ex:
        for r in ex.map(job, jobs):
            res.append(r)
            print(fmt(r), flush=True)
    print(f"用了 {round((time.time() - t0) / 60, 1)} 分鐘", flush=True)
    if SMOKE:
        sys.exit(0)
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(fmt(r) for r in res) + f"\n# 每格 {T.N} 局，用了 {round((time.time() - t0) / 60, 1)} 分鐘\n")

"""TH18 虹龍洞 8 位數值模擬 (2026-12-10，玩法 session 子代理)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th18/th18_sim.py [每格局數，預設 200] [輸出前綴] [--smoke]
結果印在畫面上，另存 tools/ura_sim/th18/out/<前綴>_out.json / .txt (不要 commit)；跑的時候每一格做完就先寫進 <前綴>_partial.jsonl。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢中位 / 平均、每位一局放幾次符卡、觸發幾次。
經濟 (econ 欄，每局平均)：
  spell_money_extra  三花的賽錢 × 1.3 多出來的錢 (只算戰鬥掉的錢；寶箱、事件不算)
  mike_battles       有放三花符卡的戰鬥場數
  compass_forced     寶箱羅盤用掉幾次 (= 強制多一扇寶箱門)
  chests / chest_value  打開幾個寶箱 (不含寶箱怪) / 寶箱裡的錢 + 寶物賣價
規則開關 (rules 欄)：
  no_ensemble          合奏關掉
  duo_megumu_momoyo    🌈 月虹市場改成兩人 (龍 + 百百世；千亦不算合奏)
  duo_chimata_momoyo   🌈 月虹市場改成兩人 (千亦 + 百百世；龍不算合奏)
  (不放大傷害倍率 = 用 over 把千亦 / 百百世的 "$m" 換成那一檔的固定數字)
別的代同時在建檔：讀資料失敗 (別人的檔寫到一半) 就等 20 秒重試，最多 15 次。
"""
import copy
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
PREFIX = ARGS[1] if len(ARGS) > 1 else "th18_sim"
SMOKE = "--smoke" in sys.argv
WORKERS = 2   # 環境變數 SIM_WORKERS 可以調高 (單獨跑時設 10)
EVENTS = {"ensemble": "！效果 ×", "confuse": "攻擊了同伴", "sleep": "睡著", "stunned": "動不了", "drain": "吸血"}
TH18 = ("mike", "takane", "sannyo", "misumaru", "tsukasa", "megumu", "chimata", "momoyo")


def _job(args):
    T.EVENTS = EVENTS
    rules_on = args[5]
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data, rules, status, run as R
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    for rule, members, drop in (("duo_megumu_momoyo", ("megumu", "momoyo"), "chimata"),
                                ("duo_chimata_momoyo", ("chimata", "momoyo"), "megumu")):
        if rule in rules_on:
            rules.ENSEMBLES = {**rules.ENSEMBLES, "rainbow_market": {**rules.ENSEMBLES["rainbow_market"], "members": members}}
            sp = copy.deepcopy(data.spells()[drop])
            sp.pop("ensemble", None)
            data.spells()[drop] = sp
    econ = {"spell_money_extra": 0, "mike_battles": 0, "compass_forced": 0, "chests": 0, "chest_value": 0}
    seen_battles = set()
    prices = data.treasure_prices()
    orig_loot = R.foe_loot

    def foe_loot(run, kind, rng, money_mult=1.0):
        loot = orig_loot(run, kind, rng, money_mult)
        b = run.get("battle") or {}
        sm = b.get("spell_money", 1.0)
        if sm > 1:
            econ["spell_money_extra"] += loot["money"] * (1 - 1 / sm)
            if id(b) not in seen_battles:
                seen_battles.add(id(b))
                econ["mike_battles"] += 1
        return loot
    R.foe_loot = foe_loot
    orig_consume = status.consume_flag

    def consume_flag(u, flag):
        ok = orig_consume(u, flag)
        if ok and flag == "force_chest":
            econ["compass_forced"] += 1
        return ok
    status.consume_flag = consume_flag
    orig_open = R.open_chest

    def open_chest(run, rng, force=False):
        room = run.get("room") or {}
        was = room.get("opened")
        why = orig_open(run, rng, force)
        if why is None and not was and not room.get("mimic") and room.get("loot"):
            econ["chests"] += 1
            lo = room["loot"]
            econ["chest_value"] += lo.get("money", 0) + sum(prices.get(t["rarity"], 0) for t in lo.get("treasures", []))
        return why
    R.open_chest = open_chest
    runs = []
    orig_new = R.new_run

    def new_run(*a, **kw):
        r = orig_new(*a, **kw)
        runs.append(r)
        return r
    R.new_run = new_run
    res = T.job(args)
    res["pocket_mean"] = round(sum(r["pocket"] for r in runs) / max(1, len(runs)))
    res["treasure_mean"] = round(sum(prices.get(t["rarity"], 0) for r in runs for t in r["bag"]["treasures"]) / max(1, len(runs)))
    res["econ"] = {k: round(v / T.N, 2) for k, v in econ.items()}
    res["casts_total"] = round(sum(res["casts"].values()), 1)
    return res


def _preflight():
    """先把符卡 / 狀態讀進快取 (之後整局都用快取，別的代再改檔也不影響這一格)"""
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    data.reload()
    sp, st, ch = data.spells(), data.statuses(), data.characters()
    missing = [c for c in TH18 if c not in sp or c not in ch]
    if missing:
        raise KeyError(f"TH18 資料不齊 {missing}")
    for cid in TH18:
        for e in sp[cid].get("effects", []):
            if e.get("status") and e["status"] not in st:
                raise KeyError(f"狀態 {e['status']} 不存在")


def job(args):
    """讀資料失敗 (別的代的檔寫到一半、id 撞到) 就等一下重試；資料讀好之後的錯誤不重試 (那是真的有問題)"""
    last = ""
    for _ in range(15):
        try:
            _preflight()
            break
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            time.sleep(20)
    else:
        return {"name": args[0], "error": "資料一直讀不到：" + last}
    try:
        return _job(args)
    except Exception as e:
        return {"name": args[0], "error": f"{type(e).__name__}: {e}\n" + traceback.format_exc()}


def without(cid, drop):
    """符卡拿掉 drop 那一段 (狀態 id 或 do)"""
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    return {cid: {"effects": [e for e in data.spells()[cid]["effects"] if e.get("status") != drop and e["do"] != drop]}}


def plus(cid, extra):
    """符卡多一段效果 (高嶺：加一個不影響結果的 money_mult 1.0，讓自動玩家一冷卻好就放)"""
    from Database.ura import data
    return {cid: {"effects": data.spells()[cid]["effects"] + [extra]}}


def fixed_dmg(team):
    """不放大傷害倍率：千亦 / 百百世的 "$m" 換成那一檔的固定數字 (合奏只放大龍的常識度、千亦的弱化)"""
    from Database.ura import data
    chars = data.characters()
    out = {}
    for cid, r, _ in team:
        if cid not in ("chimata", "momoyo"):
            continue
        sp = data.spells()[cid]
        tier = chars[cid]["rarities"].index(r)
        m = sp["tiers"][tier]["m"]
        out[cid] = {"effects": [{**e, "mult": m} if e.get("mult") == "$m" else e for e in sp["effects"]]}
    return out


M, S, U = T.M, T.S, T.U
A, G, C, D, E, B = T.A, T.G, T.C, T.D, T.E, T.B
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]          # 靈夢隊換靈夢
DG = lambda x: [("flandre", "UR", S), x, ("daiyousei", "SR", S)]           # 強隊換守護位 (夢子 SSR)
DS = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]             # 強隊換補師位 (大妖精 SR)
TEAMS = {
    # ---- 對照 ----
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·梅露蘭SR": A(("merlin", "SR", M)),
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·因幡帝SR": T.TEAMS["A·因幡帝SR"],
    "A·荷取SR": A(("nitori", "SR", M)),
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·鈴仙SR": T.TEAMS["C·鈴仙SR"],
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "G·雛SR": G(("hina", "SR", M)),
    "D 強隊 芙蘭UR": T.TEAMS["D 強隊 芙蘭UR"],
    "D·幽幽子UR": T.TEAMS["D·幽幽子UR"],
    "D·輝夜UR": T.TEAMS["D·輝夜UR"],
    "D·妹紅UR": T.TEAMS["D·妹紅UR"],
    "DG·美鈴SSR (芙蘭UR/美鈴SSR/大妖精SR)": DG(("meiling", "SSR", S)),
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·幽幽子LR": T.TEAMS["E·幽幽子LR"],
    "B 全體隊 琪露諾SR": T.TEAMS["B 全體隊 琪露諾SR"],
    "B·幽幽子SSR": T.TEAMS["B·幽幽子SSR"],
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·荷取UR": RT(("nitori", "UR", S)),
    # ---- 🛡️ 守護者 (三花 SR = 中間檔、魅須丸 SR = 最低檔) ----
    "G·三花SR": G(("mike", "SR", M)),
    "G·三花SSR": G(("mike", "SSR", M)),
    "G·魅須丸SR": G(("misumaru", "SR", M)),
    "G·魅須丸UR": G(("misumaru", "UR", M)),
    "DG·三花SSR (芙蘭UR/三花SSR/大妖精SR)": DG(("mike", "SSR", S)),
    "DG·魅須丸UR (芙蘭UR/魅須丸UR/大妖精SR)": DG(("misumaru", "UR", S)),
    # ---- 💚 輔助 (山如：沒有回血，跟梅露蘭比) ----
    "A·山如SR": A(("sannyo", "SR", M)),
    "A·山如UR": A(("sannyo", "UR", M)),
    "DS·山如UR (芙蘭UR/夢子SSR/山如UR)": DS(("sannyo", "UR", S)),
    "DS·梅露蘭SSR (芙蘭UR/夢子SSR/梅露蘭SSR)": DS(("merlin", "SSR", S)),
    # ---- 🧭 嚮導 ----
    "A·高嶺SR": A(("takane", "SR", M)),
    "A·龍SR": A(("megumu", "SR", M)),
    "R·龍UR": RT(("megumu", "UR", S)),
    # ---- 🔍 斥候 ----
    "C·典SR": C(("tsukasa", "SR", M)),
    "C·典N": C(("tsukasa", "N", M)),
    # ---- ⚔️ 攻擊手 ----
    "D·千亦UR": D(("chimata", "UR", S)),
    "D·百百世UR": D(("momoyo", "UR", S)),
    "E·千亦LR": E(("chimata", "LR", U)),
    "E·百百世LR": E(("momoyo", "LR", U)),
    "B·千亦SSR": B(("chimata", "SSR", M)),
    # ---- 🌈 月虹市場 (龍 / 千亦 / 百百世) ----
    "Z1 月虹 龍SR/千亦SSR/百百世SSR 0.65": [("megumu", "SR", M), ("chimata", "SSR", M), ("momoyo", "SSR", M)],
    "Z2 月虹 龍UR/千亦UR/百百世UR 0.9": [("megumu", "UR", S), ("chimata", "UR", S), ("momoyo", "UR", S)],
    "Z3 月虹 龍UR/千亦LR/百百世LR 1.0": [("megumu", "UR", U), ("chimata", "LR", U), ("momoyo", "LR", U)],
    "Z·對照 龍UR/芙蘭UR/妖夢UR 0.9": [("megumu", "UR", S), ("flandre", "UR", S), ("youmu", "UR", S)],
    "Z·對照 龍UR/神綺LR/蕾米莉亞LR 1.0": [("megumu", "UR", U), ("shinki", "LR", U), ("remilia", "LR", U)],
    "Y2 守矢 早苗UR/神奈子UR/諏訪子UR 0.9": [("sanae", "UR", S), ("kanako", "UR", S), ("suwako", "UR", S)],
    "Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0": [("sanae", "UR", U), ("kanako", "LR", U), ("suwako", "LR", U)],
    "Z4 龍UR/百百世LR/大妖精SR 1.0 (兩人)": [("megumu", "UR", U), ("momoyo", "LR", U), ("daiyousei", "SR", U)],
    "Z5 千亦LR/百百世LR/大妖精SR 1.0 (兩人)": [("chimata", "LR", U), ("momoyo", "LR", U), ("daiyousei", "SR", U)],
}
AOE = ["B·千亦SSR", "D·千亦UR", "E·千亦LR", "B·幽幽子SSR", "D·幽幽子UR"]
DEEP = ["E 頂尖 神綺LR", "E·千亦LR", "E·百百世LR", "Z3 月虹 龍UR/千亦LR/百百世LR 1.0"]
ENSEMBLE_RULES = [   # (隊伍, 規則)：跟照常那一格同一個 seed
    ("Z1 月虹 龍SR/千亦SSR/百百世SSR 0.65", ["no_ensemble"]),
    ("Z2 月虹 龍UR/千亦UR/百百世UR 0.9", ["no_ensemble"]),
    ("Z2 月虹 龍UR/千亦UR/百百世UR 0.9", ["duo_megumu_momoyo"]),
    ("Z2 月虹 龍UR/千亦UR/百百世UR 0.9", ["duo_chimata_momoyo"]),
    ("Z3 月虹 龍UR/千亦LR/百百世LR 1.0", ["no_ensemble"]),
    ("Z3 月虹 龍UR/千亦LR/百百世LR 1.0", ["duo_megumu_momoyo"]),
    ("Z3 月虹 龍UR/千亦LR/百百世LR 1.0", ["duo_chimata_momoyo"]),
    ("Z4 龍UR/百百世LR/大妖精SR 1.0 (兩人)", ["duo_megumu_momoyo"]),
    ("Z5 千亦LR/百百世LR/大妖精SR 1.0 (兩人)", ["duo_chimata_momoyo"]),
]
FIXED_DMG = ["Z2 月虹 龍UR/千亦UR/百百世UR 0.9", "Z3 月虹 龍UR/千亦LR/百百世LR 1.0"]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 不比), 要不要也比整招不放)
    ("G·三花SR", "mike", "money_mult", False),
    ("DG·三花SSR (芙蘭UR/三花SSR/大妖精SR)", "mike", "money_mult", False),
    ("A·高嶺SR", "takane", "compass", False),
    ("A·山如SR", "sannyo", "sleep", True),
    ("G·魅須丸SR", "misumaru", "shield", False),
    ("C·典SR", "tsukasa", "wave_confusion", False),
    ("D·百百世UR", "momoyo", None, True),
]
ALWAYS = ["A·高嶺SR", "DS·高嶺SSR (芙蘭UR/夢子SSR/高嶺SSR)"]   # 高嶺一冷卻好就放 (自動玩家平常只在常識度 ≤ 600 時放)
TEAMS["DS·高嶺SSR (芙蘭UR/夢子SSR/高嶺SSR)"] = DS(("takane", "SSR", S))


def build_jobs():
    _preflight()
    idx = {n: i for i, n in enumerate(TEAMS)}
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    jobs += [(n, TEAMS[n], "", False, None, rl, 8, 1000 + idx[n]) for n, rl in ENSEMBLE_RULES]
    jobs += [(n, TEAMS[n], "", False, None, ["no_ensemble"], 10, 4000 + DEEP.index(n))
             for n in DEEP if n.startswith("Z3")]
    jobs += [(f"{n} | 不放大傷害倍率", TEAMS[n], "", False, fixed_dmg(TEAMS[n]), [], 8, 1000 + idx[n]) for n in FIXED_DMG]
    for n, cid, drop, off in ABLATE:
        seed = 1000 + idx[n]
        if off:
            jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], 8, seed))
    always = {"do": "money_mult", "value": 1.0}
    for n in ALWAYS:
        seed = 1000 + idx[n]
        jobs.append((f"{n} | 高嶺一冷卻好就放", TEAMS[n], "", False, plus("takane", always), [], 8, seed))
        no_compass = [e for e in without("takane", "compass")["takane"]["effects"]] + [always]
        jobs.append((f"{n} | 高嶺一冷卻好就放、拿掉 compass", TEAMS[n], "", False, {"takane": {"effects": no_compass}}, [], 8, seed))
    return jobs


def line(r):
    if r.get("error"):
        return f"!! {r['name']} 失敗：{r['error'].splitlines()[0]}"
    tag = ("單BOSS也放全體" if r["aoe"] else "") + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") \
        + "".join(f" [{x}]" for x in r["rules"])
    econ = r.get("econ", {})
    ec = "、".join(f"{k} {v}" for k, v in econ.items() if v)
    return (f"{tag:<16}{r['name']:<52} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
            + f"  錢中位 {r['pocket_med'] // 1000}K 平均 {r['pocket_mean'] // 1000}K 寶物 {r['treasure_mean'] // 1000}K"
            + f"  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
            + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else "")
            + (f"  經濟/局 {ec}" if ec else ""))


if __name__ == "__main__":
    jobs = build_jobs()
    if SMOKE:
        want = ("G·三花SR", "A·高嶺SR | 高嶺一冷卻好就放", "Z2 月虹 龍UR/千亦UR/百百世UR 0.9")
        jobs = [j for j in jobs if j[0] in want and not j[5]][:3]
    print(f"{len(jobs)} 格，每格 {T.N} 局，{WORKERS} 個行程", flush=True)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    partial = os.path.join(HERE, "out", f"{PREFIX}_partial.jsonl")
    open(partial, "w", encoding="utf-8").close()
    t0 = time.time()
    res = [None] * len(jobs)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or WORKERS), max_tasks_per_child=1) as ex:
        futs = {ex.submit(job, j): i for i, j in enumerate(jobs)}
        for done, f in enumerate(as_completed(futs), 1):
            i = futs[f]
            try:
                r = f.result()
            except Exception as e:   # 行程整個掛掉
                r = {"name": jobs[i][0], "error": f"{type(e).__name__}: {e}"}
            res[i] = r
            with open(partial, "a", encoding="utf-8", newline="\n") as fp:
                fp.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"[{done}/{len(jobs)} {time.time() - t0:.0f}s] {line(r)}", flush=True)
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    lines = [line(r) for r in res]
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"\n==== 全部 ({time.time() - t0:.0f}s) ====")
    print("\n".join(lines))

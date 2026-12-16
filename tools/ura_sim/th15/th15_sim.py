"""TH15 紺珠傳 7 位 + 依神姊妹 (TH15.5) 數值模擬 (2026-12-10)：用 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th15/th15_sim.py [每格局數，預設 200] [輸出前綴] [隊伍關鍵字,…]
結果印在畫面上，另存 tools/ura_sim/th15/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢中位 / 平均、戰鬥賽錢、女苑 × 1.3 多出來的錢、每位一局放幾次符卡、觸發幾次。
規則開關 (rules 欄)：
  no_ensemble  合奏全部關掉
  lunar_nodmg  🪐 月面侵攻軍不放大純狐的傷害倍率 (赫卡提亞、克勞恩皮絲照放大)
  lunar_two    🪐 月面侵攻軍改兩人 (純狐 + 赫卡提亞)；克勞恩皮絲不在合奏裡
  joon_first   刷錢打法：女苑每場戰鬥先放 (這場還沒 × 1.3 就放)，看最多能多賺多少
「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉某一段。
平行幾個行程：環境變數 SIM_WORKERS (預設 2；單獨跑時設 10)。
補跑 (2026-12-16，輸出前綴 th15_extra)：TEAMS / RULE_VARIANTS / ABLATE 最後幾行 (加在最後面，前面各格的 seed 不變)
  SIM_WORKERS=3 python tools/ura_sim/th15/th15_sim.py 200 th15_extra "L3 月面兩人,L4 月面兩人,H·赫卡提亞UR | ,H·紫苑UR | ,R·哆來咪UR | "
  SIM_WORKERS=3 python tools/ura_sim/th15/th15_sim.py 200 th15_extra2 "H·幽香UR | "
  SIM_WORKERS=3 python tools/ura_sim/th15/th15_sim.py 200 th15_extra3 "L3·對照,L4·對照,0.9 | hecatia,1.0 | hecatia"
"""
import copy
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th15_sim"
ONLY = [k for k in (sys.argv[3].split(",") if len(sys.argv) > 3 else []) if k]
EVENTS = {"miss": "打空了", "asleep": "動不了", "reflect": "被反彈", "revive": "復活了", "saved": "已經被救過",
          "ensemble": "！效果 ×"}


def job(args):
    """T.job 加上：規則開關、一局的錢 (平均)、戰鬥賽錢、× 1.3 多出來的錢"""
    T.EVENTS = EVENTS
    rules_on = args[5]
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import combat, data, rules, run as R
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    if "lunar_two" in rules_on:
        rules.ENSEMBLES["lunar_invasion"] = {**rules.ENSEMBLES["lunar_invasion"], "members": ("junko", "hecatia")}
        sp = data.spells()
        sp["clownpiece"] = {k: v for k, v in sp["clownpiece"].items() if k != "ensemble"}
    if "lunar_nodmg" in rules_on:
        orig_em = combat.ensemble_mult

        def ensemble_mult(run, sp):
            return 1.0 if sp is data.spells().get("junko") else orig_em(run, sp)
        combat.ensemble_mult = ensemble_mult
    runs, money = [], {"battle": 0.0, "extra": 0.0, "joon_first": 0}
    orig_new = R.new_run

    def new_run(*a, **kw):
        r = orig_new(*a, **kw)
        runs.append(r)
        return r
    R.new_run = new_run
    orig_loot = R.foe_loot

    def foe_loot(run, kind, rng, money_mult=1.0):
        loot = orig_loot(run, kind, rng, money_mult)
        sm = (run.get("battle") or {}).get("spell_money", 1.0)
        money["battle"] += loot["money"]
        if sm > 1:
            money["extra"] += loot["money"] * (1 - 1 / sm)
        return loot
    R.foe_loot = foe_loot
    if "joon_first" in rules_on:
        orig_act = R.battle_action

        def battle_action(run, act, rng, **kw):
            b = run.get("battle")
            if act in ("attack", "spell") and b and b["spell_money"] < 1.3:
                jo = next((m for m in combat.living(run["party"]) if m["cid"] == "joon"), None)
                if jo and combat.can_act(run, jo) and combat.spell_ready(run, jo) is None:
                    tgt = max(combat.living(b["foes"]), key=lambda f: f["hp"])["uid"]
                    if orig_act(run, "spell", rng, uid=jo["uid"], target=tgt) is None:
                        money["joon_first"] += 1
                        return None
            return orig_act(run, act, rng, **kw)
        R.battle_action = battle_action
    res = T.job(args)
    n = max(1, len(runs))
    res["pocket_mean"] = round(sum(r["pocket"] for r in runs) / n)
    res["battle_money"] = round(money["battle"] / n)
    res["extra_money"] = round(money["extra"] / n)
    if money["joon_first"]:
        res["ev"]["joon_first"] = round(money["joon_first"] / n, 1)
    res["casts_total"] = round(sum(res["casts"].values()), 1)
    return res


def without(cid, drop):
    """符卡拿掉 drop 那一段 (狀態 id 或 do)"""
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    return {cid: {"effects": [e for e in data.spells()[cid]["effects"] if e.get("status") != drop and e["do"] != drop]}}


def no_ignore_def():
    """清蘭不無視 DEF (只剩倍率)"""
    sys.path.insert(0, T.ROOT)
    os.chdir(T.ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    eff = copy.deepcopy(data.spells()["seiran"]["effects"])
    for e in eff:
        e.pop("ignore_def", None)
    return {"seiran": {"effects": eff}}


M, S, U = T.M, T.S, T.U
A, G, C, D, E, B = T.A, T.G, T.C, T.D, T.E, T.B
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]    # 靈夢隊換靈夢 (嚮導 UR)
A1 = lambda x: [x, ("meiling", "SR", M), ("daiyousei", "SR", M)]    # 一般隊換魔理沙 (攻擊手 SR)
SP = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]       # 強隊換大妖精 (輔助 UR)
H = lambda x: [("flandre", "UR", S), x, ("daiyousei", "SR", S)]      # 強隊換夢子 (守護者 UR)
TEAMS = {
    # ---- 對照 ----
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·雪與舞SR": T.TEAMS["A·雪與舞SR"],
    "A·莉莉SR": T.TEAMS["A·莉莉SR"],
    "A·秋穰子SR": A(("minoriko", "SR", M)),
    "A·早苗SR": A(("sanae", "SR", M)),
    "A·愛麗絲SR": A(("alice", "SR", M)),
    "A·梅露蘭SR": A(("merlin", "SR", M)),
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·米斯蒂婭SR": T.TEAMS["A·米斯蒂婭SR"],
    "A·荷取SR": A(("nitori", "SR", M)),
    "A1·妖夢SR": A1(("youmu", "SR", M)),
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·莉格露SR": T.TEAMS["C·莉格露SR"],
    "C·椛SR": C(("momiji", "SR", M)),
    "C·鈴仙SR": T.TEAMS["C·鈴仙SR"],
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "G·雛SR": G(("hina", "SR", M)),
    "G·幽香SSR": G(("yuuka", "SSR", M)),
    "D 強隊 芙蘭UR": T.TEAMS["D 強隊 芙蘭UR"],
    "D·妖夢UR": T.TEAMS["D·妖夢UR"],
    "D·幽幽子UR": T.TEAMS["D·幽幽子UR"],
    "D·神奈子UR": D(("kanako", "UR", S)),
    "SP·早苗UR": SP(("sanae", "UR", S)),
    "SP·愛麗絲UR": SP(("alice", "UR", S)),
    "H·幽香UR": H(("yuuka", "UR", S)),
    "H·慧音UR": H(("keine", "UR", S)),
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·幽幽子LR": T.TEAMS["E·幽幽子LR"],
    "B 全體隊 琪露諾SR": T.TEAMS["B 全體隊 琪露諾SR"],
    "B·幽幽子SSR": T.TEAMS["B·幽幽子SSR"],
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·荷取UR": RT(("nitori", "UR", S)),
    # ---- 🔍 斥候：清蘭 (R～SSR) ----
    "C·清蘭SR": C(("seiran", "SR", M)),
    "C·清蘭SSR": C(("seiran", "SSR", M)),
    # ---- 💚 輔助：鈴瑚 (R～SSR)、克勞恩皮絲 (SR～UR) ----
    "A·鈴瑚SR": A(("ringo", "SR", M)),
    "A·鈴瑚SSR": A(("ringo", "SSR", M)),
    "A·克勞恩皮絲SR": A(("clownpiece", "SR", M)),
    "SP·克勞恩皮絲UR": SP(("clownpiece", "UR", S)),
    # ---- 🧭 嚮導：哆來咪、探女 (SR～UR) ----
    "A·哆來咪SR": A(("doremy", "SR", M)),
    "A·探女SR": A(("sagume", "SR", M)),
    "R·哆來咪UR": RT(("doremy", "UR", S)),
    "R·探女UR": RT(("sagume", "UR", S)),
    # ---- ⚔️ 攻擊手：純狐 (SSR～LR)、女苑 (SR～UR) ----
    "D·純狐UR": D(("junko", "UR", S)),
    "E·純狐LR": E(("junko", "LR", U)),
    "B·純狐SSR": B(("junko", "SSR", M)),
    "A1·女苑SR": A1(("joon", "SR", M)),
    "D·女苑UR": D(("joon", "UR", S)),
    # ---- 🛡️ 守護者：赫卡提亞 (SSR～LR)、紫苑 (SR～UR) ----
    "G·赫卡提亞SSR": G(("hecatia", "SSR", M)),
    "G·紫苑SR": G(("shion", "SR", M)),
    "H·赫卡提亞UR": H(("hecatia", "UR", S)),
    "H·紫苑UR": H(("shion", "UR", S)),
    # ---- 🎶 合奏 ----
    "Q 月兔 清蘭SR/鈴瑚SR/美鈴SR": [("seiran", "SR", M), ("ringo", "SR", M), ("meiling", "SR", M)],
    "W 雙子 女苑SR/紫苑SR/大妖精SR": [("joon", "SR", M), ("shion", "SR", M), ("daiyousei", "SR", M)],
    "W2 雙子 女苑UR/紫苑UR/大妖精SR 0.9": [("joon", "UR", S), ("shion", "UR", S), ("daiyousei", "SR", S)],
    "L 月面 純狐UR/赫卡提亞UR/克勞恩皮絲UR 0.9": [("junko", "UR", S), ("hecatia", "UR", S), ("clownpiece", "UR", S)],
    "L·對照 芙蘭UR/幽香UR/愛麗絲UR 0.9": [("flandre", "UR", S), ("yuuka", "UR", S), ("alice", "UR", S)],
    "L2 月面 純狐LR/赫卡提亞LR/克勞恩皮絲UR 1.0": [("junko", "LR", U), ("hecatia", "LR", U), ("clownpiece", "UR", U)],
    "L2·對照 神綺LR/幽香LR/愛麗絲UR 1.0": [("shinki", "LR", U), ("yuuka", "LR", U), ("alice", "UR", U)],
    "Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0": [("sanae", "UR", U), ("kanako", "LR", U), ("suwako", "LR", U)],
    # ---- 🌧️ 不幸 + 🦉 夜盲 (打空機率相加) ----
    "N 魔理沙SR/紫苑SR/米斯蒂婭SR": [("marisa", "SR", M), ("shion", "SR", M), ("mystia", "SR", M)],
    "N·對照 魔理沙SR/美鈴SR/米斯蒂婭SR": [("marisa", "SR", M), ("meiling", "SR", M), ("mystia", "SR", M)],
    # ---- 補跑 (2026-12-16)：🪐 改兩人的話，第三格可以放補師 (克勞恩皮絲不在 = 照設計沒有合奏；[lunar_two] = 兩人合奏) ----
    "L3 月面兩人+補師 純狐UR/赫卡提亞UR/大妖精SR 0.9": [("junko", "UR", S), ("hecatia", "UR", S), ("daiyousei", "SR", S)],
    "L4 月面兩人+補師 純狐LR/赫卡提亞LR/大妖精SR 1.0": [("junko", "LR", U), ("hecatia", "LR", U), ("daiyousei", "SR", U)],
    "L3·對照 純狐UR/幽香UR/大妖精SR 0.9": [("junko", "UR", S), ("yuuka", "UR", S), ("daiyousei", "SR", S)],   # 補跑：赫卡提亞換幽香
    "L4·對照 純狐LR/幽香LR/大妖精SR 1.0": [("junko", "LR", U), ("yuuka", "LR", U), ("daiyousei", "SR", U)],
}
AOE = ["B 全體隊 琪露諾SR", "B·幽幽子SSR", "B·純狐SSR", "D·幽幽子UR", "D·純狐UR", "E·純狐LR",
       "L 月面 純狐UR/赫卡提亞UR/克勞恩皮絲UR 0.9"]
DEEP = ["E 頂尖 神綺LR", "E·幽幽子LR", "E·純狐LR", "L2 月面 純狐LR/赫卡提亞LR/克勞恩皮絲UR 1.0",
        "L2·對照 神綺LR/幽香LR/愛麗絲UR 1.0", "Y3 守矢 早苗UR/神奈子LR/諏訪子LR 1.0"]
RULE_VARIANTS = [   # (規則, 隊伍, 到第幾區)：跟預設同一個 seed，只差規則
    (["no_ensemble"], "Q 月兔 清蘭SR/鈴瑚SR/美鈴SR", 8),
    (["no_ensemble"], "W 雙子 女苑SR/紫苑SR/大妖精SR", 8),
    (["no_ensemble"], "W2 雙子 女苑UR/紫苑UR/大妖精SR 0.9", 8),
    (["no_ensemble"], "L 月面 純狐UR/赫卡提亞UR/克勞恩皮絲UR 0.9", 8),
    (["lunar_nodmg"], "L 月面 純狐UR/赫卡提亞UR/克勞恩皮絲UR 0.9", 8),
    (["lunar_two"], "L 月面 純狐UR/赫卡提亞UR/克勞恩皮絲UR 0.9", 8),
    (["no_ensemble"], "L2 月面 純狐LR/赫卡提亞LR/克勞恩皮絲UR 1.0", 10),
    (["lunar_nodmg"], "L2 月面 純狐LR/赫卡提亞LR/克勞恩皮絲UR 1.0", 10),
    (["lunar_two"], "L2 月面 純狐LR/赫卡提亞LR/克勞恩皮絲UR 1.0", 10),
    (["joon_first"], "A1·女苑SR", 8),
    (["joon_first"], "D·女苑UR", 8),
    (["lunar_two"], "L3 月面兩人+補師 純狐UR/赫卡提亞UR/大妖精SR 0.9", 8),   # 補跑 (2026-12-16)
    (["lunar_two"], "L4 月面兩人+補師 純狐LR/赫卡提亞LR/大妖精SR 1.0", 8),
]
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 只比整招不放；dict = 直接換掉))
    ("C·清蘭SR", "seiran", "ignore_def"),
    ("A·鈴瑚SR", "ringo", "dango_power"),
    ("A·哆來咪SR", "doremy", "sleep"),
    ("A·探女SR", "sagume", "reversal"),
    ("A·克勞恩皮絲SR", "clownpiece", {"clownpiece": {"tiers": [{"v": 0.25}, {"v": 0.3}, {"v": 0.35}]}}),
    ("SP·克勞恩皮絲UR", "clownpiece", {"clownpiece": {"tiers": [{"v": 0.25}, {"v": 0.3}, {"v": 0.35}]}}),
    ("D·純狐UR", "junko", "breach"),
    ("G·赫卡提亞SSR", "hecatia", "spare_body"),
    ("G·紫苑SR", "shion", "bad_luck"),
    ("A1·女苑SR", "joon", "money_mult"),
    ("H·赫卡提亞UR", "hecatia", None),   # 補跑 (2026-12-16)：守護者 UR 強在符卡還是基礎數值
    ("H·紫苑UR", "shion", None),
    ("H·幽香UR", "yuuka", None),   # 補跑：對照 (幽香 UR 自己的符卡放不放)
    ("R·哆來咪UR", "doremy", "sleep"),   # 補跑：哆來咪 UR 比靈夢 UR 低，睡著值多少
    ("L3 月面兩人+補師 純狐UR/赫卡提亞UR/大妖精SR 0.9", "hecatia", None),   # 補跑：赫卡提亞放很多次的隊伍
    ("L4 月面兩人+補師 純狐LR/赫卡提亞LR/大妖精SR 1.0", "hecatia", None),
]


def build_jobs():
    names = list(TEAMS)
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    for rule, n, z in RULE_VARIANTS:
        seed = (4000 + DEEP.index(n)) if z == 10 else (1000 + names.index(n))   # 跟照常那一格同一個 seed
        jobs.append((n, TEAMS[n], "", False, None, rule, z, seed))
    for n, cid, drop in ABLATE:
        seed = 1000 + names.index(n)
        jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if isinstance(drop, dict):
            jobs.append((f"{n} | {cid} 改 {drop[cid]['tiers'][0]['v']:.0%}～", TEAMS[n], "", False, drop, [], 8, seed))
        elif drop == "ignore_def":
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, no_ignore_def(), [], 8, seed))
        elif drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], 8, seed))
    if ONLY:
        jobs = [j for j in jobs if any(k in j[0] for k in ONLY)]
    return jobs


def line(r):
    tag = "隨機" + (" 單BOSS也放全體" if r["aoe"] else "") + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") \
        + "".join(f" [{x}]" for x in r["rules"])
    return (f"{tag:<16}{r['name']:<44} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
            + f"  錢中位 {r['pocket_med'] // 1000}K 平均 {r['pocket_mean'] // 1000}K (戰鬥 {r['battle_money'] // 1000}K"
            + (f"，× 1.3 多 {r['extra_money'] / 1000:.1f}K" if r["extra_money"] else "") + ")"
            + f"  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
            + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))


if __name__ == "__main__":
    jobs = build_jobs()
    print(f"{len(jobs)} 組 × {T.N} 局", flush=True)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    res = []
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or 2), max_tasks_per_child=1) as ex:
        for r in ex.map(job, jobs):
            res.append(r)
            print(line(r), flush=True)
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(line(r) for r in res) + "\n")

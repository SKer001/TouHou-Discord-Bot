"""TH14 輝針城 + TH14.5 深秘錄 10 位數值模擬 (2026-12-10，玩法 session 子代理)：照 tools/ura_sim/th08/th08_sim.py 的 job() (每組一個新行程)

用法 (在專案根目錄)：python tools/ura_sim/th14/th14_sim.py [每格局數，預設 200] [輸出前綴] [同時幾個行程，預設 2]
結果印在畫面上，另存 tools/ura_sim/th14/out/<前綴>_out.json / .txt (不要 commit)。
每格：打完第 N 區 BOSS 的機率、平均第幾關、錢中位、每位一局放幾次符卡、觸發幾次 (若鷺姬閃開、改打同伴、合奏)。

⚠️ 建檔時自動玩家 (tools/ura_sim/spells.py 的 try_spell) 有 3 位不會放 / 放錯，這裡換成 try_spell_th14 (1.05.000 起共用的也會放了，這份留著對得上當時的數字)：
  - 茨木華扇 (shield + 選一隻敵人)：原本不給目標 ➔ 2 隻以上敵人時放失敗，這一輪其他人也不放了 ➔ 打 ATK 最高的那隻
  - 少名針妙丸 (buff + 選一位隊友)：原本給敵人的 uid ➔ 放失敗 ➔ 給 ATK 最高、身上還沒有變大的隊友
  - 九十九弁弁 (heal 但只有施加鐘聲)：原本 heal_kind 是 None、第二輪也沒有 heal 的分支 ➔ 永遠不放
    ➔ 有隊友 HP 低於 70%、身上沒有鐘聲就放 (當補師：別人留 6 B 給她)
  其他照原本的邏輯 (同一份程式碼抄過來，只插這 3 段)。規則 raw_player = 用原本的自動玩家 (看差多少)。
規則開關 (rules 欄)：no_ensemble = 合奏關掉。「拿掉」那幾組 = 同一隊同一個 seed，比照常 / 整招不放 / 拿掉某一段。
X1～X15 是 2026-12-16 補跑的 (針妙丸排第一、H2 拆開、弁弁 SSR、UR / R 守護者對照、嚮導排最後)，只跑這幾組：
  TH14_ONLY=X1,X2,X3,X4,X5,X6,X7 SIM_WORKERS=3 python tools/ura_sim/th14/th14_sim.py 200 th14_extra 3
  TH14_ONLY=X8,X9,X10,X11,X12,X13,V1,V2,V3,V4,V5,V6,V7 SIM_WORKERS=3 python tools/ura_sim/th14/th14_sim.py 200 th14_extra2 3
  TH14_ONLY=X14,X15,V8,V9,V10,V11 SIM_WORKERS=3 python tools/ura_sim/th14/th14_sim.py 200 th14_extra3 3
  TH14_ONLY=V12 SIM_WORKERS=3 python tools/ura_sim/th14/th14_sim.py 200 th14_extra4 3
V1～V12 = 改數字的版本 (弁弁的回血、針妙丸變大的回合數)，跟用的那一隊同一個 seed。
  (TH14_ONLY 是看名字裡有沒有那幾個字：現在再跑第一行，「X1」會連 X10～X15、V6 一起挑到；「V1」也會挑到 V10～V12)
"""
import copy
import importlib.util
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "th08"))
import th08_sim as T   # noqa: E402  (隊伍、A/G/C/D/E/B 的寫法)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "th14_sim"
WORKERS = int(sys.argv[3]) if len(sys.argv) > 3 else 2
ZONES = (3, 4, 5, 6, 7, 8, 10)
EVENTS = {"waka_dodge": "若鷺姬 閃開了", "confuse": "攻擊了同伴", "ensemble": "！效果 ×"}


def make_try_spell(s, combat, data, R, status):
    """tools/ura_sim/spells.py 的 try_spell + 華扇 / 針妙丸 / 弁弁 三段"""
    def is_bell(cid):
        return cid == "benben"

    def try_spell(run, actors, rng):
        b = run["battle"]
        foes = combat.living(b["foes"])
        alive = combat.living(run["party"])
        healer = any(s.heal_kind(m["cid"]) or is_bell(m["cid"]) for m in alive)
        strong = any(f["kind"] in ("boss", "elite", "mimic") for f in foes)
        danger = len(foes) >= 2 or strong

        def ready(m, heal=False):
            reserve = 0 if heal or not healer else 6
            return combat.spell_ready(run, m) is None and run["b"] >= m["b_cost"] + reserve

        for m in actors:
            kind = s.heal_kind(m["cid"])
            if kind == "healall" and ready(m, True) and sum(x["hp"] < combat.max_hp(x) * 0.6 for x in alive) >= 2:
                return R.battle_action(run, "spell", rng, uid=m["uid"]) is None
            if kind == "heal1" and ready(m, True):
                low = min(alive, key=lambda x: x["hp"] / combat.max_hp(x))
                if low["hp"] < combat.max_hp(low) * 0.45:
                    return R.battle_action(run, "spell", rng, uid=m["uid"], target=low["uid"]) is None
            if is_bell(m["cid"]) and ready(m, True) and not status.has(m, "bell_toll") \
                    and any(x["hp"] < combat.max_hp(x) * 0.7 for x in alive):   # 🔔 弁弁
                return R.battle_action(run, "spell", rng, uid=m["uid"]) is None
        for m in actors:
            if not ready(m) or is_bell(m["cid"]):
                continue
            sp = data.spells()[m["cid"]]
            k = sp["kind"]
            if combat.is_recall(sp):
                t = combat.spell_target(run, m)
                tgt = (max(foes, key=lambda f: f["hp"])["uid"] if t == "enemy_one"
                       else min(alive, key=lambda x: x["hp"] / combat.max_hp(x))["uid"] if t == "ally_one" else None)
                return R.battle_action(run, "spell", rng, uid=m["uid"], target=tgt) is None
            if m["cid"] == "kasen" and danger:   # 🦅 華扇：抓 ATK 最高的那隻
                tgt = max(foes, key=lambda f: combat.eff_atk(f, b))["uid"]
                return R.battle_action(run, "spell", rng, uid=m["uid"], target=tgt) is None
            if m["cid"] == "shinmyoumaru":   # 🪡 針妙丸：給 ATK 最高、還沒變大的隊友
                pool = [x for x in alive if not status.has(x, "mallet_grow")]
                if danger and pool:
                    tgt = max(pool, key=lambda x: combat.eff_atk(x))["uid"]
                    return R.battle_action(run, "spell", rng, uid=m["uid"], target=tgt) is None
                continue
            if m["cid"] == "reimu" and danger and any(x["hp"] < combat.max_hp(x) * 0.5 for x in alive):
                return R.battle_action(run, "spell", rng, uid=m["uid"]) is None
            if k == "shield" and m["cid"] != "reimu" and danger:
                return R.battle_action(run, "spell", rng, uid=m["uid"]) is None
            if k in ("debuff", "buff", "control") and danger:
                tgt = max(foes, key=lambda f: f["hp"])["uid"]
                return R.battle_action(run, "spell", rng, uid=m["uid"], target=tgt) is None
            if sp["target"] in ("enemy_all", "none") and k == "damage" and (len(foes) >= 2 or (s.AOE_SOLO and strong)):
                return R.battle_action(run, "spell", rng, uid=m["uid"]) is None
            if k == "explore" and not sp.get("outside") and (
                    run["sanity"] <= 600 or any(e["do"] == "money_mult" for e in sp["effects"])):
                return R.battle_action(run, "spell", rng, uid=m["uid"]) is None
            if k == "action" and danger:
                return R.battle_action(run, "spell", rng, uid=m["uid"]) is None
            if sp["target"] == "enemy_one" and k == "damage":
                tgt = max(foes, key=lambda f: f["hp"])
                if tgt["hp"] > combat.eff_atk(m) * 1.5:
                    return R.battle_action(run, "spell", rng, uid=m["uid"], target=tgt["uid"]) is None
        return False
    return try_spell


def job(args):
    """th08_sim.job 的做法 (每組一個新行程) + no_ensemble / raw_player 規則 + 自動玩家換成 try_spell_th14"""
    name, team, theme, aoe, over, rules_on, max_zone, seed = args
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    spec = importlib.util.spec_from_file_location("ura_sim_spells", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    from Database.ura import combat, data, rules, status, run as R
    s.AOE_SOLO = aoe
    if "raw_player" not in rules_on:
        s.try_spell = make_try_spell(s, combat, data, R, status)
    if "no_ensemble" in rules_on:
        rules.ENSEMBLES = {}
    sp = data.spells()
    for cid, patch in (over or {}).items():
        new = copy.deepcopy(sp[cid])
        for k in ("tiers", "b", "cd", "effects"):
            if k in patch:
                new[k] = patch[k]
        sp[cid] = new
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
    return {"name": name, "theme": theme or "隨機", "aoe": aoe, "rules": rules_on, "max_zone": max_zone, "n": N,
            "p": {z: sum(c >= z for c in cleared) / N for z in ZONES if z <= max_zone},
            "pocket_med": sorted(pocket)[N // 2], "floor_mean": round(sum(floors) / N, 1),
            "casts": {k: round(v / N, 1) for k, v in casts.items()},
            "casts_total": round(sum(casts.values()) / N, 1), "ev": {k: round(v / N, 2) for k, v in ev.items() if v}}


def without(cid, drop):
    """符卡拿掉 drop 那一段 (狀態 id 或 do)"""
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    os.environ.setdefault("SHOW_UNRELEASED", "1")
    from Database.ura import data
    return {cid: {"effects": [e for e in data.spells()[cid]["effects"] if e.get("status") != drop and e["do"] != drop]}}


M, S, U = T.M, T.S, T.U
A, G, C, D, E, B = T.A, T.G, T.C, T.D, T.E, T.B
RT = lambda x: [x, ("meiling", "SSR", S), ("daiyousei", "SR", S)]          # 靈夢隊換嚮導
DS = lambda x: [("flandre", "UR", S), ("yumeko", "SSR", S), x]             # 強隊換補師
TEAMS = {
    # ---- 對照 ----
    "A 一般隊 魔理沙SR (大妖精SR)": T.TEAMS["A 一般隊 魔理沙SR"],
    "A·雪與舞SR": T.TEAMS["A·雪與舞SR"],
    "A·永琳SSR": T.TEAMS["A·永琳SSR"],
    "A·梅露蘭SR": A(("merlin", "SR", M)),
    "A·露易絲SR": T.TEAMS["A·露易絲SR"],
    "A·小町SR": A(("komachi", "SR", M)),
    "C 沒補師 露米婭SR": T.TEAMS["C 沒補師 露米婭SR"],
    "C·莉格露SR": T.TEAMS["C·莉格露SR"],
    "C·鈴仙SR": T.TEAMS["C·鈴仙SR"],
    "G·美鈴SR": T.TEAMS["G·美鈴SR"],
    "G·夢子SR": T.TEAMS["G·夢子SR"],
    "G·慧音SR": T.TEAMS["G·慧音SR"],
    "G·雛SR": G(("hina", "SR", M)),
    "D 強隊 芙蘭UR": T.TEAMS["D 強隊 芙蘭UR"],
    "D·文UR": D(("aya", "UR", S)),
    "D·神奈子UR": D(("kanako", "UR", S)),
    "E 頂尖 神綺LR": T.TEAMS["E 頂尖 神綺LR"],
    "E·神奈子LR": E(("kanako", "LR", U)),
    "B·神奈子SSR": B(("kanako", "SSR", M)),
    "R 靈夢隊 靈夢UR": RT(("reimu", "UR", S)),
    "R·紫UR": RT(("yukari", "UR", S)),
    "DS·永琳UR (芙蘭UR/夢子SSR/永琳UR)": DS(("eirin", "UR", S)),
    # ---- 🛡️ 守護者：若鷺姬 R～SSR、華扇 SR～UR ----
    "G·若鷺姬R": G(("wakasagihime", "R", M)),
    "G·若鷺姬SR": G(("wakasagihime", "SR", M)),
    "G·若鷺姬SSR": G(("wakasagihime", "SSR", M)),
    "G·華扇SR": G(("kasen", "SR", M)),
    "G·華扇UR": G(("kasen", "UR", M)),
    # ---- 🔍 斥候：赤蠻奇 R～SSR、八橋 SR～UR ----
    "C·赤蠻奇R": C(("sekibanki", "R", M)),
    "C·赤蠻奇SR": C(("sekibanki", "SR", M)),
    "C·赤蠻奇SSR": C(("sekibanki", "SSR", M)),
    "C·八橋SR": C(("yatsuhashi", "SR", M)),
    "C·八橋UR": C(("yatsuhashi", "UR", M)),
    # ---- 💚 輔助：弁弁 SR～UR、針妙丸 SSR～LR ----
    "A·弁弁SR": A(("benben", "SR", M)),
    "A·弁弁UR": A(("benben", "UR", M)),
    "A·針妙丸SSR": A(("shinmyoumaru", "SSR", M)),
    "DS·弁弁UR (芙蘭UR/夢子SSR/弁弁UR)": DS(("benben", "UR", S)),
    "DS·針妙丸UR (芙蘭UR/夢子SSR/針妙丸UR)": DS(("shinmyoumaru", "UR", S)),
    # ---- ⚔️ 攻擊手：影狼 SR～UR、雷鼓 SSR～LR ----
    "A·影狼SR (換掉魔理沙SR)": [("kagerou", "SR", M), ("meiling", "SR", M), ("daiyousei", "SR", M)],
    "D·影狼UR": D(("kagerou", "UR", S)),
    "D·雷鼓UR": D(("raiko", "UR", S)),
    "E·雷鼓LR": E(("raiko", "LR", U)),
    "B·雷鼓SSR": B(("raiko", "SSR", M)),
    # ---- 🧭 嚮導：正邪 SR～UR、菫子 SSR～LR (A = 換掉大妖精 ➔ 沒補師) ----
    "A·正邪SR": A(("seija", "SR", M)),
    "R·正邪UR": RT(("seija", "UR", S)),
    "A·菫子SSR": A(("sumireko", "SSR", M)),
    "R·菫子UR": RT(("sumireko", "UR", S)),
    # ---- 重點：針妙丸疊梅露蘭 / 早苗、八橋疊文的取材 ----
    "P 魔理沙SR/梅露蘭SR/針妙丸SSR": [("marisa", "SR", M), ("merlin", "SR", M), ("shinmyoumaru", "SSR", M)],
    "P·對照 魔理沙SR/梅露蘭SR/大妖精SR": [("marisa", "SR", M), ("merlin", "SR", M), ("daiyousei", "SR", M)],
    "P2 芙蘭UR/早苗UR/針妙丸UR": [("flandre", "UR", S), ("sanae", "UR", S), ("shinmyoumaru", "UR", S)],
    "P2·對照 芙蘭UR/早苗UR/夢子SSR": [("flandre", "UR", S), ("sanae", "UR", S), ("yumeko", "SSR", S)],
    "W 文UR/八橋UR/大妖精SR": [("aya", "UR", S), ("yatsuhashi", "UR", S), ("daiyousei", "SR", S)],
    "W·對照 文UR/鈴仙UR/大妖精SR": [("aya", "UR", S), ("reisen", "UR", S), ("daiyousei", "SR", S)],
    # ---- 合奏 ----
    "K 草根 影狼SR/若鷺姬SR/大妖精SR": [("kagerou", "SR", M), ("wakasagihime", "SR", M), ("daiyousei", "SR", M)],
    "K2 草根 影狼UR/若鷺姬SSR/大妖精SR 0.9": [("kagerou", "UR", S), ("wakasagihime", "SSR", S), ("daiyousei", "SR", S)],
    "T 九十九 魔理沙SR/八橋SR/弁弁SR": [("marisa", "SR", M), ("yatsuhashi", "SR", M), ("benben", "SR", M)],
    "T2 九十九 芙蘭UR/八橋UR/弁弁UR 0.9": [("flandre", "UR", S), ("yatsuhashi", "UR", S), ("benben", "UR", S)],
    "Q 下克上 魔理沙SR/正邪SR/針妙丸SSR": [("marisa", "SR", M), ("seija", "SR", M), ("shinmyoumaru", "SSR", M)],
    "Q2 下克上 芙蘭UR/正邪UR/針妙丸UR 0.9": [("flandre", "UR", S), ("seija", "UR", S), ("shinmyoumaru", "UR", S)],
    # ---- 輝針城隊 ----
    "H2 雷鼓UR/華扇UR/弁弁UR 0.9": [("raiko", "UR", S), ("kasen", "UR", S), ("benben", "UR", S)],
    # ---- 補跑 (2026-12-16，前綴 th14_extra；加在最後面，上面各組的 seed 不變) ----
    "X1 針妙丸UR排第一/芙蘭UR/大妖精SR 0.9": [("shinmyoumaru", "UR", S), ("flandre", "UR", S), ("daiyousei", "SR", S)],
    "X2 針妙丸UR排第一/芙蘭UR/早苗UR 0.9": [("shinmyoumaru", "UR", S), ("flandre", "UR", S), ("sanae", "UR", S)],
    "X3 雷鼓UR/華扇UR/大妖精SR 0.9": [("raiko", "UR", S), ("kasen", "UR", S), ("daiyousei", "SR", S)],
    "X4 雷鼓UR/夢子SSR/弁弁UR 0.9": [("raiko", "UR", S), ("yumeko", "SSR", S), ("benben", "UR", S)],
    "X5 雷鼓UR/慧音UR/弁弁UR 0.9": [("raiko", "UR", S), ("keine", "UR", S), ("benben", "UR", S)],
    "X6 A·弁弁SSR": A(("benben", "SSR", M)),
    "X7 G·慧音UR": G(("keine", "UR", M)),
    # 嚮導排最後 (自動玩家照隊伍順序放符卡；R 隊嚮導排第一時會先把 B 點花掉，美鈴少放很多)
    "X8 美鈴SSR/大妖精SR/正邪UR 0.9 (正邪排最後)": [("meiling", "SSR", S), ("daiyousei", "SR", S), ("seija", "UR", S)],
    "X9 美鈴SSR/大妖精SR/菫子UR 0.9 (菫子排最後)": [("meiling", "SSR", S), ("daiyousei", "SR", S), ("sumireko", "UR", S)],
    "X10 美鈴SSR/大妖精SR/靈夢UR 0.9 (靈夢排最後)": [("meiling", "SSR", S), ("daiyousei", "SR", S), ("reimu", "UR", S)],
    # X3 (雷鼓/華扇UR/大妖精) 的對照：換成現有的 UR 守護者
    "X11 雷鼓UR/慧音UR/大妖精SR 0.9": [("raiko", "UR", S), ("keine", "UR", S), ("daiyousei", "SR", S)],
    "X12 雷鼓UR/愛麗絲(妖妖夢)UR/大妖精SR 0.9": [("raiko", "UR", S), ("alice_th07", "UR", S), ("daiyousei", "SR", S)],
    "X13 芙蘭UR/華扇UR/大妖精SR 0.9": [("flandre", "UR", S), ("kasen", "UR", S), ("daiyousei", "SR", S)],   # 跟 TH13 數值表的守護者強隊同一組
    # 若鷺姬 R 的對照 (R 守護者)
    "X14 G·美鈴R": G(("meiling", "R", M)),
    "X15 G·雛R": G(("hina", "R", M)),
}
AOE = ["C·赤蠻奇SSR", "C·莉格露SR", "B·雷鼓SSR"]
DEEP = ["E 頂尖 神綺LR", "E·雷鼓LR"]
ENSEMBLE_OFF = ["K 草根 影狼SR/若鷺姬SR/大妖精SR",
                "T 九十九 魔理沙SR/八橋SR/弁弁SR", "T2 九十九 芙蘭UR/八橋UR/弁弁UR 0.9",
                "Q 下克上 魔理沙SR/正邪SR/針妙丸SSR", "Q2 下克上 芙蘭UR/正邪UR/針妙丸UR 0.9"]
RAW = ["G·華扇SR"]   # 用原本的自動玩家 (看共用檔要不要改；弁弁用原本的 = 整招不放，看下面)
ABLATE = [   # (隊伍, 誰的符卡, 拿掉哪一段 (None = 只比整招不放))
    ("G·若鷺姬SR", "wakasagihime", "scale_wave"),
    ("G·華扇SR", "kasen", "debuff_atk"),
    ("C·八橋SR", "yatsuhashi", "impermanence"),
    ("W 文UR/八橋UR/大妖精SR", "yatsuhashi", "impermanence"),
    ("A·弁弁SR", "benben", None),
    ("DS·針妙丸UR (芙蘭UR/夢子SSR/針妙丸UR)", "shinmyoumaru", None),
    ("P 魔理沙SR/梅露蘭SR/針妙丸SSR", "shinmyoumaru", None),
    ("D·影狼UR", "kagerou", "debuff_atk"),
    ("D·雷鼓UR", "raiko", "drum_beat"),
    ("A·正邪SR", "seija", "wave_confusion"),
    ("X1 針妙丸UR排第一/芙蘭UR/大妖精SR 0.9", "shinmyoumaru", None),
    ("X2 針妙丸UR排第一/芙蘭UR/早苗UR 0.9", "shinmyoumaru", None),
]

BOTH = ("wakasagihime", "kasen")   # 整招不放、拿掉某一段都跑

BEN = lambda sr, ssr, ur: {"benben": {"tiers": [{"h": sr}, {"h": ssr}, {"h": ur}]}}
GROW5 = {"shinmyoumaru": {"effects": [{"do": "apply", "status": "mallet_grow", "to": "target", "value": "$v", "turns": 5}]}}
VAR = [   # (名字, 用哪一隊 (同一個 seed), 改法) —— 2026-12-16 補跑：弁弁的回血、針妙丸的回合數
    ("V1 DS·弁弁UR 回血 UR 16➔14%", "DS·弁弁UR (芙蘭UR/夢子SSR/弁弁UR)", BEN(0.12, 0.14, 0.14)),
    ("V2 DS·弁弁UR 回血 UR 16➔12%", "DS·弁弁UR (芙蘭UR/夢子SSR/弁弁UR)", BEN(0.12, 0.14, 0.12)),
    ("V3 A·弁弁SR 回血 SR 12➔14%", "A·弁弁SR", BEN(0.14, 0.14, 0.16)),
    ("V4 T2 九十九 回血 UR 16➔14%", "T2 九十九 芙蘭UR/八橋UR/弁弁UR 0.9", BEN(0.12, 0.14, 0.14)),
    ("V5 X5 雷鼓UR/慧音UR/弁弁UR 回血 UR 16➔14%", "X5 雷鼓UR/慧音UR/弁弁UR 0.9", BEN(0.12, 0.14, 0.14)),
    ("V6 X1 針妙丸排第一 變大 3➔5 回合", "X1 針妙丸UR排第一/芙蘭UR/大妖精SR 0.9", GROW5),
    ("V7 X2 針妙丸排第一 變大 3➔5 回合", "X2 針妙丸UR排第一/芙蘭UR/早苗UR 0.9", GROW5),
    ("V8 DS·弁弁UR 回血 UR 16➔15%", "DS·弁弁UR (芙蘭UR/夢子SSR/弁弁UR)", BEN(0.12, 0.14, 0.15)),
    ("V9 X5 雷鼓UR/慧音UR/弁弁UR 回血 UR 16➔15%", "X5 雷鼓UR/慧音UR/弁弁UR 0.9", BEN(0.12, 0.14, 0.15)),
    ("V10 A·弁弁SR 回血 SR 12➔13%", "A·弁弁SR", BEN(0.13, 0.14, 0.16)),
    ("V11 T2 九十九 回血 UR 16➔15%", "T2 九十九 芙蘭UR/八橋UR/弁弁UR 0.9", BEN(0.12, 0.14, 0.15)),
    ("V12 H2 雷鼓UR/華扇UR/弁弁UR 回血 UR 16➔15%", "H2 雷鼓UR/華扇UR/弁弁UR 0.9", BEN(0.12, 0.14, 0.15)),
]


def build_jobs():
    names = list(TEAMS)
    jobs = [(n, t, "", False, None, [], 8, 1000 + i) for i, (n, t) in enumerate(TEAMS.items())]
    jobs += [(n, TEAMS[n], "", True, None, [], 8, 3000 + i) for i, n in enumerate(AOE)]
    jobs += [(n, TEAMS[n], "", False, None, [], 10, 4000 + i) for i, n in enumerate(DEEP)]
    jobs += [(n, TEAMS[n], "", False, None, ["no_ensemble"], 8, 1000 + names.index(n)) for n in ENSEMBLE_OFF]
    jobs += [(n, TEAMS[n], "", False, None, ["raw_player"], 8, 1000 + names.index(n)) for n in RAW]
    for n, cid, drop in ABLATE:
        seed = 1000 + names.index(n)   # 跟上面照常那一格同一個 seed
        if not drop or cid in BOTH:   # 有指定拿掉哪一段的只跑那一段 (省時間)，BOTH 兩種都跑
            jobs.append((f"{n} | {cid} 整招不放", TEAMS[n], "", False, {cid: {"b": 999}}, [], 8, seed))
        if drop:
            jobs.append((f"{n} | 拿掉 {cid} 的 {drop}", TEAMS[n], "", False, without(cid, drop), [], 8, seed))
    jobs += [(n, TEAMS[t], "", False, over, [], 8, 1000 + names.index(t)) for n, t, over in VAR]
    return jobs


def line(r):
    tag = ("單BOSS也放全體" if r["aoe"] else "") + (f" 到{r['max_zone']}區" if r["max_zone"] != 8 else "") \
        + "".join(f" [{x}]" for x in r["rules"])
    return (f"{tag.strip():<16}{r['name']:<50} 平均第 {r['floor_mean']:>4} 關  " + " ".join(f"{z}區 {p:.0%}" for z, p in r["p"].items())
            + f"  錢中位 {r['pocket_med'] // 1000}K  符卡/局 全部 {r['casts_total']}：" + "、".join(f"{k} {v}" for k, v in r["casts"].items())
            + ("  觸發/局 " + "、".join(f"{k} {v}" for k, v in r["ev"].items()) if r["ev"] else ""))


if __name__ == "__main__":
    jobs = build_jobs()
    skip = set(filter(None, os.environ.get("TH14_SKIP", "").split("|")))   # 已經跑完的 (完整名字，| 分隔；接著跑用)
    jobs = [j for j in jobs if not (j[0] in skip and not j[5] and not j[3] and j[6] == 8)]
    only = os.environ.get("TH14_ONLY")   # 只跑名字含這些字的 (逗號分隔，試跑用)
    if only:
        jobs = [j for j in jobs if any(k in j[0] for k in only.split(","))]
    print(f"{len(jobs)} 組 × {N} 局，{WORKERS} 個行程", flush=True)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    res = []
    with ProcessPoolExecutor(max_workers=int(os.environ.get("SIM_WORKERS") or WORKERS), max_tasks_per_child=1) as ex:
        for r in ex.map(job, jobs):
            res.append(r)
            print(line(r), flush=True)
    with open(os.path.join(HERE, "out", f"{PREFIX}_out.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    open(os.path.join(HERE, "out", f"{PREFIX}_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(line(r) for r in res) + "\n")

"""🏛️ TH13 神靈廟 (+ TH13.5 秦心) 8 位 (2026-12-10 建檔)：角色檔、符卡、狀態、合奏、每位角色的符卡在引擎裡放得出來"""
import glob, json, os, random, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")
from Utils.character_data import load_characters
from Database.ura import combat, data, describe as DS, rules, status, run as R

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

class Rng(random.Random):
    """random() 照順序給 values (給完用 last)，其他照 random.Random"""
    def __init__(s, values=(), last=0.99, seed=1):
        super().__init__(seed); s.values = list(values); s.last = last
    def random(s): return s.values.pop(0) if s.values else s.last
    def uniform(s, a, b): return 1.0

# ---------------- 設計 (docs/dev/characters/th13.md「🎴 設計」) ----------------
DESIGN = {   # id: (名字, 職業, 階級, 卡牌稱號 低 / 中 / 高)
    "kyouko": ("幽谷響子", "guide", ["R", "SR", "SSR"], ["誦經的山彥", "門前的妖怪小姑娘", "響徹山谷的回聲"]),
    "yoshika": ("宮古芳香", "guard", ["SR", "SSR", "UR"], ["忠誠的屍體", "不知疼痛的怪力戰士", "吞噬一切的屍體"]),
    "seiga": ("霍青娥", "sup", ["SR", "SSR", "UR"], ["穿牆的邪仙", "無理非道的仙人", "通靈芳香的青娥娘娘"]),
    "tojiko": ("蘇我屠自古", "scout", ["N", "R", "SR"], ["神明後裔的亡靈", "粗野豪爽的亡靈", "降下入鹿之雷的怨靈"]),
    "futo": ("物部布都", "guide", ["SR", "SSR", "UR"], ["古代日本的屍解仙", "司掌龍脈的風水師", "乘天之磐舟的道士"]),
    "miko": ("豐聰耳神子", "atk", ["SSR", "UR", "LR"], ["聖德道士", "司掌宇宙的全能道士", "日出之處的天子"]),
    "mamizou": ("二岩貒藏", "guard", ["SSR", "UR", "LR"], ["化狸・十變化", "佐渡之二岩", "變幻自如的妖怪狸"]),
    "kokoro": ("秦心", "atk", ["SR", "SSR", "UR"], ["表情豐富的撲克臉", "惡夢的能面女", "暗黑能樂的面靈氣"]),
}
SPELL_NAME = {"kyouko": "山彥「遠距離回聲」", "yoshika": "回復「藉由欲望的恢復」", "seiga": "降靈「死人童乩」",
              "tojiko": "雷矢「元興寺的旋風」", "futo": "運氣「破局的開門」", "miko": "仙符「日出之處的天子」",
              "mamizou": "「貒藏化彈幕十變化」", "kokoro": "「假面喪心舞 暗黑能樂」"}
TIERS = {   # 符卡數字照設計 (b, cd, tiers)
    "kyouko": (6, 5, [{"s": 20, "n": 2}, {"s": 30, "n": 3}, {"s": 40, "n": 4}]),
    "yoshika": (8, 4, [{"m": 1.6}, {"m": 2.0}, {"m": 2.4}]),
    "seiga": (6, 3, [{"h": 0.2}, {"h": 0.25}, {"h": 0.3}]),   # 使用者 2026-12-16：8 / 5 ➔ 6 / 3
    "tojiko": (8, 4, [{"m": 0.5, "c": 0.2}, {"m": 0.6, "c": 0.25}, {"m": 0.7, "c": 0.3}]),
    "futo": (8, 6, [{"s": 20}, {"s": 30}, {"s": 40}]),
    "miko": (15, 5, [{"m": 1.1, "a": 0.1}, {"m": 1.4, "a": 0.15}, {"m": 1.7, "a": 0.2}]),
    "mamizou": (6, 4, [{"v": 0.3}, {"v": 0.4}, {"v": 0.5}]),
    "kokoro": (12, 4, [{"m": 1.1, "a": 0.1}, {"m": 1.4, "a": 0.15}, {"m": 1.7, "a": 0.2}]),
}
NEW_STATUSES = ("echo", "jiangshi_rise", "paralysis", "dragon_vein", "ten_transform")
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
ORDER = ["N", "R", "SR", "SSR", "UR", "LR"]
VARIANTS = "汚撃倶彦徳妬葱沈猫剥莱黒絶呑郷戸"   # 草案裡的異體字：稱號資料要寫繁體原字 (卡面才換)

# ---------------- 角色檔 ----------------
allc = load_characters()
chars = data.characters()
SP = data.spells()
ST = data.statuses()
for cid, (name, cls, rar, titles) in DESIGN.items():
    path = os.path.join(ROOT, "Characters", "TH13", f"{cid}.json")
    check(f"{cid} file", os.path.exists(path))
    check(f"{cid} in load_characters", cid in allc)
    check(f"{cid} in ura characters", cid in chars)
    if cid not in allc or cid not in chars:
        continue
    c = allc[cid]
    raw = open(path, encoding="utf-8").read()
    check(f"{cid} format (4 spaces, LF, trailing newline)", raw == json.dumps(c, ensure_ascii=False, indent=4) + "\n" and "\r" not in raw)
    check(f"{cid} id / name / category", c["id"] == cid and c["name"] == name and c["category"] == "th13")
    g = c["gacha"]
    check(f"{cid} gacha enabled + uuid {g.get('uuid')}", g["enabled"] is True and re.fullmatch(r"th13-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", g["uuid"] or ""))
    check(f"{cid} rarities {g['rarities']}", g["rarities"] == rar and ORDER.index(rar[2]) - ORDER.index(rar[0]) == 2)
    check(f"{cid} titles", g["titles"] == dict(zip(rar, titles)) and c["profile"]["title"] == titles[0])
    check(f"{cid} titles ≤ 9 chars, no variant glyphs", all(len(t) <= 9 and not any(ch in t for ch in VARIANTS) for t in titles))
    check(f"{cid} profile filled", all(c["profile"].get(k) for k in ("title", "species", "ability", "description")))
    check(f"{cid} class {c['ura_class']}", c["ura_class"] == cls and chars[cid]["class"] == cls)
    base = c["base_stats"]
    check(f"{cid} base ±10% {base}", all(abs(base[k] / CLASS_BASE[cls][i] - 1) <= 0.1 + 1e-9 for i, k in enumerate(("hp", "atk", "def"))))
    spw = c["special_powers"]
    check(f"{cid} SP id / name", spw["id"] == f"{cid}_SP" and spw["name"] == SPELL_NAME[cid] and chars[cid]["spell_name"] == SPELL_NAME[cid])
    check(f"{cid} SP levels = rarities", list(spw["levels"]) == rar)
    for i, (r, pre, rn) in enumerate(zip(rar, ("Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・"), ("I", "II", "III"))):
        lv = spw["levels"][r]
        check(f"{cid} {r} level", lv["id"] == f"{cid}_SP_{rn}" and lv["name"] == pre + SPELL_NAME[cid]
              and lv["type"] == SP[cid]["kind"] and lv["spent"] == SP[cid]["b"] and lv["cooldown"] == SP[cid]["cd"])
        check(f"{cid} {r} desc = spell_text", lv["desc"] == DS.spell_text(cid, i) and lv["desc"])
# 卡池 / 稱號 / emoji 不跟別人重複
uuids = [c["gacha"].get("uuid") for c in allc.values() if c.get("gacha", {}).get("uuid")]
check("uuid unique", len(uuids) == len(set(uuids)))
others = {k: v for k, v in allc.items() if k not in DESIGN}
other_titles = {t for c in others.values() for t in c.get("gacha", {}).get("titles", {}).values()}
mine = [t for d in DESIGN.values() for t in d[3]]
check("titles unique (own)", len(mine) == len(set(mine)))
check(f"titles unique (others) {set(mine) & other_titles}", not set(mine) & other_titles)
other_emoji = {c.get("emoji") for c in others.values()}
check(f"emoji unique {[allc[c]['emoji'] for c in DESIGN if allc.get(c, {}).get('emoji') in other_emoji]}",
      not any(allc[c]["emoji"] in other_emoji for c in DESIGN if c in allc))
check("th13 pool has exactly these 8", sorted(k for k, c in allc.items() if c.get("category") == "th13") == sorted(DESIGN))
check("classes 2 / 2 / 1 / 1 / 2", sorted(DESIGN[c][1] for c in DESIGN) == sorted(["atk"] * 2 + ["guard"] * 2 + ["sup"] + ["scout"] + ["guide"] * 2))

# ---------------- 符卡 / 狀態 ----------------
for cid, (b, cd, tiers) in TIERS.items():
    sp = SP.get(cid)
    check(f"{cid} spell exists", sp is not None)
    if not sp:
        continue
    check(f"{cid} b / cd / tiers", sp["b"] == b and sp["cd"] == cd and sp["tiers"] == tiers)
    check(f"{cid} statuses exist", all(e.get("status") is None or e["status"] in ST for e in sp["effects"]))
    check(f"{cid} desc (一句定位)", isinstance(sp.get("desc"), str) and sp["desc"] and not re.search(r"\d", sp["desc"]))
    for i in range(3):
        check(f"{cid} spell_text tier {i}", bool(DS.spell_text(cid, i)))
    check(f"{cid} spell_text all tiers", bool(DS.spell_text(cid)))
check("kyouko / futo battle only (no outside)", not SP["kyouko"].get("outside") and not SP["futo"].get("outside"))
for sid in NEW_STATUSES:
    st = ST.get(sid, {})
    check(f"status {sid}", st and st.get("phrase") and st.get("desc") and st.get("emoji") and st.get("name"))
with open(os.path.join(ROOT, "Database", "ura", "data", "statuses", "th13.json"), encoding="utf-8") as f:
    own = {k for k in json.load(f) if not k.startswith("_")}
check(f"own statuses = new ones {own}", own == set(NEW_STATUSES))
with open(os.path.join(ROOT, "Database", "ura", "data", "spells", "th13.json"), encoding="utf-8") as f:
    check("own spells = 8 characters", {k for k in json.load(f) if not k.startswith("_")} == set(DESIGN))
# 固定、不放大的數字 (合奏只放大 $)
eff = lambda cid, do, sid=None: next(e for e in SP[cid]["effects"] if e["do"] == do and (sid is None or e.get("status") == sid))
check("fixed numbers not $", eff("futo", "apply")["turns"] == 1 and eff("miko", "apply")["turns"] == 3
      and eff("tojiko", "apply")["turns"] == 1 and eff("tojiko", "multi_hit")["hits"] == [3, 3]
      and eff("yoshika", "damage")["drain"] == 1.0 and eff("yoshika", "apply")["turns"] == 2
      and eff("mamizou", "apply", "taunt")["turns"] == 2 and eff("mamizou", "apply", "ten_transform")["turns"] == 2
      and eff("kokoro", "apply")["turns"] == 2)
check("jiangshi_rise = 1 HP", ST["jiangshi_rise"]["on"]["on_down"] == [{"do": "revive", "hp_pct": 0}] and combat.is_revive("jiangshi_rise"))
check("paralysis boss immune", "boss_immune" in ST["paralysis"]["flags"] and "skip_turn" in ST["paralysis"]["flags"])
check("dragon_vein = force_chest x1", ST["dragon_vein"]["flags"] == ["force_chest"] and ST["dragon_vein"]["duration"] == "count")
check("echo = scout (steps)", ST["echo"]["flags"] == ["scout"] and ST["echo"]["duration"] == "steps")
# 🎵 合奏
check("gouzoku members", rules.ENSEMBLES.get("gouzoku", {}).get("members") == ("miko", "futo", "tojiko"))
check("jiangshi members", rules.ENSEMBLES.get("jiangshi", {}).get("members") == ("seiga", "yoshika"))
for key, ens in (("gouzoku", rules.ENSEMBLES.get("gouzoku", {})), ("jiangshi", rules.ENSEMBLES.get("jiangshi", {}))):
    check(f"{key} spells", all(SP[m].get("ensemble") == key for m in ens.get("members", ())) and ens.get("mult") == 1.2)
    check(f"{key} text", all(ens.get("name", "?") in DS.spell_text(m) for m in ens.get("members", ())))
check("no ensemble: kyouko / mamizou / kokoro", not any(SP[c].get("ensemble") for c in ("kyouko", "mamizou", "kokoro")))
check("desc text", "回聲〔R 2・SR 3・SSR 4〕關" in DS.spell_text("kyouko") and "龍脈 1 次" in DS.spell_text("futo")
      and "BOSS 無效" in DS.spell_text("tojiko") and "100%" in DS.spell_text("yoshika") and "那位隊友 🧟 殭屍化" in DS.spell_text("seiga")
      and "閃避 +〔SSR 30%・UR 40%・LR 50%〕" in DS.spell_text("mamizou") and "常識度的數字 × 1.2" in DS.spell_text("futo"))

# ---------------- 引擎：每位角色都放一次 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def new(team, bag=None, seed="s1"):
    return R.new_run(seed, [card(c, r, i=i) for i, (c, r) in enumerate(team)], bag or {}, 0, random.Random(5))
def battle(team, foes=("lost_spirit",), kind="normal", floor=1, rng=None):
    r = new(team)
    r["floor"] = floor
    combat.start(r, kind, list(foes), rng or Rng())
    return r
def solo_turn(b):   # 我方這回合可以多動幾次 (放符卡後不會馬上進敵方回合)
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def cast(b, uid, target=None, rng=None):
    solo_turn(b)
    return R.battle_action(b, "spell", rng or Rng(), uid=uid, target=target)
GOUZOKU = (("miko", "UR"), ("futo", "UR"), ("tojiko", "SR"))

# 📢 響子：常識度 + 全隊回聲 (斥候效果) 2 / 3 / 4 關；戰鬥中才能放
b = battle((("kyouko", "R"), ("marisa", "SR")))
b["sanity"] = 500
check("no scout before", not combat.has_scout(b))
check("kyouko cast", cast(b, "p0") is None)
check("kyouko sanity +20 / echo 2", b["sanity"] == 520 and status.find(b["team"], "echo")["left"] == 2 and combat.has_scout(b))
b = battle((("kyouko", "SSR"),))
cast(b, "p0")
check("kyouko SSR echo 4", status.find(b["team"], "echo")["left"] == 4)
r = new((("kyouko", "SSR"),)); r["b"] = 50
check("kyouko not outside", R.cast_outside(r, "p0", Rng()) is not None)
r = new((("kyouko", "R"), ("marisa", "SR")))
status.apply(r["team"], "echo", turns=2)
seen = []
for _ in range(3):
    seen.append(R.doors_revealed(r))
    R._set_doors(r, random.Random(len(seen))); R._enter_floor(r, Rng())
check(f"echo reveals 2 floors ({seen})", seen[:2] == [True, True] and not status.has(r["team"], "echo"))

# 🧟 芳香：嘲諷 + 咬一口吸血 100%；🧟 邪仙與殭屍 × 1.2 (傷害倍率)
def yoshika_bite(team):
    b = battle(team, foes=("ura_mokou",), kind="boss", floor=10)
    yo = next(m for m in b["party"] if m["cid"] == "yoshika")
    boss = b["battle"]["foes"][0]
    yo["hp"] = 10
    hp0 = boss["hp"]
    why = cast(b, yo["uid"], "e0")
    return b, yo, boss, hp0 - boss["hp"], why
b, yo, boss, dmg, why = yoshika_bite((("yoshika", "SR"),))
check("yoshika cast", why is None)
check(f"yoshika taunt + drain ({dmg} dmg, hp {yo['hp']})", status.has(yo, "taunt") and dmg > 0
      and yo["hp"] == min(combat.max_hp(yo), 10 + max(1, rules.round_half(dmg * 1.0))))
b2, yo2, _, dmg2, _ = yoshika_bite((("yoshika", "SR"), ("seiga", "SR")))
check(f"jiangshi yoshika x1.2 ({dmg} ➔ {dmg2})", abs(dmg2 / dmg - 1.2) < 0.05 and any("邪仙與殭屍" in x for x in b2["battle"]["log"]))

# 🪦 青娥：選一位隊友回血 + 殭屍化 (倒下時 1 HP 爬起來一次)
b = battle((("seiga", "SR"), ("marisa", "SR")))
ma = b["party"][1]
ma["hp"] = 1
check("seiga cast", cast(b, "p0", "p1") is None)
check("seiga heal 20% + rise", ma["hp"] == 1 + max(1, rules.round_half(combat.max_hp(ma) * 0.2)) and status.has(ma, "jiangshi_rise"))
ma["hp"] = 0; combat.down(b, ma)
check("rise at 1 HP", ma["alive"] and ma["hp"] == 1 and not status.has(ma, "jiangshi_rise"))
cast(b, "p0", "p1")
check("rise only once per battle", not status.has(ma, "jiangshi_rise"))
ma["hp"] = 0; combat.down(b, ma)
check("second down dies", not ma["alive"])
b = battle((("seiga", "SR"), ("yoshika", "SR")))
yo = b["party"][1]; yo["hp"] = 1
cast(b, "p0", "p1")
check("jiangshi seiga heal x1.2 (24%)", yo["hp"] == 1 + max(1, rules.round_half(combat.max_hp(yo) * 0.24)))

# ⚡ 屠自古：連打 3 下 + 打中的各有機率麻痺 (BOSS 無效)
def tojiko_battle(team, foes, kind="normal", floor=1):
    b = battle(team, foes=foes, kind=kind, floor=floor)
    for f in b["battle"]["foes"]:
        f["dodge"] = 0
        f["hp"] = max(f["hp"], 500)   # Rng 的 random() 固定 ➔ choice 一直打同一隻，血要夠才不會被打倒
    return b
b = tojiko_battle((("tojiko", "N"),), ("lost_spirit",) * 3)
check("tojiko cast", cast(b, "p0", rng=Rng(last=0.0)) is None)
check("tojiko 3 hits", any("打了 3 下" in x for x in b["battle"]["log"]))
par = [f for f in b["battle"]["foes"] if status.has(f, "paralysis")]
check(f"paralysis on hit foes ({len(par)})", par and all(status.has_flag(f, "skip_turn") for f in par))
b = tojiko_battle((("tojiko", "N"),), ("lost_spirit",) * 3)
cast(b, "p0", rng=Rng(last=0.99))
check("no paralysis when roll fails", not any(status.has(f, "paralysis") for f in b["battle"]["foes"]))
b = tojiko_battle((("tojiko", "SR"),), ("ura_mokou",), kind="boss", floor=10)
cast(b, "p0", rng=Rng(last=0.0))
check("boss immune to paralysis", not status.has(b["battle"]["foes"][0], "paralysis"))
b = tojiko_battle(GOUZOKU, ("ura_mokou",), kind="boss", floor=10)
cast(b, "p2", rng=Rng(last=0.0))
check("gouzoku tojiko", any("豪族亂舞" in x for x in b["battle"]["log"]))

# 🍽️ 布都：常識度 + 🏔️ 龍脈 1 次 (下一個抽門的關卡一定有寶箱門)；合奏只放大常識度
b = battle((("futo", "SR"),))
b["sanity"] = 500
check("futo cast", cast(b, "p0") is None)
check("futo sanity +20 / dragon vein 1", b["sanity"] == 520 and status.find(b["team"], "dragon_vein")["left"] == 1)
b = battle(GOUZOKU)
b["sanity"] = 500
cast(b, "p1")
check("gouzoku futo sanity x1.2, vein still 1", b["sanity"] == 548 and status.find(b["team"], "dragon_vein")["left"] == 1)
r = new((("futo", "SR"),)); r["b"] = 50
check("futo not outside", R.cast_outside(r, "p0", Rng()) is not None)
always = True
for s in range(40):
    r = new((("futo", "SR"),), seed=f"v{s}")
    status.apply(r["team"], "dragon_vein", turns=1)
    doors = R.gen_doors(r, 3, random.Random(s))
    always = always and any(d["type"] == "chest" for d in doors) and not status.has(r["team"], "dragon_vein")
check("dragon vein: chest door on a drawing floor, then used up", always)
r = new((("futo", "SR"),))
status.apply(r["team"], "dragon_vein", turns=1)
R.gen_doors(r, 2, random.Random(1))   # 第 2 關固定戰鬥：不抽門，龍脈留著
check("dragon vein kept on fixed battle floor", status.has(r["team"], "dragon_vein"))

# 🎧 神子：全體 + 全隊強化・ATK；⚡ 豪族亂舞 × 1.2 (傷害倍率、ATK +)
def miko_hit(team, uid="p0"):
    b = battle(team, foes=("ura_mokou",), kind="boss", floor=10)
    boss = b["battle"]["foes"][0]; hp0 = boss["hp"]
    why = cast(b, uid)
    return b, hp0 - boss["hp"], why
b, d1, why = miko_hit((("miko", "SSR"), ("marisa", "SR")))
check("miko cast", why is None)
check("miko buff atk 10% all", all(abs(status.find(m, "buff_atk")["value"] - 0.1) < 1e-9 for m in b["party"]))
b2, d2, _ = miko_hit((("miko", "SSR"), ("futo", "SR"), ("tojiko", "N")))
check(f"gouzoku miko x1.2 ({d1} ➔ {d2})", abs(d2 / d1 - 1.2) < 0.05 and abs(status.find(b2["party"][1], "buff_atk")["value"] - 0.12) < 1e-9
      and status.find(b2["party"][1], "buff_atk")["left"] == 3)
b3, _, _ = miko_hit((("miko", "SSR"), ("futo", "SR"), ("tojiko", "N")))
b3["party"][2]["alive"] = False
cast(b3, "p0")
check("gouzoku off when a member is down", abs(status.find(b3["party"][1], "buff_atk")["value"] - 0.1) < 1e-9)

# 🦝 貒藏：嘲諷 + 十變化 (閃避)；單體攻擊閃得掉、全體招閃不掉
b = battle((("mamizou", "SSR"),), foes=("lost_spirit",))
mz = b["party"][0]
check("mamizou cast", cast(b, "p0") is None)
check("mamizou taunt + dodge 30%", status.has(mz, "taunt") and abs(status.mod(mz, "dodge_pct") - 0.3) < 1e-9)
foe = b["battle"]["foes"][0]; foe["skills"] = []
hp0 = mz["hp"]; combat._foe_act(b, foe, Rng([0.0]))
check("mamizou dodges single attack", mz["hp"] == hp0 and any("閃開了" in x for x in b["battle"]["log"]))
hp0 = mz["hp"]; d = combat.deal(b, foe, mz, 1.0, Rng([0.0]), single=False)
check("mamizou can't dodge AoE", d > 0 and mz["hp"] < hp0)

# 🎭 秦心：全體 + 敵人全體弱化・ATK (BOSS 也有效)
b = battle((("kokoro", "SR"),), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]; hp0 = boss["hp"]
check("kokoro cast", cast(b, "p0") is None)
check("kokoro debuff boss 10% 2 rounds", boss["hp"] < hp0 and abs(status.find(boss, "debuff_atk")["value"] - 0.1) < 1e-9
      and status.find(boss, "debuff_atk")["left"] == 2)

# 每位角色每個階級都能在一場戰鬥裡放 (不出錯)
for cid, (_, _, rar, _) in DESIGN.items():
    for r in rar:
        b = battle(((cid, r), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
        tgt = "e0" if SP[cid]["target"] == "enemy_one" else "p1" if SP[cid]["target"] == "ally_one" else None
        check(f"{cid} {r} casts", cast(b, "p0", tgt) is None)

print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

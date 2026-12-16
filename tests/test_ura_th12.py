"""🛸 TH12 星蓮船 + TH12.5 姬海棠果 + TH12.8 光之三妖精 (11 位，2026-12-10 統整設計)：角色檔、符卡、合奏、引擎裡放得出來"""
import json, os, random, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 th12 卡池還沒公開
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

# ---------------- 設計 (docs/dev/characters/th12.md「🎴 設計」) ----------------
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
RAR = {"N": ["N", "R", "SR"], "R": ["R", "SR", "SSR"], "SR": ["SR", "SSR", "UR"], "SSR": ["SSR", "UR", "LR"]}
TH12 = {   # id: (名字, emoji, 職業, 最低階, 卡牌稱號 低 / 中 / 高, 符卡名)
    "nazrin": ("娜茲玲", "🐭", "guide", "R", ("探寶的小小大將", "一流的尋寶鼠", "尋寶靈擺的賢將"), "視符「娜茲玲靈擺」"),
    "kogasa": ("多多良小傘", "☔", "guard", "R", ("愉快的遺忘之傘", "驚天動地的唐傘妖怪", "雨夜怪談的付喪神"), "雨符「雨夜怪談」"),
    "ichirin": ("雲居一輪", "☁️", "guard", "SR", ("守護與被守護的大輪", "一蓮托生的妖怪僧侶", "問答無用的入道使"), "拳符「天網Sandbag」"),
    "murasa": ("村紗水蜜", "⚓", "atk", "SR", ("水難事故的念縛靈", "悽慘的汪洋大海", "傾覆之錨的幽靈船長"), "傾覆「沉沒之錨」"),
    "shou": ("寅丸星", "🐯", "atk", "SR", ("毘沙門天的弟子", "升格的妖獸", "光輝寶塔的虎將"), "寶塔「光輝之寶」"),
    "byakuren": ("聖白蓮", "🪷", "sup", "SSR", ("被封印的大魔法使", "超越靈長類的阿闍梨", "魔神復誦的超人尼公"), "超人「聖白蓮」"),
    "nue": ("封獸鵺", "🔱", "atk", "SSR", ("未確認幻想飛行少女", "正體不明的正體", "平安京的惡夢"), "真相不明「恐怖的虹色UFO襲來」"),
    "hatate": ("姬海棠果", "📱", "scout", "SR", ("當代的念寫記者", "未經世故的妨礙記者", "足不出戶的狗仔隊"), "連拍「Rapid Shot」"),
    "sunny": ("桑尼米爾克", "☀️", "sup", "N", ("輝耀的日光", "喜歡惡作劇的日之光", "陽光直射的日之妖精"), "日符「Direct Sunlight」"),
    "luna": ("露娜切露德", "🌛", "scout", "N", ("靜謐的月之光", "最接近妖怪的妖精", "寂靜風暴的月之妖精"), "月光「Silent Storm」"),
    "star": ("斯塔薩菲雅", "🌟", "guide", "N", ("降臨的星光", "第一個開溜的妖精", "感知動靜的星之妖精"), "星符「Starlight Rain」"),
}
KIND = {"nazrin": "explore", "kogasa": "shield", "ichirin": "shield", "murasa": "damage", "shou": "damage", "byakuren": "buff",
        "nue": "damage", "hatate": "damage", "sunny": "heal", "luna": "control", "star": "explore"}
COST = {"nazrin": (6, 5), "kogasa": (8, 4), "ichirin": (8, 4), "murasa": (10, 4), "shou": (8, 3), "byakuren": (12, 5),
        "nue": (15, 5), "hatate": (10, 4), "sunny": (10, 5), "luna": (10, 5), "star": (6, 5)}
VARIANT = "汚撃倶彦徳黒絶呑郷戸"   # 卡面字型的異體字：資料要寫原字 (污擊俱彥德黑絕吞鄉戶)
PREFIX = ("Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・")

allc = load_characters()
chars = data.characters()
SP = data.spells()
ST = data.statuses()
with open(os.path.join(ROOT, "Database", "ura", "data", "spells", "th12.json"), encoding="utf-8") as f:
    OWN = {k: v for k, v in json.load(f).items() if not k.startswith("_")}

# ---------------- 角色檔 ----------------
check("th12 pool exists (unreleased)", __import__("Utils.gacha_pools", fromlist=["x"]).ALL_GACHA_POOLS.get("th12", {}).get("released") is False)
check("11 characters in Characters/TH12", sorted(f[:-5] for f in os.listdir(os.path.join(ROOT, "Characters", "TH12")) if f.endswith(".json")) == sorted(TH12))
check("class counts atk 3 / guard 2 / sup 2 / scout 2 / guide 2",
      sorted(v[2] for v in TH12.values()) == sorted(["atk"] * 3 + ["guard"] * 2 + ["sup"] * 2 + ["scout"] * 2 + ["guide"] * 2))
check("LR 2 (byakuren, nue)", sorted(c for c, v in TH12.items() if v[3] == "SSR") == ["byakuren", "nue"])
uuids = [c["gacha"]["uuid"] for c in allc.values()]
for cid, (name, emoji, cls, low, titles, spname) in TH12.items():
    c, u = allc.get(cid), chars.get(cid)
    check(f"{cid}: load_characters", c is not None)
    check(f"{cid}: data.characters", u is not None)
    if not c or not u:
        continue
    raw = open(os.path.join(ROOT, "Characters", "TH12", f"{cid}.json"), encoding="utf-8").read()   # 文字模式讀：Windows 的 autocrlf 簽出來是 CRLF (git 裡是 LF)
    check(f"{cid}: file format (4 spaces, LF, ends with newline)", raw == json.dumps(json.loads(raw), indent=4, ensure_ascii=False) + "\n")
    check(f"{cid}: name / emoji / category", c["name"] == name and c["emoji"] == emoji and c["category"] == "th12")
    rars = RAR[low]
    check(f"{cid}: rarities {c['gacha']['rarities']}", c["gacha"]["rarities"] == rars and u["rarities"] == rars and c["gacha"]["enabled"] is True)
    check(f"{cid}: class {u['class']}", u["class"] == cls and c["ura_class"] == cls)
    base = CLASS_BASE[cls]
    check(f"{cid}: base ±10% {u['base']}", all(abs(u["base"][k] / base[i] - 1) <= 0.1 + 1e-9 for i, k in enumerate(("hp", "atk", "def"))))
    check(f"{cid}: titles", c["gacha"]["titles"] == dict(zip(rars, titles)) and c["profile"]["title"] == titles[0])
    check(f"{cid}: titles ≤ 9 chars, no variant glyphs", all(len(t) <= 9 and not any(ch in t for ch in VARIANT) for t in titles))
    check(f"{cid}: profile", all(c["profile"].get(k) for k in ("title", "species", "ability", "description"))
          and not any(ch in c["profile"]["description"] + c["profile"]["ability"] for ch in VARIANT))
    check(f"{cid}: uuid {c['gacha']['uuid']}", re.fullmatch(r"th12-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", c["gacha"]["uuid"])
          and uuids.count(c["gacha"]["uuid"]) == 1)
    spw = c["special_powers"]
    check(f"{cid}: special power name", spw["id"] == f"{cid}_SP" and spw["name"] == spname)
    b, cd = COST[cid]
    for i, r in enumerate(rars):
        lv = spw["levels"][r]
        check(f"{cid} {r}: level", lv["id"] == f"{cid}_SP_{('I', 'II', 'III')[i]}" and lv["name"] == PREFIX[i] + spname
              and lv["type"] == KIND[cid] and lv["spent"] == b and lv["cooldown"] == cd)
        txt = DS.spell_text(cid, i)
        check(f"{cid} {r}: spell text", bool(txt) and lv["desc"] == txt)

# ---------------- 符卡 ----------------
check("spells/th12.json has exactly the 11", sorted(OWN) == sorted(TH12))
for cid in TH12:
    sp = SP.get(cid)
    check(f"{cid}: spell loaded", sp is not None and sp == OWN.get(cid))
    if not sp:
        continue
    check(f"{cid}: kind / b / cd", sp["kind"] == KIND[cid] and (sp["b"], sp["cd"]) == COST[cid] and len(sp["tiers"]) == 3)
    check(f"{cid}: statuses exist", all(e.get("status") is None or e["status"] in ST for e in sp["effects"]))
    check(f"{cid}: $ params in every tier", all(v[1:] in t for e in sp["effects"] for v in e.values()
                                             if isinstance(v, str) and v.startswith("$") for t in sp["tiers"]))
    check(f"{cid}: desc (one line, no numbers)", bool(sp.get("desc")) and not re.search(r"\d", sp["desc"]))
    check(f"{cid}: turns fixed (not $)", all(not isinstance(e.get("turns"), str) for e in sp["effects"]) or cid == "nazrin")
# 合奏：✨ 光之三妖精 (桑尼、露娜、斯塔)、🚢 聖輦船 (村紗、一輪)
ENS = {"sunny": "three_fairies", "luna": "three_fairies", "star": "three_fairies", "murasa": "palanquin", "ichirin": "palanquin"}
check("ensemble keys", {c: SP[c].get("ensemble") for c in TH12 if SP[c].get("ensemble")} == ENS)
check("three_fairies members", rules.ENSEMBLES["three_fairies"]["members"] == ("sunny", "luna", "star") and rules.ENSEMBLES["three_fairies"]["mult"] == 1.2)
check("palanquin members", rules.ENSEMBLES["palanquin"]["members"] == ("murasa", "ichirin") and rules.ENSEMBLES["palanquin"]["mult"] == 1.2)
# 固定、不放大的數字：千里眼 3 關、果 4 下、鵺 1/3、賽錢 × 1.2、回合數
check("star clairvoyance 3 fixed", [e.get("turns") for e in SP["star"]["effects"] if e.get("status") == "clairvoyance"] == [3])
check("hatate 4 hits fixed", SP["hatate"]["effects"][0]["hits"] == [4, 4])
check("nue chance 0.33 fixed x3", [e.get("chance") for e in SP["nue"]["effects"][1:]] == [0.33] * 3)
check("shou money 1.2 fixed", {"do": "money_mult", "value": 1.2} in SP["shou"]["effects"])
check("nazrin compass 1/2/3, sanity 20/30/40", [(t["s"], t["n"]) for t in SP["nazrin"]["tiers"]] == [(20, 1), (30, 2), (40, 3)])
check("outside: nazrin, star", sorted(c for c in TH12 if SP[c].get("outside")) == ["nazrin", "star"])
# 說明文字
check("desc nazrin", "寶箱羅盤〔R 1・SR 2・SSR 3〕次" in DS.spell_text("nazrin") and "常識度 +〔R 20・SR 30・SSR 40〕" in DS.spell_text("nazrin"))
check("desc star", "千里眼 3 關" in DS.spell_text("star") and "光之三妖精" in DS.spell_text("star") and "常識度的數字" in DS.spell_text("star"))
check("desc luna", "〔N 20%・R 25%・SR 30%〕機率 🔒 封印 1 回合" in DS.spell_text("luna") and "封印的數字 × 1.2" in DS.spell_text("luna"))
check("desc sunny", "回血量的數字 × 1.2" in DS.spell_text("sunny") and "疾風 2 回合" in DS.spell_text("sunny"))
check("desc murasa", "聖輦船" in DS.spell_text("murasa") and "傷害倍率、弱化・DEF 的數字 × 1.2" in DS.spell_text("murasa"))
check("desc ichirin", "護盾的數字 × 1.2" in DS.spell_text("ichirin") and "嘲諷 2 回合" in DS.spell_text("ichirin"))
check("desc shou", "賽錢 × 1.2（不疊）" in DS.spell_text("shou", 2) and "ATK × 3.5" in DS.spell_text("shou", 2))
check("desc nue", DS.spell_text("nue", 1).count("33% 機率") == 3 and "ATK × 1.4" in DS.spell_text("nue", 1))
check("desc hatate", DS.spell_text("hatate", 0).startswith("連打 4 下") and "取材" in DS.spell_text("hatate", 0))
check("desc kogasa", "夜盲 2 回合" in DS.spell_text("kogasa", 2) and "25%" in DS.spell_text("kogasa", 2))
check("desc byakuren", "強化・ATK 3 回合（ATK +30%）" in DS.spell_text("byakuren", 2) and "強化・DEF 3 回合（DEF +30%）" in DS.spell_text("byakuren", 2))
check("no ensemble text for others", all("聖輦船" not in DS.spell_text(c) and "光之三妖精" not in DS.spell_text(c) for c in TH12 if c not in ENS))

# ---------------- 引擎：每位都放得出來 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def new(team, seed="s1"):
    return R.new_run(seed, [card(c, r, i=i) for i, (c, r) in enumerate(team)], {}, 0, random.Random(5))
def battle(team, foes=("lost_spirit", "lost_spirit"), kind="normal", floor=1):
    r = new(team); r["floor"] = floor
    combat.start(r, kind, list(foes), Rng())
    return r
def solo_turn(b):   # 我方這回合可以多動幾次，放符卡後不會馬上進敵方回合
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def foe_ids(b): return [f["uid"] for f in b["battle"]["foes"] if f["alive"]]

cast_ok = {}
for cid, v in TH12.items():
    for i, r in enumerate(RAR[v[3]]):
        b = battle(((cid, r), ("marisa", "SR"), ("meiling", "SR")), foes=("ura_mokou", "bamboo_wraith"), kind="boss", floor=10)
        solo_turn(b)
        tgt = foe_ids(b)[0] if SP[cid]["target"] == "enemy_one" else None
        why = R.battle_action(b, "spell", Rng(), uid="p0", target=tgt)
        cast_ok[(cid, r)] = (why is None and 50 - SP[cid]["b"] <= b["b"] <= 50 - SP[cid]["b"] + 2   # 打倒一隻 +1 B
                             and b["party"][0]["cd"] > 0 and any(chars[cid]["spell_name"] in x for x in b["battle"]["log"]))
check(f"every TH12 spell casts in battle {[k for k, v in cast_ok.items() if not v]}", all(cast_ok.values()) and len(cast_ok) == 33)

# 🐭 娜茲玲：選門時也能放；常識度 + 寶箱羅盤〔1・2・3〕次；再放取多的、不相加；下一個「自由選門」的關卡一定有寶箱門
r = new((("nazrin", "SR"),)); r["sanity"], r["b"] = 500, 50
check("nazrin outside cast", R.cast_outside(r, "p0", Rng()) is None and r["sanity"] == 530
      and status.find(r["team"], "compass")["left"] == 2 and r["b"] == 44 and r["party"][0]["cd"] > 0)
r["party"][0]["cd"] = 0
R.cast_outside(r, "p0", Rng())
check("compass re-cast takes max (not 4)", status.find(r["team"], "compass")["left"] == 2)
doors = R.gen_doors(r, 2, random.Random(1))   # 第 2 關固定戰鬥：不用掉
check("battle floor keeps compass", status.find(r["team"], "compass")["left"] == 2 and all(d["type"] in ("battle", "elite") for d in doors))
seen = []
for fl, sd in ((3, 2), (5, 3), (7, 4)):
    doors = R.gen_doors(r, fl, random.Random(sd))
    seen.append(any(d["type"] == "chest" and not d.get("hidden") for d in doors))
check(f"compass forces chest twice then stops {seen}", seen[:2] == [True, True] and not status.has(r["team"], "compass"))
r = new((("nazrin", "SSR"),)); r["b"] = 50
R.cast_outside(r, "p0", Rng())
check("nazrin SSR 3 compasses", status.find(r["team"], "compass")["left"] == 3)
b = battle((("nazrin", "R"), ("marisa", "SR")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("nazrin in battle too", status.find(b["team"], "compass")["left"] == 1)

# 🌟 斯塔：選門時也能放；千里眼 3 關 (不分階級、不被合奏放大)；✨ 合奏 常識度 × 1.2
r = new((("star", "SR"),)); r["sanity"], r["b"] = 500, 50
check("star outside cast", R.cast_outside(r, "p0", Rng()) is None and r["sanity"] == 540 and status.find(r["team"], "clairvoyance")["left"] == 3)
FAIRIES = (("sunny", "SR"), ("luna", "SR"), ("star", "SR"))
r = new(FAIRIES); r["sanity"], r["b"] = 500, 50
R.cast_outside(r, "p2", Rng())
check(f"three fairies star sanity x1.2 ({r['sanity']})", r["sanity"] == 548 and status.find(r["team"], "clairvoyance")["left"] == 3)
r = new(FAIRIES); r["sanity"], r["b"] = 500, 50; r["party"][0]["alive"] = False
R.cast_outside(r, "p2", Rng())
check("three fairies needs all alive", r["sanity"] == 540)

# ☀️ 桑尼：全隊回血 + 自己疾風；✨ 合奏 回血 × 1.2
for team, want in (((("sunny", "SR"), ("marisa", "SR"), ("meiling", "SR")), 0.25), (FAIRIES, 0.3)):
    b = battle(team)
    for m in b["party"]:
        m["hp"] = 1
    solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
    healed = [m["hp"] - 1 for m in b["party"]]
    exp = [max(1, rules.round_half(combat.max_hp(m) * want)) for m in b["party"]]
    check(f"sunny heal {want} {healed} vs {exp}", healed == exp and status.has(b["party"][0], "gale"))

# 🌛 露娜：敵人全體各自抽封印；✨ 合奏 機率 × 1.2；BOSS 無效
b = battle((("luna", "SR"), ("marisa", "SR")))
solo_turn(b); R.battle_action(b, "spell", Rng([0.29, 0.33]), uid="p0")
check("luna seal 30%", [status.has(f, "seal") for f in b["battle"]["foes"]] == [True, False])
b = battle(FAIRIES)
solo_turn(b); R.battle_action(b, "spell", Rng([0.35, 0.37]), uid="p1")
check("three fairies luna 36%", [status.has(f, "seal") for f in b["battle"]["foes"]] == [True, False] and any("光之三妖精" in x for x in b["battle"]["log"]))
b = battle((("luna", "SR"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng([0.0]), uid="p0")
check("luna seal boss immune", not status.has(b["battle"]["foes"][0], "seal"))
b = battle((("luna", "SR"), ("marisa", "SR")))
foe = b["battle"]["foes"][0]; status.apply(foe, "seal", turns=1)
hp0 = [m["hp"] for m in b["party"]]
b["battle"]["foes"][1]["skills"] = []; b["battle"]["foes"][1]["alive"] = False
combat.enemy_phase(b, Rng())
check("sealed foe skips its turn", any("動不了" in x for x in b["battle"]["log"]) and [m["hp"] for m in b["party"]] == hp0)

# ☔ 小傘：自己嘲諷 + 敵人全體夜盲〔15・20・25%〕
b = battle((("kogasa", "SSR"), ("marisa", "SR")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("kogasa taunt + night blind 25%", status.has(b["party"][0], "taunt")
      and all(abs(status.find(f, "night_blind")["value"] - 0.25) < 1e-9 for f in b["battle"]["foes"]))

# ☁️ 一輪：自己嘲諷 + 全隊護盾；🚢 聖輦船 × 1.2
b = battle((("ichirin", "SR"), ("marisa", "SR")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("ichirin taunt + shield 25%", status.has(b["party"][0], "taunt") and all(abs(status.find(m, "shield")["value"] - 0.25) < 1e-9 for m in b["party"]))
PAL = (("murasa", "SR"), ("ichirin", "SR"), ("marisa", "SR"))
b = battle(PAL)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
check("palanquin ichirin shield 30%", all(abs(status.find(m, "shield")["value"] - 0.3) < 1e-9 for m in b["party"]) and any("聖輦船" in x for x in b["battle"]["log"]))

# ⚓ 村紗：單體 + 打中的弱化・DEF；🚢 聖輦船連傷害倍率也放大 (跟守矢一家一樣)
def murasa_hit(team, uid="p0"):
    b = battle(team, foes=("ura_mokou",), kind="boss", floor=10)
    boss = b["battle"]["foes"][0]
    solo_turn(b); hp0 = boss["hp"]
    R.battle_action(b, "spell", Rng(), uid=uid, target=boss["uid"])
    return b, boss, hp0 - boss["hp"]
b1, boss1, d1 = murasa_hit((("murasa", "SR"), ("marisa", "SR")))
b2, boss2, d2 = murasa_hit(PAL)
check("murasa debuff_def 15%", abs(status.find(boss1, "debuff_def")["value"] - 0.15) < 1e-9 and status.find(boss1, "debuff_def")["left"] == 3)
check("palanquin murasa def 18%", abs(status.find(boss2, "debuff_def")["value"] - 0.18) < 1e-9)
check(f"palanquin murasa dmg x1.2 ({d1} ➔ {d2})", abs(d2 / d1 - 1.2) < 0.02)
b = battle(PAL); b["party"][1]["alive"] = False
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target=foe_ids(b)[0])
check("palanquin needs ichirin alive", not any("聖輦船" in x for x in b["battle"]["log"]))

# 🐯 寅丸星：這場的賽錢 × 1.2；跟小惡魔 1.3 不疊取高的；跟招財貓 × 1.5 相乘 (結算 money_mult × spell_money)
b = battle((("shou", "SR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("shou spell money 1.2", b["battle"]["spell_money"] == 1.2)
b = battle((("shou", "SR"), ("koakuma", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1", target="e0"); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check(f"shou + koakuma no stack ({b['battle']['spell_money']})", b["battle"]["spell_money"] == 1.3)
r = new((("shou", "SR"),)); r["floor"] = 10
status.apply(r["team"], "lucky_cat")
combat.start(r, "boss", ["ura_mokou"], Rng())
solo_turn(r); R.battle_action(r, "spell", Rng(), uid="p0", target="e0")
check("shou x lucky cat = 1.8", r["phase"] == "battle" and abs(r["battle"]["money_mult"] * r["battle"]["spell_money"] - 1.8) < 1e-9)
_orig_loot = R.foe_loot
seen_mult = []
R.foe_loot = lambda run, kind, rng, mult=1.0: (seen_mult.append(mult), {"items": {}, "materials": {}, "treasures": [], "relics": [], "money": 0})[1]
b = battle((("shou", "SR"),), foes=("lost_spirit",))
status.apply(b["team"], "lucky_cat")
b["battle"]["money_mult"], b["battle"]["spell_money"] = 1.5, 1.2
b["battle"]["killed"].append({"eid": "lost_spirit", "kind": "normal", "how": "killed"})
for f in b["battle"]["foes"]:
    f["alive"] = False
R._after_battle_step(b, Rng())
R.foe_loot = _orig_loot
check(f"settle mult = money_mult x spell_money {seen_mult}", len(seen_mult) == 1 and abs(seen_mult[0] - 1.8) < 1e-9)

# 🪷 白蓮：全隊強化・ATK + 強化・DEF (同一個數字)
b = battle((("byakuren", "LR"), ("marisa", "SR"), ("meiling", "SR")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("byakuren atk + def 30% x3 turns", all(abs(status.find(m, "buff_atk")["value"] - 0.3) < 1e-9 and abs(status.find(m, "buff_def")["value"] - 0.3) < 1e-9
                                             and status.find(m, "buff_atk")["left"] == 3 for m in b["party"]))
check("byakuren stat mult", abs(status.stat_mult(b["party"][1], "atk_pct") - 1.3) < 1e-9 and abs(status.stat_mult(b["party"][1], "def_pct") - 1.3) < 1e-9)

# 🔱 鵺：全體 + 打中的每一隻各自抽三種 (各 33%，分開抽)
b = battle((("nue", "UR"),), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng([0.1, 0.5, 0.2]), uid="p0")
check("nue rolls 3 separately (def yes, atk no, blind yes)", status.has(boss, "debuff_def") and not status.has(boss, "debuff_atk")
      and abs(status.find(boss, "night_blind")["value"] - 0.2) < 1e-9 and status.find(boss, "debuff_def")["left"] == 3)
b = battle((("nue", "LR"),), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng([0.34, 0.34, 0.34]), uid="p0")
check("nue 0.34 misses all", not any(status.has(boss, s) for s in ("debuff_def", "debuff_atk", "night_blind")) and boss["hp"] < combat.max_hp(boss))
b = battle((("nue", "SSR"),), foes=("ura_mokou", "bamboo_wraith"), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng([0.0] * 6), uid="p0")
check("nue each foe rolls", all(status.has(f, s) for f in b["battle"]["foes"] if f["alive"] for s in ("debuff_def", "debuff_atk", "night_blind")))

# 📱 果：連打 4 下 + 打中的取材 (後放的蓋掉：跟文同一個狀態)
b = battle((("hatate", "UR"),), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("hatate 4 hits + scoop 15%", any("打了 4 下" in x for x in b["battle"]["log"]) and abs(status.find(boss, "scoop")["value"] - 0.15) < 1e-9)
b = battle((("aya", "UR"), ("hatate", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0"); R.battle_action(b, "spell", Rng(), uid="p1")
check("scoop: later cast overwrites (aya 20% ➔ hatate 10%)", abs(status.find(boss, "scoop")["value"] - 0.1) < 1e-9)

# ---------------- 自動玩家整局 (模擬用的 tools/ura_sim/spells.py) ----------------
import importlib.util
spec = importlib.util.spec_from_file_location("ura_sim", os.path.join(ROOT, "tools", "ura_sim", "spells.py"))
sim = importlib.util.module_from_spec(spec); spec.loader.exec_module(sim)
check("sim heal kind sunny", sim.heal_kind("sunny") == "healall")
res = [sim.play(t, dict(sim.BAGS["重裝"]), random.Random(i), 2) for i, t in enumerate((
    [("murasa", "UR", 0.9), ("ichirin", "UR", 0.9), ("byakuren", "LR", 0.9)],
    [("shou", "UR", 0.9), ("kogasa", "SSR", 0.9), ("sunny", "SR", 0.9)],
    [("nue", "LR", 0.9), ("hatate", "UR", 0.9), ("nazrin", "SSR", 0.9)],
    list(((c, r, 0.9) for c, r in FAIRIES))))]
check(f"full runs {[x['floor'] for x in res]}", all(x["floor"] >= 3 for x in res) and all(json.loads(json.dumps(x)) == x for x in res))

print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

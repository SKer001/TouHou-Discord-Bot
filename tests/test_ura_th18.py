"""🐲 TH18 虹龍洞 8 位 (2026-12-10 建檔，設計 docs/dev/characters/th18.md「🎴 設計」)：角色檔、符卡、說明、合奏、戰鬥中放得出來
只檢查這一代；全部角色的數量、其他代的資料不在這裡檢查。"""
import os, random, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # th18 卡池還沒公開
from Database.ura import combat, data, rules, status, run as R
from Database.ura import describe as DS
from Utils.character_data import load_characters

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

# ---------------- 設計 ----------------
DESIGN = {   # id: (名字, emoji, 職業, 階級, 稱號 低/中/高, 符卡名, kind, B, 冷卻)
    "mike": ("豪德寺三花", "🐱", "guard", ["R", "SR", "SSR"], ["生意興隆的吉祥物", "在黑市也是招財貓", "彈幕萬來的三花"], "招符「彈災招福」", "shield", 8, 4),
    "takane": ("山城高嶺", "🌲", "guide", ["R", "SR", "SSR"], ["深山的經商妖怪", "黑市的開設者", "操縱森林之氣的山童"], "森符「木隱的技術」", "explore", 6, 5),
    "sannyo": ("駒草山如", "🎲", "sup", ["SR", "SSR", "UR"], ["棲息於高地的山女郎", "坐莊賭場的一枝花", "殺戮的山之女王"], "山花「殺戮的駒草」", "buff", 8, 4),
    "misumaru": ("玉造魅須丸", "📿", "guard", ["SR", "SSR", "UR"], ["真正的勾玉匠人", "博麗陰陽玉的製作者", "虹龍陰陽玉的女王"], "玉符「虹龍陰陽玉」", "shield", 8, 4),
    "tsukasa": ("菅牧典", "👂", "scout", ["N", "R", "SR"], ["耳邊低語的邪惡白狐", "飯綱丸的得力助手", "乘虛而入的管狐"], "管狐「Cylinder Fox」", "control", 8, 4),
    "megumu": ("飯綱丸龍", "🌠", "guide", ["SR", "SSR", "UR"], ["鴉天狗的首領", "最愛祭典的大天狗", "星火燎原的天狗大將"], "光馬「天馬行空之舞」", "explore", 8, 6),
    "chimata": ("天弓千亦", "🌈", "atk", ["SSR", "UR", "LR"], ["無主物之神", "月虹市場的女神", "剝奪所有權的神明"], "「Bullet Market」", "damage", 15, 5),
    "momoyo": ("姬蟲百百世", "⛏️", "atk", ["SSR", "UR", "LR"], ["漆黑的噬龍者", "很受妖怪歡迎的蜈蚣", "蠱毒的美食家"], "大蜈蚣「噬龍者」", "damage", 10, 4),
}
TIERS = {   # 符卡數字照設計 (不能自己改)
    "mike": [{"v": 0.2}, {"v": 0.25}, {"v": 0.3}],
    "takane": [{"s": 20}, {"s": 30}, {"s": 40}],
    "sannyo": [{"a": 0.15, "c": 0.2}, {"a": 0.2, "c": 0.25}, {"a": 0.25, "c": 0.3}],
    "misumaru": [{"s": 0.25}, {"s": 0.3}, {"s": 0.35}],
    "tsukasa": [{"d": 0.1, "c": 0.5}, {"d": 0.15, "c": 0.6}, {"d": 0.2, "c": 0.7}],
    "megumu": [{"s": 30}, {"s": 40}, {"s": 50}],
    "chimata": [{"m": 1.1, "d": 0.15}, {"m": 1.4, "d": 0.2}, {"m": 1.7, "d": 0.25}],
    "momoyo": [{"m": 2.5}, {"m": 3.0}, {"m": 3.5}],
}
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
VARIANTS = set("汚撃倶彦徳黒絶呑郷戸妬葱沈猫剥莱鎌緑歴徴虚")   # 卡面字型的異體字 (資料要寫原字，tools/card_art/card.py 的 GLYPH_FALLBACK 會換)
PREFIX = ["Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・"]
IDS = list(DESIGN)

# ---------------- 角色檔 ----------------
raw = load_characters()
chars = data.characters()
SP = data.spells()
for cid, (name, emoji, cls, rar, titles, spname, kind, b, cd) in DESIGN.items():
    c, u = raw.get(cid), chars.get(cid)
    check(f"{cid} loaded (load_characters + ura)", c is not None and u is not None)
    if not c or not u:
        continue
    check(f"{cid} name / emoji / category", c["name"] == name and c["emoji"] == emoji and c["category"] == "th18")
    check(f"{cid} file in Characters/TH18", os.path.isfile(os.path.join(ROOT, "Characters", "TH18", f"{cid}.json")))
    check(f"{cid} class {u['class']}", u["class"] == cls and c["ura_class"] == cls)
    check(f"{cid} rarities {u['rarities']}", u["rarities"] == rar and rules.RARITIES.index(rar[1]) == rules.RARITIES.index(rar[0]) + 1
          and rules.RARITIES.index(rar[2]) == rules.RARITIES.index(rar[0]) + 2)
    base = CLASS_BASE[cls]
    check(f"{cid} base ±10% {u['base']}", all(abs(u["base"][k] / base[i] - 1) <= 0.1 + 1e-9 for i, k in enumerate(("hp", "atk", "def"))))
    g = c["gacha"]
    check(f"{cid} gacha enabled / uuid {g['uuid']}", g["enabled"] is True and re.fullmatch(r"th18-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", g["uuid"]))
    check(f"{cid} titles", g["titles"] == dict(zip(rar, titles)))
    for t in titles:
        check(f"{cid} title {t} ≤ 9 字、沒有異體字", 0 < len(t) <= 9 and not (set(t) & VARIANTS))
    check(f"{cid} titles distinct", len(set(titles)) == 3)
    p = c["profile"]
    check(f"{cid} profile", p["title"] == titles[0] and all(p.get(k) for k in ("species", "ability", "description"))
          and not (set(p["title"]) & VARIANTS))
    s = c["special_powers"]
    check(f"{cid} SP id / name", s["id"] == f"{cid}_SP" and s["name"] == spname and list(s["levels"]) == rar)
    for i, r in enumerate(rar):
        lv = s["levels"][r]
        check(f"{cid} {r} level", lv["id"] == f"{cid}_SP_{['I', 'II', 'III'][i]}" and lv["name"] == PREFIX[i] + spname
              and lv["type"] == kind and lv["spent"] == b and lv["cooldown"] == cd)
        check(f"{cid} {r} desc = spell_text", lv["desc"] == DS.spell_text(cid, i) and lv["desc"])
mine = {raw[c]["gacha"]["uuid"] for c in IDS if c in raw}
others = [c["gacha"].get("uuid") for k, c in raw.items() if k not in IDS]
check("th18 uuids unique", len(mine) == 8 and not (mine & set(others)))
check("th18 classes 2/2/1/1/2", sorted(chars[c]["class"] for c in IDS if c in chars)
      == sorted(["atk"] * 2 + ["guard"] * 2 + ["sup"] + ["scout"] + ["guide"] * 2))

# ---------------- 符卡 ----------------
ST = data.statuses()
for cid, (*_, kind, b, cd) in DESIGN.items():
    sp = SP.get(cid)
    check(f"{cid} spell exists", sp is not None)
    if not sp:
        continue
    check(f"{cid} spell kind / B / cd", sp["kind"] == kind and sp["b"] == b and sp["cd"] == cd)
    check(f"{cid} tiers = design", sp["tiers"] == TIERS[cid])
    check(f"{cid} statuses exist", all(e.get("status") is None or e["status"] in ST for e in sp["effects"]))
    check(f"{cid} desc (定位)", isinstance(sp.get("desc"), str) and sp["desc"])
    check(f"{cid} not outside", not sp.get("outside"))
    for i in range(3):
        t = DS.spell_text(cid, i)
        check(f"{cid} tier {i} text", t and "$" not in t and "None" not in t)
    check(f"{cid} full text", DS.spell_text(cid) and "〔" in DS.spell_text(cid))
# 固定、不放大的數字寫成數字 (不是 $)
eff = lambda cid, key, val: next(e for e in SP[cid]["effects"] if e.get(key) == val)
check("mike money × 1.3 fixed", eff("mike", "do", "money_mult")["value"] == 1.3)
check("mike taunt / def 2 rounds", eff("mike", "status", "taunt")["turns"] == 2 and eff("mike", "status", "buff_def")["turns"] == 2
      and eff("mike", "status", "buff_def")["to"] == "self")
check("takane compass 1 (team)", eff("takane", "status", "compass")["turns"] == 1 and eff("takane", "status", "compass")["to"] == "team")
check("megumu clairvoyance 3 fixed", eff("megumu", "status", "clairvoyance")["turns"] == 3)
check("momoyo vs_strong 1.2 / drain 15% fixed", eff("momoyo", "do", "damage")["vs_strong"] == 1.2 and eff("momoyo", "do", "damage")["drain"] == 0.15)
check("tsukasa boss chance 0.5", eff("tsukasa", "status", "wave_confusion")["boss_chance"] == 0.5)
check("sannyo sleep 1 round", eff("sannyo", "status", "sleep")["turns"] == 1 and eff("sannyo", "status", "sleep")["to"] == "enemies")
# 🌈 月虹市場：只有龍、千亦、百百世；能力卡販子 (三花、高嶺) 不做
check("rainbow_market members", set(rules.ENSEMBLES["rainbow_market"]["members"]) == {"megumu", "chimata", "momoyo"}
      and rules.ENSEMBLES["rainbow_market"]["mult"] == 1.2)
check("ensemble keys", all(SP[c].get("ensemble") == "rainbow_market" for c in ("megumu", "chimata", "momoyo"))
      and not any(SP[c].get("ensemble") for c in ("mike", "takane", "sannyo", "misumaru", "tsukasa")))
check("no card_vendors", "card_vendors" not in rules.ENSEMBLES)
ens_txt = DS.spell_text("chimata")
check("chimata ensemble text", "🌈 月虹市場" in ens_txt and "飯綱丸龍、天弓千亦、姬蟲百百世" in ens_txt and "傷害倍率、弱化・DEF" in ens_txt)
check("megumu ensemble text (常識度 only)", DS.spell_text("megumu").endswith("常識度的數字 × 1.2"))
check("momoyo ensemble text", DS.spell_text("momoyo").endswith("傷害倍率的數字 × 1.2"))
check("desc texts", "賽錢 × 1.3" in DS.spell_text("mike") and "寶箱羅盤 1 次" in DS.spell_text("takane")
      and "BOSS 無效" in DS.spell_text("sannyo") and "BOSS 機率減半" in DS.spell_text("tsukasa")
      and "千里眼 3 關" in DS.spell_text("megumu") and "回自己造成傷害的 15% HP" in DS.spell_text("momoyo")
      and "下一次受到的傷害少〔SR 25%・SSR 30%・UR 35%〕" in DS.spell_text("misumaru"))

# ---------------- 戰鬥 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def new(team, bag=None, seed="s1", rng=None):
    return R.new_run(seed, [card(c, r, i=i) for i, (c, r) in enumerate(team)], bag or {}, 0, rng or random.Random(5))
def battle(team, foes=("lost_spirit",), kind="normal", floor=1):
    r = new(team=team)
    r["floor"] = floor
    combat.start(r, kind, list(foes), Rng())
    return r
def solo_turn(b):   # 我方這回合可以多動幾次，放符卡後不會馬上進敵方回合
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def spy(fn):   # 記下 combat.deal 的倍率
    got = []
    orig = combat.deal
    def deal(run, attacker, target, mult, rng, **kw):
        if attacker is not None and attacker.get("side") == combat.ALLY:
            got.append(round(mult, 6))
        return orig(run, attacker, target, mult, rng, **kw)
    combat.deal = deal
    try:
        fn()
    finally:
        combat.deal = orig
    return got

# 每一位都放得出來 (每一檔)
for cid, (_, _, _, rar, *_rest) in DESIGN.items():
    for r in rar:
        b = battle(team=((cid, r), ("marisa", "SR")), foes=("bamboo_wraith", "bamboo_wraith"))
        solo_turn(b)
        sp = SP[cid]
        tgt = "e0" if sp["target"] == "enemy_one" else "p1" if sp["target"] == "ally_one" else None
        why = R.battle_action(b, "spell", Rng(), uid="p0", target=tgt)
        check(f"{cid} {r} casts ({why})", why is None and b["party"][0]["cd"] > 0)

# 🐱 三花：自己嘲諷 + 強化・DEF 2 回合 + 這場賽錢 × 1.3 (不疊，跟小惡魔一樣取高的)
b = battle(team=(("mike", "SR"), ("marisa", "SR")), foes=("lost_spirit",))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
mk = b["party"][0]
check("mike taunt + def 25% 2 rounds", status.has(mk, "taunt") and abs(status.find(mk, "buff_def")["value"] - 0.25) < 1e-9
      and status.find(mk, "buff_def")["left"] == 2 and not status.has(b["party"][1], "buff_def"))
check("mike money x1.3", b["battle"]["spell_money"] == 1.3)
b = battle(team=(("mike", "SSR"), ("koakuma", "SR")), foes=("lost_spirit",))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0"); R.battle_action(b, "spell", Rng(), uid="p1")
check("mike + koakuma money not stacked", b["battle"]["spell_money"] == 1.3)
_orig_loot = R.foe_loot
seen_mult = []
R.foe_loot = lambda run, kind, rng, mult=1.0: (seen_mult.append(mult), {"items": {}, "materials": {}, "treasures": [], "relics": [], "money": 100})[1]
b = battle(team=(("mike", "SR"),), foes=("lost_spirit",))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
b["battle"]["killed"].append({"eid": "lost_spirit", "kind": "normal", "how": "killed"})
for f in b["battle"]["foes"]:
    f["alive"] = False
R._after_battle_step(b, Rng())
R.foe_loot = _orig_loot
check(f"mike money multiplier reaches loot {seen_mult}", seen_mult and abs(seen_mult[0] - 1.3) < 1e-9)

# 🌲 高嶺：常識度 + 🧭 寶箱羅盤 (下一個能選門的關卡多一扇寶箱門；固定戰鬥關不會用掉)；戰鬥中才能放
b = battle(team=(("takane", "SR"),), foes=("lost_spirit",))
b["sanity"] = 500
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("takane sanity +30 & compass", b["sanity"] == 530 and status.find(b["team"], "compass")["left"] == 1)
r = new(team=(("takane", "SR"),)); r["b"] = 50
check("takane not outside", R.cast_outside(r, "p0", Rng()) is not None)
r = new(team=(("takane", "SR"),))
status.apply(r["team"], "compass", turns=1)
fixed = R.gen_doors(r, 2, random.Random(1))   # 第 2 關固定戰鬥
check("compass kept on fixed battle floor", status.has(r["team"], "compass") and all(d["type"] in ("battle", "elite") for d in fixed))
doors = R.gen_doors(r, 3, random.Random(1))
check("compass forces a chest", any(d["type"] == "chest" for d in doors) and not status.has(r["team"], "compass"))

# 🎲 山如：全隊強化・ATK + 敵人全體各有機率睡著 (BOSS 無效)
b = battle(team=(("sannyo", "SR"), ("marisa", "SR")), foes=("bamboo_wraith", "bamboo_wraith"))
solo_turn(b); R.battle_action(b, "spell", Rng([0.0, 0.5]), uid="p0")
fs = b["battle"]["foes"]
check("sannyo atk +15% all", all(abs(status.find(m, "buff_atk")["value"] - 0.15) < 1e-9 for m in b["party"]))
check("sannyo sleep 20%: first yes, second no", status.has(fs[0], "sleep") and not status.has(fs[1], "sleep"))
b = battle(team=(("sannyo", "UR"),), foes=("bamboo_wraith",))
solo_turn(b); R.battle_action(b, "spell", Rng([0.29]), uid="p0")
check("sannyo UR sleep 30%", status.has(b["battle"]["foes"][0], "sleep"))
b = battle(team=(("sannyo", "UR"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng([0.0, 0.0]), uid="p0")
check("sannyo sleep boss immune", not status.has(b["battle"]["foes"][0], "sleep"))

# 📿 魅須丸：自己嘲諷 + 全隊護盾
b = battle(team=(("misumaru", "SR"), ("marisa", "SR"), ("daiyousei", "SR")), foes=("lost_spirit",))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("misumaru taunt self only", status.has(b["party"][0], "taunt") and not status.has(b["party"][1], "taunt"))
check("misumaru shield 25% all", all(abs(status.find(m, "shield")["value"] - 0.25) < 1e-9 for m in b["party"]))

# 👂 典：一隻敵人弱化・DEF (一定中) + 那隻再擲波長錯亂 (BOSS 機率減半)
b = battle(team=(("tsukasa", "SR"),), foes=("bamboo_wraith", "bamboo_wraith"))
solo_turn(b); R.battle_action(b, "spell", Rng([0.69]), uid="p0", target="e1")
fs = b["battle"]["foes"]
check("tsukasa def -20% on target only", abs(status.find(fs[1], "debuff_def")["value"] - 0.2) < 1e-9 and not status.has(fs[0], "debuff_def"))
check("tsukasa confusion 70%", status.has(fs[1], "wave_confusion") and not status.has(fs[0], "wave_confusion"))
b = battle(team=(("tsukasa", "SR"),), foes=("bamboo_wraith",))
solo_turn(b); R.battle_action(b, "spell", Rng([0.7]), uid="p0", target="e0")
check("tsukasa confusion miss", status.has(b["battle"]["foes"][0], "debuff_def") and not status.has(b["battle"]["foes"][0], "wave_confusion"))
for roll, want in ((0.34, True), (0.36, False)):
    b = battle(team=(("tsukasa", "SR"),), foes=("ura_mokou",), kind="boss", floor=10)
    solo_turn(b); R.battle_action(b, "spell", Rng([roll]), uid="p0", target="e0")
    check(f"tsukasa boss chance 35% (roll {roll})", status.has(b["battle"]["foes"][0], "wave_confusion") == want)

# 🌠 龍：常識度 + 隊伍千里眼 3 關
b = battle(team=(("megumu", "SR"),), foes=("lost_spirit",))
b["sanity"] = 500
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("megumu sanity +30 & clairvoyance 3", b["sanity"] == 530 and status.find(b["team"], "clairvoyance")["left"] == 3)

# 🌈 千亦：全體 + 敵人全體弱化・DEF；⛏️ 百百世：單體 (強敵再 × 1.2) + 吸血 15%
b = battle(team=(("chimata", "SSR"),), foes=("bamboo_wraith", "bamboo_wraith"))
for f in b["battle"]["foes"]:
    f["base_hp"] = f["hp"] = 9999   # 打不死，看弱化
solo_turn(b)
mults = spy(lambda: R.battle_action(b, "spell", Rng(), uid="p0"))
check(f"chimata aoe x1.1 {mults}", mults == [1.1, 1.1])
check("chimata debuff_def 15% all", all(abs(status.find(f, "debuff_def")["value"] - 0.15) < 1e-9 for f in combat.living(b["battle"]["foes"])))
for foes, kind, floor, want in ((("bamboo_wraith",), "normal", 1, 2.5), (("ura_mokou",), "boss", 10, 3.0)):
    b = battle(team=(("momoyo", "SSR"),), foes=foes, kind=kind, floor=floor)
    solo_turn(b)
    mm = b["party"][0]
    mm["hp"] = 10
    foe = b["battle"]["foes"][0]
    hp0 = foe["hp"]
    mults = spy(lambda: R.battle_action(b, "spell", Rng(), uid="p0", target="e0"))
    dealt = hp0 - max(0, foe["hp"])
    check(f"momoyo x{want} ({kind}) {mults}", mults == [want])
    check(f"momoyo drain 15% ({mm['hp'] - 10} of {dealt})", mm["hp"] - 10 == min(combat.max_hp(mm) - 10, max(1, rules.round_half(dealt * 0.15))))

# 🌈 月虹市場 (三人都在、活著) ➔ 龍的常識度、千亦的倍率 / 弱化、百百世的倍率 × 1.2；千里眼、吸血、強敵 × 1.2 不放大
TRIO = (("megumu", "SR"), ("chimata", "SSR"), ("momoyo", "SSR"))
b = battle(team=TRIO, foes=("ura_mokou",), kind="boss", floor=10)
b["sanity"] = 500
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("rainbow megumu sanity x1.2", b["sanity"] == 536 and status.find(b["team"], "clairvoyance")["left"] == 3
      and any("月虹市場" in x for x in b["battle"]["log"]))
mults = spy(lambda: R.battle_action(b, "spell", Rng(), uid="p1"))
check(f"rainbow chimata x1.2 {mults}", mults == [round(1.1 * 1.2, 6)]
      and abs(status.find(b["battle"]["foes"][0], "debuff_def")["value"] - 0.18) < 1e-9)
mo = b["party"][2]
mo["hp"] = 10
foe = b["battle"]["foes"][0]
hp0 = foe["hp"]
mults = spy(lambda: R.battle_action(b, "spell", Rng(), uid="p2", target="e0"))
dealt = hp0 - max(0, foe["hp"])
check(f"rainbow momoyo 2.5 x1.2 x1.2 boss {mults}", mults == [round(2.5 * 1.2 * 1.2, 6)])
check("rainbow momoyo drain still 15%", mo["hp"] - 10 == min(combat.max_hp(mo) - 10, max(1, rules.round_half(dealt * 0.15))))
b = battle(team=TRIO, foes=("ura_mokou",), kind="boss", floor=10)
b["party"][2]["alive"], b["party"][2]["hp"] = False, 0
b["sanity"] = 500
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("rainbow off when a member is down", b["sanity"] == 530)
b = battle(team=(("megumu", "SR"), ("chimata", "SSR"), ("tsukasa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
b["sanity"] = 500
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("rainbow needs all three (典 doesn't count)", b["sanity"] == 530)

print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

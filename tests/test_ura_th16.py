"""⭐ TH16 東方天空璋 7 位 (2026-12-10 玩法 session 子代理建檔)：角色檔、符卡、新狀態、合奏、戰鬥中放符卡"""
import json, os, random, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 th16 卡池還沒公開
from Utils.character_data import load_characters
from Database.ura import combat, data, rules, status, run as R
from Database.ura import describe as DS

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

# ---------------- 設計 (docs/dev/characters/th16.md「🎴 設計」) ----------------
TH16 = {   # id: (名字, emoji, 職業, 階級, 卡牌稱號 低/中/高, 圖鑑稱號)
    "eternity": ("愛塔妮緹拉爾瓦", "🌞", "scout", ["R", "SR", "SSR"], ["接近神的蝴蝶妖精", "仲夏的鳳蝶妖精", "播撒鱗粉的常夜神"], "接近神的蝴蝶妖精"),
    "nemuno": ("坂田合歡", "🔪", "guard", ["R", "SR", "SSR"], ["跨越浮世門關的山姥", "深山聖域的主人", "研磨鬼菜刀的山姥"], "跨越浮世門關的山姥"),
    "aunn": ("高麗野阿吽", "🦁", "guard", ["SR", "SSR", "UR"], ["醉心神佛的守護神獸", "天真爛漫狛犬", "單人式阿吽的呼吸"], "醉心神佛的守護神獸"),
    "narumi": ("矢田寺成美", "🗿", "guide", ["SR", "SSR", "UR"], ["垂跡森林的魔法地藏", "當地藏好無聊", "業火救濟的笠地藏"], "垂跡於森林的魔法地藏"),
    "satono": ("爾子田里乃", "💃", "guide", ["SR", "SSR", "UR"], ["過於危險的背景舞者", "謹慎的茗荷童子", "引出精神力之舞"], "過於危險的背景舞者"),
    "teireida_mai": ("丁禮田舞", "🎍", "sup", ["SR", "SSR", "UR"], ["過於危險的背景舞者", "冒失的竹葉童子", "引出生命力之舞"], "過於危險的背景舞者"),
    "okina": ("摩多羅隱岐奈", "🚪", "atk", ["SSR", "UR", "LR"], ["究極的絕對秘神", "威風堂堂的神秘", "背面的暗黑猿樂"], "究極的絕對秘神"),
}
SP_NAME = {"eternity": "蝶符「Minute Scales」", "nemuno": "刃符「山姥的菜刀研磨」", "aunn": "狛符「單人式阿吽的呼吸」",
           "narumi": "地藏「Criminal Salvation」", "satono": "冥加「Behind You」", "teireida_mai": "鼓舞「Powerful Cheers」",
           "okina": "秘儀「後戶的狂言」"}
SPELLS = {   # id: (kind, b, cd, target, tiers)
    "eternity": ("control", 10, 5, "enemy_all", [{"c": 0.25}, {"c": 0.3}, {"c": 0.35}]),
    "nemuno": ("shield", 8, 4, "self", [{"d": 0.2, "c": 0.4}, {"d": 0.25, "c": 0.5}, {"d": 0.3, "c": 0.6}]),
    "aunn": ("shield", 8, 4, "self", [{"s": 0.25}, {"s": 0.3}, {"s": 0.35}]),
    "narumi": ("explore", 10, 6, "none", [{"s": 20}, {"s": 30}, {"s": 40}]),
    "satono": ("explore", 8, 5, "none", [{"s": 30, "b": 2}, {"s": 40, "b": 3}, {"s": 50, "b": 4}]),
    "teireida_mai": ("heal", 6, 3, "ally_one", [{"h": 0.3, "a": 0.15}, {"h": 0.35, "a": 0.2}, {"h": 0.4, "a": 0.25}]),
    "okina": ("damage", 15, 5, "enemy_all", [{"m": 1.1, "v": 0.1}, {"m": 1.4, "v": 0.15}, {"m": 1.7, "v": 0.2}]),
}
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
VARIANT = "汚撃倶彦徳黒絶呑郷戸妬葱沈猫剥莱"   # 草案 / 卡面用的異體字，資料要寫繁體原字
SP_PREFIX = ["Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・"]

# ---------------- 角色檔 ----------------
lc = load_characters()
chars = data.characters()
for cid, (name, emoji, cls, rs, titles, ptitle) in TH16.items():
    path = os.path.join(ROOT, "Characters", "TH16", f"{cid}.json")
    check(f"{cid}: file in Characters/TH16", os.path.exists(path))
    check(f"{cid}: load_characters", cid in lc)
    check(f"{cid}: ura data.characters", cid in chars)
    if cid not in lc or cid not in chars:
        continue
    c = lc[cid]
    raw = open(path, encoding="utf-8").read()
    check(f"{cid}: format (indent 4, LF, trailing newline)", raw == json.dumps(c, ensure_ascii=False, indent=4) + "\n" and "\r" not in raw)
    check(f"{cid}: name / emoji / category", c["name"] == name and c["emoji"] == emoji and c["category"] == "th16")
    check(f"{cid}: class {chars[cid]['class']}", chars[cid]["class"] == cls)
    check(f"{cid}: rarities {c['gacha']['rarities']}", c["gacha"]["rarities"] == rs and chars[cid]["rarities"] == rs)
    check(f"{cid}: gacha enabled + uuid", c["gacha"]["enabled"] is True and re.fullmatch(r"th16-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", c["gacha"]["uuid"]))
    check(f"{cid}: titles", c["gacha"]["titles"] == dict(zip(rs, titles)))
    for r, t in c["gacha"]["titles"].items():
        check(f"{cid} {r}: title {t} within 9 chars", 0 < len(t) <= 9)
        check(f"{cid} {r}: title {t} no variant glyph", not any(ch in VARIANT for ch in t))
    p = c["profile"]
    check(f"{cid}: profile", p["title"] == ptitle and p["species"] and p["ability"] and len(p["description"]) > 30
          and not any(ch in VARIANT for ch in p["title"] + p["species"] + p["ability"] + p["description"]))
    base = c["base_stats"]
    for k, want in zip(("hp", "atk", "def"), CLASS_BASE[cls]):
        check(f"{cid}: base {k} {base[k]} within ±10% of {want}", want * 0.9 - 1e-9 <= base[k] <= want * 1.1 + 1e-9)
    spw = c["special_powers"]
    check(f"{cid}: SP id / name", spw["id"] == f"{cid}_SP" and spw["name"] == SP_NAME[cid])
    kind, b, cd, _, _ = SPELLS[cid]
    for i, (r, lv) in enumerate(spw["levels"].items()):
        check(f"{cid} {r}: level", r == rs[i] and lv["id"] == f"{cid}_SP_{'I' * (i + 1)}" and lv["name"] == SP_PREFIX[i] + SP_NAME[cid]
              and lv["type"] == kind and lv["spent"] == b and lv["cooldown"] == cd)
        check(f"{cid} {r}: desc = spell_text", lv["desc"] == DS.spell_text(cid, i))
uuids = [lc[c]["gacha"]["uuid"] for c in TH16 if c in lc]
check("uuids unique (th16 + all)", len(set(uuids)) == len(uuids)
      and not any(c["gacha"].get("uuid") in uuids for k, c in lc.items() if k not in TH16))
th16_all = {k for k, c in lc.items() if c.get("category") == "th16"}
check(f"th16 = 7 characters {sorted(th16_all)}", th16_all == set(TH16))
check("classes atk 1 / guard 2 / sup 1 / scout 1 / guide 2",
      sorted(chars[c]["class"] for c in TH16 if c in chars) == sorted(["atk", "guard", "guard", "sup", "scout", "guide", "guide"]))

# ---------------- 符卡 / 狀態 ----------------
SP = data.spells()
ST = data.statuses()
with open(os.path.join(data.DATA_DIR, "spells", "th16.json"), encoding="utf-8") as f:
    own = {k for k in json.load(f) if not k.startswith("_")}
check("spells/th16.json has exactly the 7", own == set(TH16))
for cid, (kind, b, cd, target, tiers) in SPELLS.items():
    sp = SP.get(cid)
    check(f"{cid}: spell exists", sp is not None)
    if not sp:
        continue
    check(f"{cid}: kind / b / cd / target / tiers", (sp["kind"], sp["b"], sp["cd"], sp["target"], sp["tiers"]) == (kind, b, cd, target, tiers))
    check(f"{cid}: statuses exist", all(e.get("status") is None or e["status"] in ST for e in sp["effects"]))
    check(f"{cid}: turns fixed numbers (not $)", all(not isinstance(e.get("turns"), str) for e in sp["effects"]))
    check(f"{cid}: desc", bool(sp.get("desc")) and not re.search(r"\d", sp["desc"]))
    check(f"{cid}: no outside (battle only)", not sp.get("outside"))
    for i in range(3):
        t = DS.spell_text(cid, i)
        check(f"{cid} tier {i}: text", bool(t) and "$" not in t)
    check(f"{cid}: all-tier text", bool(DS.spell_text(cid)))
check("ensemble only on satono / mai", {c for c in TH16 if SP[c].get("ensemble")} == {"satono", "teireida_mai"}
      and SP["satono"]["ensemble"] == SP["teireida_mai"]["ensemble"] == "backdancers")
ens = rules.ENSEMBLES.get("backdancers", {})
check("ENSEMBLES backdancers", set(ens.get("members", ())) == {"satono", "teireida_mai"} and ens.get("mult") == 1.2 and "背景舞者" in ens.get("name", ""))
check("desc ensemble text", "爾子田里乃、丁禮田舞都在隊上" in DS.spell_text("satono") and "常識度、B 點的數字 × 1.2" in DS.spell_text("satono")
      and "回血量、強化・ATK 的數字 × 1.2" in DS.spell_text("teireida_mai"))
mj = ST.get("migawari_jizo", {})
check("migawari_jizo status (copy of hourai_elixir)", mj.get("good") is True and mj.get("duration") == "battle" and mj.get("max_stacks") == 1
      and mj.get("on") == ST["hourai_elixir"]["on"] and combat.is_revive("migawari_jizo") and mj.get("emoji") == "🗿" and mj.get("name") == "身代地藏")
check("desc th16", "BOSS 無效" in DS.spell_text("eternity", 2) and "身代地藏" in DS.spell_text("narumi", 0)
      and "撐住一次" in DS.spell_text("narumi", 0) and "那位隊友 ⬆️ 強化・ATK 3 回合" in DS.spell_text("teireida_mai", 0)
      and "ATK −〔SSR 10%・UR 15%・LR 20%〕" in DS.spell_text("okina") and "反擊 ATK × 60%" in DS.spell_text("nemuno", 2))

# ---------------- 戰鬥 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def new(team, bag=None, seed="s1", rng=None):
    return R.new_run(seed, [card(c, r, i=i) for i, (c, r) in enumerate(team)], bag or {}, 0, rng or random.Random(5))
def battle(team, foes=("lost_spirit",), kind="normal", floor=1, bag=None, rng=None):
    r = new(team=team, bag=bag)
    r["floor"] = floor
    combat.start(r, kind, list(foes), rng or Rng())
    return r
def solo_turn(b):   # 我方這回合可以多動幾次，放符卡後不會馬上進敵方回合
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def no_skill(b):
    for f in b["battle"]["foes"]:
        f["skills"] = []

# 每位每一階都放得出來 (一般戰、BOSS 戰)
for cid, (_, _, _, rs, _, _) in TH16.items():
    for r in rs:
        for foes, kind, floor in ((("lost_spirit", "lost_spirit"), "normal", 1), (("ura_mokou",), "boss", 10)):
            b = battle(team=((cid, r), ("marisa", "SR")), foes=foes, kind=kind, floor=floor)
            solo_turn(b)
            b["party"][1]["hp"] = 5
            try:
                why = R.battle_action(b, "spell", Rng(), uid="p0", target="p1" if SPELLS[cid][3] == "ally_one" else "e0")
            except Exception as e:   # noqa: BLE001
                why = f"{type(e).__name__}: {e}"
            check(f"{cid} {r} casts in {kind} battle ({why})", why is None and b["party"][0]["cd"] > 0)

# 🌞 愛塔妮緹：敵人全體各自擲機率睡著 1 回合；BOSS 無效 (1 回合減半 = 0)
b = battle(team=(("eternity", "SR"),), foes=("lost_spirit", "lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng([0.0, 0.29, 0.31]), uid="p0")   # SR 30%
check("eternity sleep per foe 30%", [status.has(f, "sleep") for f in b["battle"]["foes"]] == [True, True, False]
      and status.find(b["battle"]["foes"][0], "sleep")["left"] == 1)
f0, f2 = b["battle"]["foes"][0], b["battle"]["foes"][2]
no_skill(b); combat.enemy_phase(b, Rng())
check("sleeping foe skips its turn", any(f"{f0['name']} 動不了" in x for x in b["battle"]["log"])
      and not any(f"{f2['name']} 動不了" in x for x in b["battle"]["log"]))
b = battle(team=(("eternity", "SR"),), foes=("lost_spirit", "lost_spirit"))
f0 = b["battle"]["foes"][0]; f0["hp"] = 500
status.apply(f0, "sleep", turns=1); combat.deal(b, b["party"][0], f0, 1.0, Rng())
check("hit wakes it up", not status.has(f0, "sleep"))
b = battle(team=(("eternity", "SSR"),), foes=("ura_mokou",), kind="boss", floor=10)
for _ in range(3):
    solo_turn(b); R.battle_action(b, "spell", Rng([0.0, 0.0, 0.0]), uid="p0")
check("eternity: boss never sleeps", not status.has(b["battle"]["foes"][0], "sleep"))

# 🔪 坂田合歡：嘲諷 + 強化・DEF + 反擊架式 (都 2 回合)
b = battle(team=(("nemuno", "SR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
ne, foe = b["party"][0], b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("nemuno taunt + def 25% + counter 0.5 (2 turns)", status.has(ne, "taunt") and abs(status.find(ne, "buff_def")["value"] - 0.25) < 1e-9
      and abs(status.find(ne, "counter")["value"] - 0.5) < 1e-9 and status.find(ne, "buff_def")["left"] == 2 and status.find(ne, "counter")["left"] == 2)
fhp = foe["hp"]; combat.deal(b, foe, ne, 1.0, Rng())
check("nemuno counters when hit", foe["hp"] < fhp)

# 🦁 高麗野阿吽：自己嘲諷 + 全隊護盾
b = battle(team=(("aunn", "UR"), ("marisa", "SR"), ("daiyousei", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("aunn taunt self only", status.has(b["party"][0], "taunt") and not status.has(b["party"][1], "taunt"))
check("aunn shield 35% on all", all(abs(status.find(m, "shield")["value"] - 0.35) < 1e-9 for m in b["party"]))

# 🗿 矢田寺成美：常識度 + 血最少的隊友身代地藏 (1 HP 撐住一次；一場只能被救一次；跳過已經有撐住狀態的)
b = battle(team=(("narumi", "SSR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
na, ma, foe = b["party"][0], b["party"][1], b["battle"]["foes"][0]
b["sanity"] = 500; ma["hp"] = 5
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check(f"narumi sanity +30 ({b['sanity']})", b["sanity"] == 530)
check("narumi jizo to lowest", status.has(ma, "migawari_jizo") and not status.has(na, "migawari_jizo"))
combat.deal(b, foe, ma, 999, Rng())
check("jizo: hold at 1 HP once", ma["alive"] and ma["hp"] == 1 and not status.has(ma, "migawari_jizo")
      and b["battle"]["saved"] == [ma["uid"]] and any("身代地藏" in x and "撐住了" in x for x in b["battle"]["log"]))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("saved ally skipped ➔ jizo to narumi", not status.has(ma, "migawari_jizo") and status.has(na, "migawari_jizo"))
combat.deal(b, foe, ma, 999, Rng())
check("second hit kills", not ma["alive"])
b = battle(team=(("eirin", "SSR"), ("narumi", "SR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
b["party"][2]["hp"] = 5; b["party"][1]["hp"] = 20
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")   # 永琳：回血 + 蓬萊之藥給魔理沙
b["party"][2]["hp"] = 5
R.battle_action(b, "spell", Rng(), uid="p1")                  # 成美：魔理沙已經有撐住 ➔ 給下一位
check("jizo skips ally with hourai_elixir", status.has(b["party"][2], "hourai_elixir") and not status.has(b["party"][2], "migawari_jizo")
      and sum(status.has(m, "migawari_jizo") for m in b["party"]) == 1)
r = new(team=(("narumi", "UR"),)); r["b"] = 50
check("narumi: battle only", combat.spell_ready(r, r["party"][0], in_battle=False) is not None)
b = battle(team=(("narumi", "UR"),), foes=("lost_spirit",))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
combat.finish(b)
check("jizo ends with battle", not status.has(b["party"][0], "migawari_jizo"))

# 💃 爾子田里乃 / 🎍 丁禮田舞：💃 瘋狂的背景舞者 × 1.2 (B 點四捨五入；回合數不放大)
for r_, team, want_s, want_b in (("SR", (("satono", "SR"),), 30, 2), ("SSR", (("satono", "SSR"),), 40, 3), ("UR", (("satono", "UR"),), 50, 4),
                                 ("SR", (("satono", "SR"), ("teireida_mai", "SR")), 36, 2), ("SSR", (("satono", "SSR"), ("teireida_mai", "SR")), 48, 4),
                                 ("UR", (("satono", "UR"), ("teireida_mai", "SR")), 60, 5)):
    b = battle(team=team, foes=("lost_spirit",))
    solo_turn(b); b["b"] = 30; b["sanity"] = 500
    R.battle_action(b, "spell", Rng(), uid="p0")
    tag = "ensemble" if len(team) > 1 else "solo"
    check(f"satono {r_} {tag}: sanity +{want_s} ({b['sanity'] - 500}), B +{want_b} ({b['b'] - 22})",
          b["sanity"] == 500 + want_s and b["b"] == 30 - 8 + want_b)
r = new(team=(("satono", "UR"),)); r["b"] = 50
check("satono: battle only", combat.spell_ready(r, r["party"][0], in_battle=False) is not None)
b = battle(team=(("teireida_mai", "SSR"), ("marisa", "SR")), foes=("lost_spirit",))
ma = b["party"][1]; ma["hp"] = 1
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="p1")
mh = combat.max_hp(ma)
check(f"mai heal 35% ({ma['hp']} / {mh})", ma["hp"] == min(mh, 1 + max(1, rules.round_half(mh * 0.35))))
check("mai buff_atk 20% on that ally, 3 turns", abs(status.find(ma, "buff_atk")["value"] - 0.2) < 1e-9 and status.find(ma, "buff_atk")["left"] == 3
      and not status.has(b["party"][0], "buff_atk"))
b = battle(team=(("teireida_mai", "SSR"), ("marisa", "SR"), ("satono", "SR")), foes=("lost_spirit",))
ma = b["party"][1]; ma["hp"] = 1
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="p1")
mh = combat.max_hp(ma)
check(f"backdancers mai heal 42% ({ma['hp']})", ma["hp"] == min(mh, 1 + max(1, rules.round_half(mh * 0.35 * 1.2))))
check("backdancers mai atk 24%, still 3 turns", abs(status.find(ma, "buff_atk")["value"] - 0.24) < 1e-9 and status.find(ma, "buff_atk")["left"] == 3
      and any("瘋狂的背景舞者" in x for x in b["battle"]["log"]))
b = battle(team=(("teireida_mai", "SSR"), ("marisa", "SR"), ("satono", "SR")), foes=("lost_spirit",))
b["party"][2]["alive"] = False
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="p1")
check("ensemble needs both alive", abs(status.find(b["party"][1], "buff_atk")["value"] - 0.2) < 1e-9)
b = battle(team=(("teireida_mai", "SR"), ("marisa", "SR")), foes=("lost_spirit",))
status.apply(b["party"][1], "madness", turns=3)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="p1")
check("mai (sup) cleanses party", not status.has(b["party"][1], "madness"))

# 🚪 摩多羅隱岐奈：全體傷害 + 敵人全體 ATK 弱化 3 回合 (BOSS 也有效；敵人有壞狀態 = 有罪)
b = battle(team=(("okina", "UR"),), foes=("bamboo_wraith",) * 3)
no_skill(b)
foes = b["battle"]["foes"]
for f in foes:
    f["hp"] = 500   # 打不死，看弱化
hp0 = [f["hp"] for f in foes]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("okina hits all", all(f["hp"] < h or not f["alive"] for f, h in zip(foes, hp0)))
check("okina debuff_atk 15% on all living, 3 turns", all(abs(status.find(f, "debuff_atk")["value"] - 0.15) < 1e-9 and status.find(f, "debuff_atk")["left"] == 3
                                                        for f in foes if f["alive"]))
b = battle(team=(("okina", "LR"),), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("okina debuff boss 20% + guilty", abs(status.find(boss, "debuff_atk")["value"] - 0.2) < 1e-9 and combat.is_guilty(boss))

print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

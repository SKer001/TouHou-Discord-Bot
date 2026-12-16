"""☁️ TH10.5 緋想天 (衣玖、天子，併進風神錄卡池) + 🌋 TH11 地靈殿 8 位：角色檔、符卡、狀態、合奏、🧠 古明地覺的想起 (只檢查這一代)"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")
import random
from Database.ura import combat, data, describe as DS, rules, status, run as R
from Utils.character_data import load_characters

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

class Rng(random.Random):
    """random() 照順序給 values (給完用 last)，uniform 固定 1.0 (傷害不浮動)"""
    def __init__(s, values=(), last=0.99, seed=1):
        super().__init__(seed); s.values = list(values); s.last = last
    def random(s): return s.values.pop(0) if s.values else s.last
    def uniform(s, a, b): return 1.0

# ---------------- 設計 (docs/dev/characters/th105.md、th11.md「🎴 設計」) ----------------
# id: (資料夾, 分類, 職業, 階級, 稱號, 符卡 B / 冷卻, 每檔參數)
GEN = {
    "iku": ("TH10", "th10", "sup", ["SR", "SSR", "UR"], ["美麗的緋之衣", "飛天的稀有道具", "讀空氣的龍宮使者"], (8, 4), [{"c": 0.3}, {"c": 0.4}, {"c": 0.5}]),
    "tenshi": ("TH10", "th10", "guard", ["SSR", "UR", "LR"], ["非想非非想天之女", "有頂天的大小姐", "天地開闢的不良天人"], (10, 4),
               [{"v": 0.3, "m": 0.6}, {"v": 0.4, "m": 0.8}, {"v": 0.5, "m": 1.0}]),
    "kisume": ("TH11", "th11", "scout", ["N", "R", "SR"], ["可怕的水井妖怪", "秋日的食人妖", "降下鬼火的釣瓶落"], (6, 4),
               [{"m": 1.4, "c": 0.3}, {"m": 1.7, "c": 0.4}, {"m": 2.0, "c": 0.5}]),
    "yamame": ("TH11", "th11", "scout", ["R", "SR", "SSR"], ["黑暗洞窟的明亮之網", "悄悄逼近的恐怖之氣", "散播熱病的土蜘蛛"], (8, 4),
               [{"p": 0.03}, {"p": 0.04}, {"p": 0.05}]),
    "parsee": ("TH11", "th11", "guard", ["R", "SR", "SSR"], ["地殼下的嫉妒心", "綠色眼睛的怪物", "丑時參拜的守橋人"], (8, 4),
               [{"v": 0.1}, {"v": 0.15}, {"v": 0.2}]),
    "yuugi": ("TH11", "th11", "atk", ["SR", "SSR", "UR"], ["人所談論的怪力亂神", "破滅的金剛力", "大江山嵐的四天王"], (8, 3),
              [{"m": 2.8}, {"m": 3.3}, {"m": 3.8}]),
    "satori": ("TH11", "th11", "sup", ["SR", "SSR", "UR"], ["怨靈也懼怯的少女", "地底的安樂椅偵探", "讀心的地靈殿之主"], (10, 5),
               [{"r": 0.6}, {"r": 0.7}, {"r": 0.8}]),
    "orin": ("TH11", "th11", "guide", ["SR", "SSR", "UR"], ["地獄的輪禍", "屍體觀光售票員", "死灰復燃的火車妖怪"], (8, 6),
             [{"s": 30, "r": 0.1}, {"s": 40, "r": 0.15}, {"s": 50, "r": 0.2}]),
    "utsuho": ("TH11", "th11", "atk", ["SSR", "UR", "LR"], ["難以駕馭的神之火", "地底的太陽", "操控核融合的地獄鴉"], (15, 5),
               [{"m": 1.0}, {"m": 1.3}, {"m": 1.6}]),
    "koishi": ("TH11", "th11", "atk", ["SSR", "UR", "LR"], ["緊閉著的戀之瞳", "什麼都沒在想的人", "無意識的地底薔薇"], (12, 4),
               [{"m": 1.1, "d": 0.3}, {"m": 1.4, "d": 0.4}, {"m": 1.7, "d": 0.5}]),
}
PROFILE_TITLE = {"iku": "美麗的緋之衣", "tenshi": "非想非非想天之女", "kisume": "可怕的水井妖怪", "yamame": "黑暗洞窟中的明亮之網",
                 "parsee": "地殼下的嫉妒心", "yuugi": "人所談論的怪力亂神", "satori": "怨靈也為之懼怯的少女", "orin": "地獄的輪禍",
                 "utsuho": "難以駕馭的神之火", "koishi": "緊閉著的戀之瞳"}   # 圖鑑寫完整的官方稱號 (山女、覺的卡面才縮短)
ENS = {"iku": "hisou", "tenshi": None, "satori": "komeiji", "koishi": "komeiji", "orin": "hell_friends", "utsuho": "hell_friends"}
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
VARIANT = set("汚撃倶彦徳黒絶呑郷戸妬葱沈猫剥莱緑姫歩焔")   # 卡面字型的異體字：資料一律寫繁體原字
PREFIX = ["Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・"]
NEW_STATUS = {"th105": {"dragon_palace", "keystone"}, "th11": {"dizzy", "fever", "rekindle", "unconscious"}}

# ---------------- 角色檔 ----------------
raw = load_characters()
chars = data.characters()
sp_all = data.spells()
st_all = data.statuses()
uuids = [c["gacha"].get("uuid") for c in raw.values()]
for cid, (folder, cat, cls, rars, titles, (b, cd), tiers) in GEN.items():
    c, u = raw.get(cid), chars.get(cid)
    check(f"{cid} loaded (load_characters / ura.data.characters)", c is not None and u is not None)
    if c is None or u is None:
        continue
    check(f"{cid} file in Characters/{folder}", os.path.isfile(os.path.join(ROOT, "Characters", folder, f"{cid}.json")))
    with open(os.path.join(ROOT, "Characters", folder, f"{cid}.json"), encoding="utf-8") as f:   # 文字模式讀：Windows 的 autocrlf 簽出來是 CRLF (git 裡是 LF)
        body = f.read()
    check(f"{cid} file UTF-8 + LF + trailing newline", "\r" not in body and body.endswith("}\n"))
    check(f"{cid} category {cat}", c["category"] == cat)
    check(f"{cid} class {cls}", u["class"] == cls and c["ura_class"] == cls)
    check(f"{cid} rarities {rars}", c["gacha"]["rarities"] == rars and c["gacha"]["enabled"] is True)
    check(f"{cid} titles", [c["gacha"]["titles"].get(r) for r in rars] == titles)
    check(f"{cid} titles <= 9 chars, distinct", all(len(t) <= 9 for t in titles) and len(set(titles)) == 3)
    text = "".join(titles) + c["name"] + "".join(c["profile"].values()) + c["special_powers"]["name"]
    check(f"{cid} no variant glyphs {sorted(VARIANT & set(text))}", not (VARIANT & set(text)))
    check(f"{cid} uuid format / unique", re.fullmatch(cat + r"-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", c["gacha"]["uuid"] or "") is not None
          and uuids.count(c["gacha"]["uuid"]) == 1)
    check(f"{cid} profile", all(c["profile"].get(k) for k in ("title", "species", "ability", "description")) and c["profile"]["title"] == PROFILE_TITLE[cid])
    base = CLASS_BASE[cls]
    check(f"{cid} base_stats ±10% {c['base_stats']}", all(abs(c["base_stats"][k] / base[i] - 1) <= 0.1 + 1e-9 for i, k in enumerate(("hp", "atk", "def"))))
    sp = sp_all.get(cid)
    check(f"{cid} spell exists", sp is not None)
    if sp is None:
        continue
    check(f"{cid} spell B / cd {b}/{cd}", (sp["b"], sp["cd"]) == (b, cd))
    check(f"{cid} spell tiers {tiers}", sp["tiers"] == tiers)
    check(f"{cid} spell desc (定位)", bool(sp.get("desc")))
    check(f"{cid} spell statuses exist", all(e.get("status") is None or e["status"] in st_all for e in sp["effects"]))
    check(f"{cid} fixed turns are numbers (not $)", all(not isinstance(e.get("turns"), str) for e in sp["effects"]))
    check(f"{cid} ensemble {ENS.get(cid)}", sp.get("ensemble") == ENS.get(cid))
    spw = c["special_powers"]
    check(f"{cid} SP id / name", spw["id"] == f"{cid}_SP" and spw["name"] == u["spell_name"] and list(spw["levels"]) == rars)
    for i, r in enumerate(rars):
        lv = spw["levels"][r]
        txt = DS.spell_text(cid, i)
        check(f"{cid} {r} level fields", lv["id"] == f"{cid}_SP_{'I' * (i + 1)}" and lv["name"] == PREFIX[i] + spw["name"]
              and lv["type"] == sp["kind"] and lv["spent"] == b and lv["cooldown"] == cd)
        check(f"{cid} {r} desc = describe.spell_text", bool(txt) and lv["desc"] == txt)
    check(f"{cid} spell_text all tiers", bool(DS.spell_text(cid)))
check("TH11 folder = 8 characters", sorted(c["id"] for c in raw.values() if c["category"] == "th11")
      == sorted(k for k, v in GEN.items() if v[1] == "th11"))
check("th10 pool has iku / tenshi (+8 風神錄)", {"iku", "tenshi"} <= {c["id"] for c in raw.values() if c["category"] == "th10"})
classes = sorted(v[2] for v in GEN.values())
check("10 位職業 攻擊 3 / 守護 2 / 輔助 2 / 斥候 2 / 嚮導 1", classes == sorted(["atk"] * 3 + ["guard"] * 2 + ["sup"] * 2 + ["scout"] * 2 + ["guide"]))
check("LR = 天子、空、戀", sorted(k for k, v in GEN.items() if "LR" in v[3]) == ["koishi", "tenshi", "utsuho"])

# 狀態寫在各代自己的檔案；合奏的 key 跟成員
for gen, ids in NEW_STATUS.items():
    with open(os.path.join(data.DATA_DIR, "statuses", f"{gen}.json"), encoding="utf-8") as f:
        mine = {k for k in json.load(f) if not k.startswith("_")}
    check(f"statuses/{gen}.json = {sorted(ids)}", mine == ids and ids <= set(st_all))
for gen, ids in (("th105", {"iku", "tenshi"}), ("th11", {k for k, v in GEN.items() if v[1] == "th11"})):
    with open(os.path.join(data.DATA_DIR, "spells", f"{gen}.json"), encoding="utf-8") as f:
        check(f"spells/{gen}.json", {k for k in json.load(f) if not k.startswith("_")} == ids)
check("ensemble hisou", tuple(rules.ENSEMBLES["hisou"]["members"]) == ("iku", "tenshi") and rules.ENSEMBLES["hisou"]["mult"] == 1.2)
check("ensemble komeiji", tuple(rules.ENSEMBLES["komeiji"]["members"]) == ("satori", "koishi") and rules.ENSEMBLES["komeiji"]["mult"] == 1.2)
check("ensemble hell_friends", tuple(rules.ENSEMBLES["hell_friends"]["members"]) == ("orin", "utsuho") and rules.ENSEMBLES["hell_friends"]["mult"] == 1.2)
check("phrase used in desc", "被打時用自己的 ATK × 30% 反擊" in DS.spell_text("iku", 0) and "受到的傷害 −50%" in DS.spell_text("tenshi", 2)
      and "BOSS 無效" in DS.spell_text("kisume") and "受到的傷害 +10%" in DS.spell_text("yamame", 1)
      and "復活一次" in DS.spell_text("orin", 0) and "閃避 +30%" in DS.spell_text("koishi", 0))
check("ensemble text", "☁️ 緋想天二人組" in DS.spell_text("iku") and "緋想天二人組" not in DS.spell_text("tenshi")
      and "想起倍率" in DS.spell_text("satori") and "傷害倍率、無意識" in DS.spell_text("koishi")
      and "常識度、死灰復燃" in DS.spell_text("orin") and "燒傷" not in DS.spell_text("utsuho").split("灼熱地獄的好友")[1])

# ---------------- 戰鬥 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def battle(team, foes=("lost_spirit",), kind="normal", floor=1):
    r = R.new_run("th11", [card(c, rr, i=i) for i, (c, rr) in enumerate(team)], {}, 0, random.Random(5))
    r["floor"] = floor
    combat.start(r, kind, list(foes), Rng())
    for f in r["battle"]["foes"]:
        f["skills"] = []   # 敵人只普攻、打不死 (測狀態用)
        f["base_hp"] = f["hp"] = 5000
    return r
def solo_turn(b):   # 我方這回合可以多動幾次，放符卡後不會馬上進敵方回合
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def unit(b, cid): return next(m for m in b["party"] if m["cid"] == cid)
spy = []
_deal, _heal = combat.deal, combat.heal
def spy_deal(run, a, t, m, rng, **kw):
    spy.append((a["cid"] if a and a.get("side") == combat.ALLY else (a or {}).get("eid"), t.get("cid") or t.get("eid"), round(m, 6), bool(kw.get("counter"))))
    return _deal(run, a, t, m, rng, **kw)
heals = []
def spy_heal(u, pct):
    heals.append((u["cid"], round(pct, 6)))
    return _heal(u, pct)
combat.deal, combat.heal = spy_deal, spy_heal

# 每位都放得出符卡 (覺要先有隊友放過)
for cid, v in GEN.items():
    for i, r in enumerate(v[3]):
        b = battle(((cid, r), ("marisa", "SR"), ("meiling", "SR")), foes=("lost_spirit", "lost_spirit"))
        solo_turn(b)
        if cid == "satori":
            R.battle_action(b, "spell", Rng(), uid="p1", target="e0")
        why = R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
        check(f"{cid} {r} casts in battle ({why})", why is None and b["party"][0]["cd"] > 0)

# 🌩️ 衣玖：全隊電氣龍宮；被打的那位用自己的 ATK 反擊；跟艾莉的反擊架式各反擊一次；緋想天二人組只放大衣玖
b = battle((("iku", "SR"), ("marisa", "SR")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
ma, foe = unit(b, "marisa"), b["battle"]["foes"][0]
check("iku: all allies dragon_palace 0.3 / 2 rounds", all(abs(status.find(m, "dragon_palace")["value"] - 0.3) < 1e-9 and status.find(m, "dragon_palace")["left"] == 2 for m in b["party"]))
status.apply(ma, "taunt"); status.apply(ma, "counter", value=0.5)
spy.clear(); combat._foe_act(b, foe, Rng())
check(f"iku: hit ally counters with own ATK (+ elly counter) {spy}", ("marisa", "lost_spirit", 0.3, True) in spy and ("marisa", "lost_spirit", 0.5, True) in spy)
b = battle((("iku", "UR"), ("tenshi", "SSR")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0"); R.battle_action(b, "spell", Rng(), uid="p1")
te = unit(b, "tenshi")
check("hisou: iku × 1.2, tenshi keystone not scaled", abs(status.find(te, "dragon_palace")["value"] - 0.6) < 1e-9
      and abs(status.find(te, "keystone")["value"] - 0.3) < 1e-9 and any("緋想天二人組" in x for x in b["battle"]["log"]))

# 🍑 天子：嘲諷 2 + 要石 2 (受到的傷害 −) + 全體傷害
b = battle((("tenshi", "LR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); spy.clear(); R.battle_action(b, "spell", Rng(), uid="p0")
te = unit(b, "tenshi")
check("tenshi taunt + keystone 50% + aoe 1.0", status.find(te, "taunt")["left"] == 2 and status.find(te, "keystone")["left"] == 2
      and abs(status.mod(te, "dmg_taken_pct") + 0.5) < 1e-9 and [x for x in spy if x[0] == "tenshi"] == [("tenshi", "lost_spirit", 1.0, False)] * 2)

# 🪣 琪斯美：打中的有機率暈眩 1 回合 (機率不放大)；BOSS 無效；暈眩跳過行動
b = battle((("kisume", "SR"),))
solo_turn(b); R.battle_action(b, "spell", Rng([0.49]), uid="p0")
foe = b["battle"]["foes"][0]
check("kisume SR 50%: 0.49 ➔ dizzy", status.has(foe, "dizzy") or not foe["alive"])
b = battle((("kisume", "N"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng([0.29]), uid="p0")
check("kisume N 30%: 0.29 but boss immune", not status.has(b["battle"]["foes"][0], "dizzy"))
b = battle((("kisume", "R"),), foes=("ura_mokou",), kind="normal", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng([0.41]), uid="p0")
check("kisume R 40%: 0.41 ➔ no dizzy", not status.has(b["battle"]["foes"][0], "dizzy"))
b = battle((("kisume", "SR"), ("meiling", "SR")), foes=("ura_mokou",), floor=10)
ki = unit(b, "kisume"); foe = b["battle"]["foes"][0]
status.apply(foe, "dizzy", turns=1)
hp_party = [m["hp"] for m in b["party"]]
R.battle_action(b, "attack", Rng(), uid="p0")
check("dizzy: skip turn, then gone", [m["hp"] for m in b["party"]] == hp_party and any("動不了" in x for x in b["battle"]["log"]) and not status.has(foe, "dizzy"))

# 🕷️ 山女：敵人全體熱病 3 回合 (扣最大 HP、受到的傷害 +10%；BOSS 扣一半)
b = battle((("yamame", "SSR"),), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
f0 = b["battle"]["foes"][0]
check("yamame fever 5% / 3 rounds / +10% taken", all(abs(status.find(f, "fever")["value"] - 0.05) < 1e-9 and status.find(f, "fever")["left"] == 3
                                                    and abs(status.mod(f, "dmg_taken_pct") - 0.1) < 1e-9 for f in b["battle"]["foes"]))
hp0 = f0["hp"]; combat._trigger(b, f0, "round_end", Rng())
check("fever dot", hp0 - f0["hp"] == max(1, rules.round_half(combat.max_hp(f0) * 0.05)))
b = battle((("yamame", "R"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
boss = b["battle"]["foes"][0]; hp0 = boss["hp"]; combat._trigger(b, boss, "round_end", Rng())
check("fever boss half", hp0 - boss["hp"] == rules.round_half(combat.max_hp(boss) * (0.03 * 0.5)))
status.apply(boss, "scoop", value=0.15); status.apply(boss, "debuff_def", value=0.1)
check("fever stacks with scoop (+10% + 15%)", abs(status.mod(boss, "dmg_taken_pct") - 0.25) < 1e-9)

# 🌉 帕露西：自己嘲諷 2 回合 + 敵人全體弱化・DEF 3 回合
b = battle((("parsee", "SR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
pa = unit(b, "parsee")
check("parsee taunt 2 + debuff_def 15% 3", status.find(pa, "taunt")["left"] == 2
      and all(abs(status.find(f, "debuff_def")["value"] - 0.15) < 1e-9 and status.find(f, "debuff_def")["left"] == 3 for f in b["battle"]["foes"]))

# 💪 勇儀：打完自己嘲諷 1 回合 = 接下來那一個敵方回合都打她，之後就沒了
b = battle((("yuugi", "UR"), ("meiling", "SR"), ("daiyousei", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
yu = unit(b, "yuugi"); hp_me = unit(b, "meiling")["hp"]; hp_dai = unit(b, "daiyousei")["hp"]
spy.clear(); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
hits = [x for x in spy if x[0] == "ura_mokou"]
check(f"yuugi 3.8 then boss attacks her {hits}", ("yuugi", "ura_mokou", 3.8, False) in spy and hits and all(x[1] == "yuugi" for x in hits)
      and unit(b, "meiling")["hp"] == hp_me and unit(b, "daiyousei")["hp"] == hp_dai)
check("yuugi taunt gone after that enemy phase", not status.has(yu, "taunt") and b["battle"]["round"] == 2)
b = battle((("meiling", "SR"), ("yuugi", "UR")), foes=("lost_spirit",))
status.apply(unit(b, "meiling"), "taunt"); status.apply(unit(b, "yuugi"), "taunt", turns=1)
check("two taunts ➔ first in party order (現在的規則)", combat._choose_target(b, Rng())["cid"] == "meiling")

# 🛞 燐：常識度 + 血最少的隊友死灰復燃 (倒下以 r 的 HP 復活一次，一場一次；有蓬萊之藥的跳過)
b = battle((("orin", "SR"), ("marisa", "SR"), ("meiling", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
b["sanity"] = 500; ma = unit(b, "marisa"); ma["hp"] = 5
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("orin sanity +30, rekindle 10% on lowest", b["sanity"] == 530 and abs(status.find(ma, "rekindle")["value"] - 0.1) < 1e-9
      and not status.has(unit(b, "orin"), "rekindle"))
combat.deal(b, b["battle"]["foes"][0], ma, 999, Rng())
check("rekindle revive 10%", ma["alive"] and ma["hp"] == rules.round_half(combat.max_hp(ma) * 0.1) and not status.has(ma, "rekindle"))
ma["hp"] = 1; solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("rekindle: saved ally skipped", not status.has(ma, "rekindle") and sum(status.has(m, "rekindle") for m in b["party"]) == 1)
b = battle((("orin", "SR"), ("marisa", "SR"), ("meiling", "SR")))
ma = unit(b, "marisa"); ma["hp"] = 5; status.apply(ma, "hourai_elixir")
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("rekindle skips ally with hourai_elixir", not status.has(ma, "rekindle") and sum(status.has(m, "rekindle") for m in b["party"]) == 1)
b = battle((("orin", "UR"), ("utsuho", "SSR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
b["sanity"] = 500; unit(b, "marisa")["hp"] = 5
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("hell_friends: orin sanity 60, rekindle 24%", b["sanity"] == 560 and abs(status.find(unit(b, "marisa"), "rekindle")["value"] - 0.24) < 1e-9)
spy.clear(); R.battle_action(b, "spell", Rng(), uid="p1")
check("hell_friends: utsuho 1.0 × 1.2, burn 2 rounds (not scaled)", [x[2] for x in spy if x[0] == "utsuho"] == [1.2, 1.2]
      and all(status.find(f, "burn")["left"] == 2 for f in combat.living(b["battle"]["foes"])))

# 🌹 戀：全體 + 自己無意識 (閃避)；古明地姊妹放大傷害、閃避
b = battle((("koishi", "SSR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
ko = unit(b, "koishi"); foe = b["battle"]["foes"][0]
check("koishi unconscious 30% / 2 rounds", abs(status.mod(ko, "dodge_pct") - 0.3) < 1e-9 and status.find(ko, "unconscious")["left"] == 2)
status.apply(ko, "taunt"); hp0 = ko["hp"]; combat._foe_act(b, foe, Rng([0.29]))
check("unconscious dodges single attack", ko["hp"] == hp0 and any("閃開了" in x for x in b["battle"]["log"]))
status.apply(ko, "gale")
check("unconscious + gale add up", abs(status.mod(ko, "dodge_pct") - 0.6) < 1e-9)
b = battle((("koishi", "LR"), ("satori", "SR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); spy.clear(); R.battle_action(b, "spell", Rng(), uid="p0")
check("komeiji: koishi 1.7 × 1.2, dodge 60%", [x[2] for x in spy if x[0] == "koishi"] == [2.04, 2.04]
      and abs(status.find(unit(b, "koishi"), "unconscious")["value"] - 0.6) < 1e-9)

# ---------------- 🧠 古明地覺的想起 ----------------
b = battle((("satori", "SR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
sa = unit(b, "satori"); solo_turn(b)
why = combat.spell_ready(b, sa)
check(f"recall: nobody cast yet ➔ can't ({why})", why and "還沒有隊友" in why and R.battle_action(b, "spell", Rng(), uid="p0") == why)
check("recall: target none before", combat.spell_target(b, sa) == "none" and R.target_kind(b, "spell", uid="p0") is None)
R.battle_action(b, "spell", Rng(), uid="p1", target="e0")
check("recall: target = recalled spell (enemy_one)", combat.spell_target(b, sa) == "enemy_one" and R.target_kind(b, "spell", uid="p0") == "enemy")
check("recall: needs target", R.battle_action(b, "spell", Rng(), uid="p0") == "要選一隻敵人")
b0, cd_ma = b["b"], unit(b, "marisa")["cd"]
spy.clear(); why = R.battle_action(b, "spell", Rng(), uid="p0", target="e1")
check(f"recall marisa 2.8 × 0.6 with satori's ATK {spy}", why is None and spy[0][:3] == ("satori", "lost_spirit", round(2.8 * 0.6, 6))
      and any("🧠 想起" in x for x in b["battle"]["log"]))
check("recall: satori's own B / cd, marisa's cd untouched", b["b"] == b0 - 10 and sa["cd"] == sa["cd_max"] == 5 and unit(b, "marisa")["cd"] == cd_ma)
check("recall: satori's cast not recorded (still marisa)", b["battle"]["last_spell"]["cid"] == "marisa")
# 機率、回合數不放大；$ 數字 (狀態數值、常識度) 放大
b = battle((("satori", "SR"), ("kisume", "SR")), foes=("ura_mokou",), floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng([0.99]), uid="p1")
foe = b["battle"]["foes"][0]
spy.clear(); R.battle_action(b, "spell", Rng([0.45]), uid="p0")
check("recall kisume: 2.0 × 0.6 damage, chance 50% not scaled (0.45 ➔ dizzy)", spy[0][2] == 1.2 and status.has(foe, "dizzy"))
b = battle((("satori", "UR"), ("tewi", "SR")))
b["sanity"] = 500; solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
status.remove(b["team"], "clover"); b["sanity"] = 500
R.battle_action(b, "spell", Rng(), uid="p0")
check("recall tewi: sanity 40 × 0.8, clover 3 times (not scaled)", b["sanity"] == 532 and status.find(b["team"], "clover")["left"] == 3)
b = battle((("satori", "SR"), ("yamame", "SSR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
for f in b["battle"]["foes"]:
    status.remove(f, "fever")
R.battle_action(b, "spell", Rng(), uid="p0")
check("recall yamame: fever 5% × 0.6, 3 rounds", all(abs(status.find(f, "fever")["value"] - 0.03) < 1e-9 and status.find(f, "fever")["left"] == 3 for f in b["battle"]["foes"]))
# 補師：照被想起那一檔 × 倍率；被想起那招自己的合奏不算；對自己的效果放在覺身上
b = battle((("satori", "UR"), ("shizuha", "SR"), ("minoriko", "SSR")))
for m in b["party"]:
    m["hp"] = 10
solo_turn(b); heals.clear(); R.battle_action(b, "spell", Rng(), uid="p2")
check("minoriko with autumn ensemble 0.25 × 1.2", heals and all(x[1] == 0.3 for x in heals))
heals.clear(); R.battle_action(b, "spell", Rng(), uid="p0")
check(f"recall minoriko: 0.25 × 0.8 (her ensemble not counted) {heals}", heals and all(x[1] == 0.2 for x in heals))
b = battle((("satori", "SR"), ("meiling", "SR")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
status.remove(unit(b, "meiling"), "taunt"); R.battle_action(b, "spell", Rng(), uid="p0")
check("recall meiling: taunt on satori", status.has(unit(b, "satori"), "taunt") and not status.has(unit(b, "meiling"), "taunt"))
b = battle((("satori", "SR"), ("daiyousei", "SR"), ("marisa", "SR")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1", target="p2")
check("recall heal1: target ally", combat.spell_target(b, unit(b, "satori")) == "ally_one" and R.target_kind(b, "spell", uid="p0") == "ally")
heals.clear(); R.battle_action(b, "spell", Rng(), uid="p0", target="p2")
check("recall daiyousei 0.4 × 0.6 on chosen ally", heals == [("marisa", 0.24)])
# 咲夜 The World、千百合不會被記錄；倒下的隊友放過的也算
b = battle((("satori", "SR"), ("sakuya", "UR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
check("sakuya time stop not recorded", b["battle"].get("last_spell") is None and combat.spell_ready(b, unit(b, "satori")))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p2", target="e0"); solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
check("sakuya after marisa: still marisa", b["battle"]["last_spell"]["cid"] == "marisa")
b = battle((("satori", "SR"), ("chiyuri", "SR")))
bt = b["battle"]; solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
check("chiyuri skip battle not recorded", bt["over"] == "skipped" and bt.get("last_spell") is None)
check("RECALL_SKIP", {"time_stop", "reroll_doors", "skip_battle", "recall"} <= set(rules.RECALL_SKIP))
b = battle((("satori", "SR"), ("marisa", "SR"), ("meiling", "SR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1", target="e0")
ma = unit(b, "marisa"); ma["hp"], ma["alive"] = 0, False
spy.clear(); why = R.battle_action(b, "spell", Rng(), uid="p0", target="e1")
check(f"recall a fallen ally's spell ({why})", why is None and spy and spy[0][0] == "satori" and spy[0][2] == round(2.8 * 0.6, 6))
check("new battle forgets", (combat.finish(b), combat.start(b, "normal", ["lost_spirit"], Rng()), b["battle"].get("last_spell"))[2] is None)
# 💞 古明地姊妹：放大想起倍率 (0.8 ➔ 0.96)
b = battle((("satori", "UR"), ("koishi", "SSR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p2", target="e0")
spy.clear(); R.battle_action(b, "spell", Rng(), uid="p0", target="e1")
check(f"komeiji: recall × 0.96 {spy}", spy and spy[0][:3] == ("satori", "lost_spirit", round(2.8 * 0.96, 6)) and any("古明地姊妹" in x for x in b["battle"]["log"]))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
spy.clear(); R.battle_action(b, "spell", Rng(), uid="p0")
check(f"recall koishi (aoe) {spy}", [x[2] for x in spy if x[0] == "satori"] == [round(1.1 * 0.96, 6)] * 2
      and abs(status.find(unit(b, "satori"), "unconscious")["value"] - 0.3 * 0.96) < 1e-9)
# 想起天子 / 衣玖：要石、電氣龍宮的數字 × 倍率，回合數不變
b = battle((("satori", "UR"), ("tenshi", "LR"), ("iku", "UR")), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
R.battle_action(b, "spell", Rng(), uid="p0")
sa = unit(b, "satori")
check("recall tenshi: taunt 2 + keystone 0.5 × 0.8 on satori", status.find(sa, "taunt")["left"] == 2 and abs(status.find(sa, "keystone")["value"] - 0.4) < 1e-9)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p2")
R.battle_action(b, "spell", Rng(), uid="p0")
check("recall iku: dragon_palace 0.5 × 0.8 (iku's hisou not counted)", all(abs(status.find(m, "dragon_palace")["value"] - 0.4) < 1e-9 for m in b["party"]))

combat.deal, combat.heal = _deal, _heal
print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

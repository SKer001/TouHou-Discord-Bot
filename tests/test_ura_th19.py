"""🐗 TH19 東方獸王園 5 位 (孫美天、三頭慧之子、天火人血槍、豫母都日狹美、日白殘無)：角色檔、符卡、狀態、合奏、引擎實際放一次
只檢查這一代 (設計：docs/dev/characters/th19.md「🎴 設計」；符卡 data/spells/th19.json、狀態 data/statuses/th19.json)"""
import json, os, random, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 th19 卡池還沒公開
from Utils.character_data import load_characters
from Utils.gacha_pools import ALL_GACHA_POOLS
from Database.ura import combat, data, describe, rules, status, run as R

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

class Rng(random.Random):
    """random() 照順序給 values (給完用 last)，其他照 random.Random；傷害浮動固定 1.0"""
    def __init__(s, values=(), last=0.99, seed=1):
        super().__init__(seed); s.values = list(values); s.last = last
    def random(s): return s.values.pop(0) if s.values else s.last
    def uniform(s, a, b): return 1.0

# ---------------- 設計 ----------------
DESIGN = {   # id: (名字, 職業, 階級, 稱號 (低 / 中 / 高), base_stats, 符卡名, emoji)
    "biten": ("孫美天", "sup", ["R", "SR", "SSR"], ["小小聖域的大聖", "幻想鄉的齊天大聖", "仙猴神通的猿神"],
              {"hp": 96, "atk": 19, "def": 11.6}, "猿擊「Monkey Magic」", "🐒"),
    "enoko": ("三頭慧之子", "scout", ["R", "SR", "SSR"], ["寂靜的刻耳柏洛斯", "魔法森林的老山犬", "捕獸夾的不死山犬"],
              {"hp": 98, "atk": 21.5, "def": 10.4}, "三頭「Cerberus Fire」", "🪤"),
    "chiyari": ("天火人血槍", "guard", ["SR", "SSR", "UR"], ["污穢有機物的怪物", "舊血池地獄的宅女", "操縱血與火的天火人"],
                {"hp": 144, "atk": 16.5, "def": 19}, "咒血「Cursed Devil」", "💉"),
    "hisami": ("豫母都日狹美", "guide", ["SR", "SSR", "UR"], ["地獄的美貌跟蹤狂", "甜言蜜語的地獄嚮導", "無處可逃的執行者"],
               {"hp": 102, "atk": 18.5, "def": 11.6}, "執行者「越獄跟蹤狂」", "🍇"),
    "zanmu": ("日白殘無", "atk", ["SSR", "UR", "LR"], ["寂滅為樂之王", "戰國時代的破戒僧", "亡羊王國的人鬼"],
              {"hp": 86, "atk": 31, "def": 8.4}, "「亡羊的王國」", "🕳️"),
}
IDS = list(DESIGN)
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
VARIANTS = "汚撃倶彦徳黒絶呑郷戸妬葱沈猫剥莱"   # 卡面字型的異體字：資料要寫繁體原字 (卡面由 GLYPH_FALLBACK 換)
PREFIX = ["Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・"]

# ---------------- 卡池、角色檔 ----------------
pool = ALL_GACHA_POOLS.get("th19", {})
check("th19 pool unreleased, folder TH19", pool.get("folders") == ["TH19"] and pool.get("released") is False and pool.get("event_only"))
raw = load_characters()
uchars = data.characters()
uuids = [c["gacha"]["uuid"] for c in raw.values()]
for cid, (name, cls, rar, titles, base, sp_name, emoji) in DESIGN.items():
    c = raw.get(cid)
    check(f"{cid} in load_characters", c is not None)
    check(f"{cid} in ura characters", cid in uchars)
    if not c:
        continue
    with open(os.path.join("Characters", "TH19", f"{cid}.json"), encoding="utf-8") as f:
        text = f.read()
    check(f"{cid} file LF + trailing newline + 4-space json", "\r" not in text and text.endswith("}\n")
          and text == json.dumps(c, ensure_ascii=False, indent=4) + "\n")
    check(f"{cid} name / emoji / category", c["name"] == name and c["emoji"] == emoji and c["category"] == "th19")
    check(f"{cid} class {c.get('ura_class')}", c.get("ura_class") == cls and uchars[cid]["class"] == cls)
    check(f"{cid} rarities {c['gacha']['rarities']}", c["gacha"]["rarities"] == rar and c["gacha"]["enabled"] is True)
    check(f"{cid} rarities consecutive", rules.RARITIES.index(rar[0]) + 2 == rules.RARITIES.index(rar[2])
          and rules.RARITIES.index(rar[0]) + 1 == rules.RARITIES.index(rar[1]))
    check(f"{cid} titles", c["gacha"]["titles"] == dict(zip(rar, titles)))
    check(f"{cid} titles <= 9 chars", all(len(t) <= 9 for t in titles))
    check(f"{cid} no variant glyphs", not any(ch in VARIANTS for t in titles + [c["profile"]["title"], c["special_powers"]["name"]] for ch in t))
    check(f"{cid} profile", c["profile"]["title"] == titles[0] and all(c["profile"].get(k) for k in ("species", "ability", "description")))
    check(f"{cid} uuid format", re.fullmatch(r"th19-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", c["gacha"]["uuid"]) is not None)
    check(f"{cid} uuid unique", uuids.count(c["gacha"]["uuid"]) == 1)
    check(f"{cid} base_stats {c['base_stats']}", c["base_stats"] == base)
    check(f"{cid} base ±10%", all(abs(c["base_stats"][k] / CLASS_BASE[cls][i] - 1) <= 0.1 + 1e-9 for i, k in enumerate(("hp", "atk", "def"))))
    # 符卡 (特殊能力)
    sp = data.spells().get(cid)
    check(f"{cid} spell exists", sp is not None)
    if not sp:
        continue
    spw = c["special_powers"]
    check(f"{cid} SP id / name", spw["id"] == f"{cid}_SP" and spw["name"] == sp_name and uchars[cid]["spell_name"] == sp_name)
    check(f"{cid} SP levels = rarities", list(spw["levels"]) == rar)
    for i, r in enumerate(rar):
        lv = spw["levels"][r]
        check(f"{cid} {r} level", lv["id"] == f"{cid}_SP_{['I', 'II', 'III'][i]}" and lv["name"] == PREFIX[i] + sp_name
              and lv["type"] == sp["kind"] and lv["spent"] == sp["b"] and lv["cooldown"] == sp["cd"])
        txt = describe.spell_text(cid, i)
        check(f"{cid} {r} desc = spell_text", txt and lv["desc"] == txt)
    check(f"{cid} spell_text all tiers", describe.spell_text(cid) and describe.spell_note(cid))
    check(f"{cid} statuses exist", all(e.get("status") is None or e["status"] in data.statuses() for e in sp["effects"]))
    check(f"{cid} 3 tiers", len(sp["tiers"]) == 3 and sp["kind"] in ("damage", "heal", "shield", "debuff", "buff", "control", "explore", "action"))
    # 固定的數字不用 "$" (回合數、下數、吸血、BOSS 機率)：合奏 / 想起都不會放大
    check(f"{cid} fixed numbers are literal", all(not (isinstance(e.get(k), str) and e[k].startswith("$"))
                                                  for e in sp["effects"] for k in ("turns", "hits", "drain", "boss_chance")))

with open(os.path.join("Database", "ura", "data", "spells", "th19.json"), encoding="utf-8") as f:
    check("spells/th19.json = 5 ids", sorted(k for k in json.load(f) if not k.startswith("_")) == sorted(IDS))
with open(os.path.join("Database", "ura", "data", "statuses", "th19.json"), encoding="utf-8") as f:
    st_ids = sorted(k for k in json.load(f) if not k.startswith("_"))
check(f"statuses/th19.json {st_ids}", st_ids == ["bear_trap", "monkey_troop", "no_escape"])
ST = data.statuses()
check("monkey troop: holder's own ATK (no source_atk)", ST["monkey_troop"]["on"]["round_end"] == [{"do": "auto_attack", "mult": "value"}]
      and ST["monkey_troop"]["good"] and ST["monkey_troop"]["default"] == 3)
check("bear trap = skip turn, boss immune", set(ST["bear_trap"]["flags"]) == {"skip_turn", "boss_immune", "cleanse"} and not ST["bear_trap"]["good"])
check("no escape: battle, dmg taken + dodge zero", ST["no_escape"]["duration"] == "battle" and ST["no_escape"]["mods"] == {"dmg_taken_pct": "value", "dodge_pct": -1})
check("phrases", all(ST[s].get("phrase") for s in st_ids))

# 數字照設計 (〔低・中・高〕)
SP = data.spells()
def tiers(cid, k): return [t[k] for t in SP[cid]["tiers"]]
check("biten 6/4, monkey 0.2/0.25/0.3, 3 turns", (SP["biten"]["b"], SP["biten"]["cd"]) == (6, 4) and tiers("biten", "v") == [0.2, 0.25, 0.3]
      and SP["biten"]["effects"] == [{"do": "apply", "status": "monkey_troop", "to": "allies", "value": "$v", "turns": 3}])
check("enoko 8/4, 3 hits 0.6/0.7/0.8, trap 20/25/30%", (SP["enoko"]["b"], SP["enoko"]["cd"]) == (8, 4) and tiers("enoko", "m") == [0.6, 0.7, 0.8]
      and tiers("enoko", "c") == [0.2, 0.25, 0.3] and SP["enoko"]["effects"][0]["hits"] == [3, 3] and SP["enoko"]["effects"][1]["turns"] == 1)
check("chiyari 8/4, 1.4/1.7/2.0, drain 100%, taunt 2", (SP["chiyari"]["b"], SP["chiyari"]["cd"]) == (8, 4) and tiers("chiyari", "m") == [1.4, 1.7, 2.0]
      and SP["chiyari"]["effects"][0]["drain"] == 1.0 and SP["chiyari"]["effects"][1] == {"do": "apply", "status": "taunt", "to": "self", "turns": 2})
check("hisami 8/5, sanity 30/40/50, no escape 10/15/20%", (SP["hisami"]["b"], SP["hisami"]["cd"]) == (8, 5) and tiers("hisami", "s") == [30, 40, 50]
      and tiers("hisami", "v") == [0.1, 0.15, 0.2] and not SP["hisami"].get("outside"))
check("zanmu 15/5, 1.2/1.5/1.8, confusion 20/25/30%", (SP["zanmu"]["b"], SP["zanmu"]["cd"]) == (15, 5) and tiers("zanmu", "m") == [1.2, 1.5, 1.8]
      and tiers("zanmu", "c") == [0.2, 0.25, 0.3] and SP["zanmu"]["effects"][1]["boss_chance"] == 0.5 and SP["zanmu"]["effects"][1]["turns"] == 1)

# 🌑 合奏：只有地獄的主從 (殘無的間諜不做)
ens = rules.ENSEMBLES.get("hell_master", {})
check("hell_master members", tuple(ens.get("members", ())) == ("zanmu", "hisami") and ens.get("mult") == 1.2)
check("ensemble only zanmu / hisami", {c for c in IDS if SP[c].get("ensemble")} == {"zanmu", "hisami"}
      and SP["zanmu"]["ensemble"] == SP["hisami"]["ensemble"] == "hell_master")
check("no spy ensemble", not any(set(e["members"]) == {"biten", "enoko", "chiyari"} for e in rules.ENSEMBLES.values()))
check("ensemble text", "🌑 地獄的主從：日白殘無、豫母都日狹美都在隊上" in describe.spell_text("zanmu")
      and "傷害倍率、波長錯亂的數字 × 1.2" in describe.spell_text("zanmu") and "常識度、無處可逃的數字 × 1.2" in describe.spell_text("hisami"))
check("desc texts", "那位隊友自己的 ATK ×〔R 20%・SR 25%・SSR 30%〕" in describe.spell_text("biten")
      and "捕獸夾 1 回合（跳過行動；BOSS 無效）" in describe.spell_text("enoko")
      and "回自己造成傷害的 100% HP；之後自己 📣 嘲諷 2 回合" in describe.spell_text("chiyari")
      and "讓一隻敵人 👣 無處可逃（這場戰鬥受到的傷害 +〔SR 10%・SSR 15%・UR 20%〕、閃避歸零）" in describe.spell_text("hisami")
      and "BOSS 機率減半" in describe.spell_text("zanmu"))

# ---------------- 引擎 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, uchars[cid])
def battle(team, foes=("lost_spirit",), kind="normal", floor=1):
    r = R.new_run("s19", [card(c, rr, i=i) for i, (c, rr) in enumerate(team)], {}, 0, random.Random(5))
    r["floor"] = floor
    combat.start(r, kind, list(foes), Rng())
    return r
def solo_turn(b):   # 這回合可以多動幾次，放符卡後不會馬上進敵方回合
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def no_skill(b):
    for f in b["battle"]["foes"]:
        f["skills"] = []
def logs(b, key): return sum(key in x for x in b["battle"]["log"])
def tank(b, hp=99999):   # 敵人打不死 (看狀態用)
    for f in b["battle"]["foes"]:
        f["base_hp"] = f["hp"] = hp

# 每位角色每一階都能放一次 (2 隻敵人、選第一隻)
for cid, d in DESIGN.items():
    for r in d[2]:
        b = battle(((cid, r), ("marisa", "SR"), ("meiling", "SR")), foes=("lost_spirit", "lost_spirit"))
        b["sanity"] = 500; solo_turn(b)
        why = R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
        u = b["party"][0]
        check(f"{cid} {r} casts ({why})", why is None and u["cd"] == u["cd_max"] > 0)

_calls, _orig_deal = [], combat.deal
def _spy(run, a, t, m, rng, **kw):
    _calls.append({"a": a["uid"] if a else None, "t": t["uid"], "m": m, "src": kw.get("source_atk")})
    return _orig_deal(run, a, t, m, rng, **kw)

# 🐒 孫美天：全隊猴群 3 回合，每回合結束每位隊友的猴子用「那位隊友自己的 ATK」× 數字 打一隻
b = battle((("biten", "SSR"), ("flandre", "UR"), ("meiling", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
no_skill(b); solo_turn(b)
R.battle_action(b, "spell", Rng(), uid="p0")
check("monkeys on all allies 30% / 3 rounds", all(status.find(m, "monkey_troop") and abs(status.find(m, "monkey_troop")["value"] - 0.3) < 1e-9
                                                  and status.find(m, "monkey_troop")["left"] == 3 for m in b["party"]))
combat.deal = _spy; _calls.clear()
for m in b["party"]:
    status.apply(m, "invuln", turns=5)   # 敵人打不痛，只看猴子
atk = {m["uid"]: combat.eff_atk(m) for m in b["party"]}
combat.enemy_phase(b, Rng())
combat.deal = _orig_deal
monkey = [c for c in _calls if c["a"] in atk and c["src"] is not None]
check(f"each ally's monkey hits once with own ATK {monkey}", sorted(c["a"] for c in monkey) == sorted(atk)
      and all(abs(c["src"] - atk[c["a"]]) < 1e-9 and abs(c["m"] - 0.3) < 1e-9 for c in monkey)
      and logs(b, "🐒 幫忙攻擊") == 3)
check("monkeys tick down", all(status.find(m, "monkey_troop")["left"] == 2 for m in b["party"]))
b["party"][2]["alive"] = False
combat.enemy_phase(b, Rng())
check("dead ally's monkey doesn't attack", logs(b, "🐒 幫忙攻擊") == 3 + 2)

# 🪤 三頭慧之子：連打 3 下，打中的每一隻 (同一隻只算一次) 各有機率被捕獸夾夾住 1 回合；BOSS 無效
b = battle((("enoko", "SSR"),), foes=("lost_spirit",) * 3)
no_skill(b); solo_turn(b); tank(b)
combat.deal = _spy; _calls.clear()
R.battle_action(b, "spell", Rng(last=0.0), uid="p0")
combat.deal = _orig_deal
hit = {c["t"] for c in _calls}
trapped = {f["uid"] for f in b["battle"]["foes"] if status.has(f, "bear_trap")}
check(f"enoko 3 hits x0.8 {_calls}", len(_calls) == 3 and all(abs(c["m"] - 0.8) < 1e-9 for c in _calls))
check(f"trap every foe hit (once each) {trapped}", trapped == hit and trapped
      and all(status.find(f, "bear_trap")["left"] == 1 for f in b["battle"]["foes"] if f["uid"] in trapped))
hp0 = b["party"][0]["hp"]
combat.enemy_phase(b, Rng())
check("trapped foes skip their turn", logs(b, "動不了") == len(trapped) and (len(trapped) < 3 or b["party"][0]["hp"] == hp0))
check("trap lasts 1 round", not any(status.has(f, "bear_trap") for f in b["battle"]["foes"]))
b = battle((("enoko", "SSR"),), foes=("lost_spirit",) * 3)
solo_turn(b); tank(b); R.battle_action(b, "spell", Rng(last=0.99), uid="p0")
check("trap 30%: 0.99 misses", not any(status.has(f, "bear_trap") for f in b["battle"]["foes"]))
b = battle((("enoko", "R"),), foes=("lost_spirit",) * 3)
solo_turn(b); tank(b); R.battle_action(b, "spell", Rng(last=0.21), uid="p0")
check("trap R 20%: 0.21 misses", not any(status.has(f, "bear_trap") for f in b["battle"]["foes"]))
b = battle((("enoko", "SSR"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(last=0.0), uid="p0")
check("trap: boss immune", not status.has(b["battle"]["foes"][0], "bear_trap") and "BOSS 無效" in describe.spell_text("enoko"))

# 💉 天火人血槍：打一隻，回自己造成傷害的 100% HP；之後自己嘲諷 2 回合
b = battle((("chiyari", "UR"), ("marisa", "SR")), foes=("ura_mokou", "lost_spirit"), kind="boss", floor=10)
solo_turn(b)
cy, boss = b["party"][0], b["battle"]["foes"][0]
cy["hp"] = 10; bh0 = boss["hp"]
combat.deal = _spy; _calls.clear()
R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
combat.deal = _orig_deal
dealt = bh0 - boss["hp"]
check(f"chiyari UR x2.0 on target {_calls}", _calls[0]["t"] == "e0" and abs(_calls[0]["m"] - 2.0) < 1e-9 and dealt > 0)
check(f"chiyari drains 100% ({dealt})", cy["hp"] == min(combat.max_hp(cy), 10 + dealt))
check("chiyari taunt 2", status.find(cy, "taunt") and status.find(cy, "taunt")["left"] == 2)
b = battle((("chiyari", "SR"),), foes=("lost_spirit",))
solo_turn(b)
cy, f = b["party"][0], b["battle"]["foes"][0]
cy["hp"] = 1; f["hp"] = 3
R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check(f"drain counts only HP actually removed (overkill) {cy['hp']}", cy["hp"] == 1 + 3)

# 🍇 豫母都日狹美：常識度 + 一隻敵人無處可逃 (這場戰鬥受到的傷害 +、閃避歸零)；戰鬥中才能放
b = battle((("hisami", "UR"), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
b["sanity"] = 500; solo_turn(b); tank(b)
R.battle_action(b, "spell", Rng(), uid="p0", target="e1")
e0, e1 = b["battle"]["foes"]
check("hisami sanity +50", b["sanity"] == 550)
check("no escape on chosen foe only, 20%", status.has(e1, "no_escape") and not status.has(e0, "no_escape")
      and abs(status.mod(e1, "dmg_taken_pct") - 0.2) < 1e-9 and combat.is_guilty(e1) and not combat.is_guilty(e0))
status.apply(e1, "scoop", value=0.2)
check("no escape + aya's scoop add up", abs(status.mod(e1, "dmg_taken_pct") - 0.4) < 1e-9)
status.remove(e1, "scoop")
ma = b["party"][1]
hp_a = e0["hp"]; combat.deal(b, ma, e0, 1.0, Rng()); d0 = hp_a - e0["hp"]
hp_b = e1["hp"]; combat.deal(b, ma, e1, 1.0, Rng()); d1 = hp_b - e1["hp"]
check(f"no escape: +20% damage ({d0} -> {d1})", d1 == max(1, rules.round_half(d0 * 1.2)) or abs(d1 - d0 * 1.2) <= 1)
for f in (e0, e1):
    status.apply(f, "gale")   # 閃避 +30%
    f["dodge"] = 0.2
hp_a, hp_b = e0["hp"], e1["hp"]
combat.deal(b, ma, e0, 1.0, Rng(last=0.0), single=True)
combat.deal(b, ma, e1, 1.0, Rng(last=0.0), single=True)
check("no escape: dodge zero (gale + base dodge)", e0["hp"] == hp_a and e1["hp"] < hp_b)
b = battle((("hisami", "SR"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("no escape works on boss (10%)", abs(status.mod(b["battle"]["foes"][0], "dmg_taken_pct") - 0.1) < 1e-9)
check("hisami battle only", combat.spell_ready(b, b["party"][0], in_battle=False) is not None)
combat.finish(b)
check("no escape ends with the battle", not status.has(b["battle"]["foes"][0], "no_escape"))

# 🕳️ 日白殘無：全體 + 打中的每一隻各有機率波長錯亂 1 回合 (BOSS 機率減半)
b = battle((("zanmu", "LR"),), foes=("lost_spirit",) * 3)
solo_turn(b); tank(b)
combat.deal = _spy; _calls.clear()
R.battle_action(b, "spell", Rng(last=0.0), uid="p0")
combat.deal = _orig_deal
check(f"zanmu LR x1.8 on all {_calls}", len(_calls) == 3 and all(abs(c["m"] - 1.8) < 1e-9 for c in _calls))
check("zanmu confusion on hit foes", all(status.has(f, "wave_confusion") for f in b["battle"]["foes"]))
b = battle((("zanmu", "LR"),), foes=("lost_spirit",) * 3)
solo_turn(b); tank(b); R.battle_action(b, "spell", Rng(last=0.31), uid="p0")
check("zanmu LR 30%: 0.31 misses", not any(status.has(f, "wave_confusion") for f in b["battle"]["foes"]))
for roll, want in ((0.14, True), (0.16, False)):   # LR 30% × BOSS 0.5 = 15%
    b = battle((("zanmu", "LR"),), foes=("ura_mokou",), kind="boss", floor=10)
    solo_turn(b); R.battle_action(b, "spell", Rng([roll]), uid="p0")
    check(f"zanmu boss confusion 15% (roll {roll})", status.has(b["battle"]["foes"][0], "wave_confusion") == want)

# 🌑 地獄的主從：殘無、日狹美同隊 (活著) ➔ 兩人的 $ 數字 × 1.2；少一位 / 倒下就沒有
for roll, want in ((0.17, True), (0.19, False)):   # LR 30% × 1.2 × BOSS 0.5 = 18%
    b = battle((("zanmu", "LR"), ("hisami", "UR")), foes=("ura_mokou",), kind="boss", floor=10)
    solo_turn(b)
    combat.deal = _spy; _calls.clear()
    R.battle_action(b, "spell", Rng([roll]), uid="p0")
    combat.deal = _orig_deal
    check(f"hell_master zanmu x2.16 + boss confusion 18% (roll {roll})", abs(_calls[0]["m"] - 2.16) < 1e-9
          and status.has(b["battle"]["foes"][0], "wave_confusion") == want and logs(b, "🌑 地獄的主從！效果 × 1.2") == 1)
b = battle((("hisami", "UR"), ("zanmu", "SSR")), foes=("ura_mokou",), kind="boss", floor=10)
b["sanity"] = 500; solo_turn(b)
R.battle_action(b, "spell", Rng(), uid="p0")
check("hell_master hisami sanity 60 + no escape 24%", b["sanity"] == 560
      and abs(status.find(b["battle"]["foes"][0], "no_escape")["value"] - 0.24) < 1e-9)
b = battle((("hisami", "UR"), ("zanmu", "SSR")), foes=("ura_mokou",), kind="boss", floor=10)
b["sanity"] = 500; solo_turn(b); b["party"][1]["alive"] = False
R.battle_action(b, "spell", Rng(), uid="p0")
check("hell_master off when zanmu is down", b["sanity"] == 550
      and abs(status.find(b["battle"]["foes"][0], "no_escape")["value"] - 0.2) < 1e-9)
b = battle((("zanmu", "UR"), ("marisa", "SR")), foes=("lost_spirit",) * 2)
solo_turn(b); tank(b)
combat.deal = _spy; _calls.clear()
R.battle_action(b, "spell", Rng(), uid="p0")
combat.deal = _orig_deal
check("no ensemble without hisami (x1.5)", all(abs(c["m"] - 1.5) < 1e-9 for c in _calls) and logs(b, "地獄的主從") == 0)

print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

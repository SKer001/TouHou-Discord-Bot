"""🌏 TH15 東方紺珠傳 (+ TH15.5 依神女苑、依神紫苑) 9 位：角色檔、符卡、狀態、合奏、戰鬥 (只檢查這一代)"""
import json, os, random, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 th15 卡池還沒公開
from Utils.character_data import load_characters
from Utils.gacha_pools import ALL_GACHA_POOLS
from Database.ura import combat, data, rules, status, describe as DS, run as R

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

class Rng(random.Random):
    """random() 照順序給 values (給完用 last)，uniform 固定 1.0 (傷害沒有亂數)"""
    def __init__(s, values=(), last=0.99, seed=1):
        super().__init__(seed); s.values = list(values); s.last = last
    def random(s): return s.values.pop(0) if s.values else s.last
    def uniform(s, a, b): return 1.0

# ---------------- 設計 (docs/dev/characters/th15.md「🎴 設計」) ----------------
GEN = {   # id: (名字, 職業, 階級, 卡牌稱號, 招牌符卡)
    "seiran": ("清蘭", "scout", ["R", "SR", "SSR"], ["淺蔥色的鷹兔", "超愛地上的月兔", "異次元的月狂之槍"], "銃符「Lunatic Gun」"),
    "ringo": ("鈴瑚", "sup", ["R", "SR", "SSR"], ["橘色的鷹兔", "鈴瑚屋的店長", "越吃越強的月兔"], "兔符「Dango Influence」"),
    "doremy": ("哆來咪·蘇伊特", "guide", ["SR", "SSR", "UR"], ["夢之支配者", "使人做夢的妖怪", "食夢造夢的夢貘"], "夢符「Dream Catcher」"),
    "sagume": ("稀神探女", "guide", ["SR", "SSR", "UR"], ["招來口舌之禍的女神", "沉默寡言的月之民", "逆轉事態的孤翼白鷺"], "「孤翼的白鷺」"),
    "clownpiece": ("克勞恩皮絲", "sup", ["SR", "SSR", "UR"], ["地獄的妖精", "狂氣的地獄妖精", "擦彈地獄火的小丑"], "獄炎「Graze Inferno」"),
    "junko": ("純狐", "atk", ["SSR", "UR", "LR"], ["無名的存在", "向嫦娥復仇的仙靈", "純化萬物的神靈"], "純符「Purely Bullet Hell」"),
    "hecatia": ("赫卡提亞·拉碧斯拉祖利", "guard", ["SSR", "UR", "LR"], ["地獄的女神", "穿著怪T恤的女神", "三位一體論狂想曲"], "「Trinitarian Rhapsody」"),
    "joon": ("依神女苑", "atk", ["SR", "SSR", "UR"], ["最凶最惡的雙子之妹", "得到一切的石油姐妹", "使人散財的泡沫女王"], "「Queen of Bubble」"),
    "shion": ("依神紫苑", "guard", ["SR", "SSR", "UR"], ["最凶最惡的雙子之姐", "粗衣糲食的貧窮神", "降下不幸的極貧神"], "「最凶最惡的極貧不幸神」"),
}
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
VARIANTS = "汚撃倶彦徳黒絶呑郷戸葱沈妬猫剥莱"   # 草案 / 卡面字型的異體字：資料一律寫繁體原字
TIERS = {   # 符卡數字照設計
    "seiran": [{"m": 1.8}, {"m": 2.1}, {"m": 2.4}],
    "ringo": [{"h": 0.15, "v": 0.04}, {"h": 0.2, "v": 0.05}, {"h": 0.25, "v": 0.06}],
    "doremy": [{"s": 30, "c": 0.25}, {"s": 40, "c": 0.3}, {"s": 50, "c": 0.35}],
    "sagume": [{"s": 20, "r": 0.15}, {"s": 30, "r": 0.2}, {"s": 40, "r": 0.25}],
    "clownpiece": [{"v": 0.3}, {"v": 0.35}, {"v": 0.4}],
    "junko": [{"m": 1.1}, {"m": 1.4}, {"m": 1.7}],
    "hecatia": [{"d": 0.2, "r": 0.25}, {"d": 0.25, "r": 0.3}, {"d": 0.3, "r": 0.35}],
    "joon": [{"m": 2.5}, {"m": 3.0}, {"m": 3.5}],
    "shion": [{"c": 0.25}, {"c": 0.3}, {"c": 0.35}],
}
BCD = {"seiran": (8, 4), "ringo": (10, 5), "doremy": (10, 6), "sagume": (8, 6), "clownpiece": (6, 4),
       "junko": (15, 5), "hecatia": (8, 4), "joon": (8, 3), "shion": (8, 4)}
KIND = {"seiran": "damage", "ringo": "heal", "doremy": "control", "sagume": "buff", "clownpiece": "buff",
        "junko": "damage", "hecatia": "shield", "joon": "damage", "shion": "shield"}
ENS = {"eagle_rabbit": ("🐰 月兔偵察隊", {"seiran", "ringo"}), "yorigami": ("💸 最凶最惡的雙子", {"joon", "shion"}),
       "lunar_invasion": ("🪐 月面侵攻軍", {"junko", "hecatia", "clownpiece"})}
NEW_STATUSES = {"dango_power", "reversal", "lunatic_torch", "three_bodies", "spare_body", "bad_luck"}

# ---------------- 卡池 / 角色檔 ----------------
pool = ALL_GACHA_POOLS.get("th15", {})
check("th15 pool unreleased, folder TH15", pool.get("folders") == ["TH15"] and pool.get("released") is False and pool.get("event_only"))
allc = load_characters()
chars = data.characters()
uuids = [c["gacha"].get("uuid") for c in allc.values()]
check("uuid unique (all characters)", len(uuids) == len(set(uuids)))
th15_files = sorted(f[:-5] for f in os.listdir(os.path.join(ROOT, "Characters", "TH15")) if f.endswith(".json"))
check(f"TH15 folder = 9 characters {th15_files}", th15_files == sorted(GEN))
SP = data.spells()
for cid, (name, cls, rar, titles, spname) in GEN.items():
    path = os.path.join(ROOT, "Characters", "TH15", f"{cid}.json")
    raw = open(path, encoding="utf-8").read()   # 文字模式讀：Windows 的 autocrlf 簽出來是 CRLF (git 裡是 LF)
    c = json.loads(raw)
    check(f"{cid} file format (4 spaces, LF, trailing newline)", raw == json.dumps(c, ensure_ascii=False, indent=4) + "\n")
    check(f"{cid} loaded", cid in allc and cid in chars and allc[cid]["category"] == "th15" and c["id"] == cid)
    check(f"{cid} name / emoji", c["name"] == name and chars[cid]["name"] == name and c["emoji"])
    check(f"{cid} class {c.get('ura_class')}", c["ura_class"] == cls and chars[cid]["class"] == cls)
    check(f"{cid} rarities", c["gacha"]["rarities"] == rar and c["gacha"]["enabled"] is True)
    check(f"{cid} titles", [c["gacha"]["titles"].get(r) for r in rar] == titles and set(c["gacha"]["titles"]) == set(rar))
    check(f"{cid} titles <= 9 chars", all(len(t) <= 9 for t in titles) and len(set(titles)) == 3)
    txt = "".join(titles) + c["profile"]["title"] + c["profile"]["description"]
    check(f"{cid} no variant glyphs", not any(ch in txt for ch in VARIANTS))
    check(f"{cid} uuid", re.fullmatch(r"th15-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", c["gacha"]["uuid"]) is not None)
    check(f"{cid} profile", all(c["profile"].get(k) for k in ("title", "species", "ability", "description")))
    b = c["base_stats"]
    check(f"{cid} base ±10% {b}", all(abs(b[k] / CLASS_BASE[cls][i] - 1) <= 0.1 + 1e-9 for i, k in enumerate(("hp", "atk", "def"))))
    spw = c["special_powers"]
    check(f"{cid} SP id / name", spw["id"] == f"{cid}_SP" and spw["name"] == spname and list(spw["levels"]) == rar)
    for i, r in enumerate(rar):
        lv = spw["levels"][r]
        check(f"{cid} {r} level", lv["id"] == f"{cid}_SP_{('I', 'II', 'III')[i]}"
              and lv["name"] == ("Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・")[i] + spname
              and lv["type"] == SP[cid]["kind"] and lv["spent"] == SP[cid]["b"] and lv["cooldown"] == SP[cid]["cd"])
        check(f"{cid} {r} desc = spell_text", lv["desc"] == DS.spell_text(cid, i) and len(lv["desc"]) > 10)
# 圖鑑稱號 = 那一作的官方稱號 (清蘭、鈴瑚用全名，卡面才用「鷹兔」)
check("profile titles", allc["seiran"]["profile"]["title"] == "淺蔥色的Eagle Rabbit" and allc["ringo"]["profile"]["title"] == "橘色的Eagle Rabbit"
      and allc["junko"]["profile"]["title"] == "無名的存在")

# ---------------- 符卡 / 狀態 ----------------
with open(os.path.join(ROOT, "Database", "ura", "data", "spells", "th15.json"), encoding="utf-8") as f:
    own_spells = {k for k in json.load(f) if not k.startswith("_")}
with open(os.path.join(ROOT, "Database", "ura", "data", "statuses", "th15.json"), encoding="utf-8") as f:
    own_st = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
check(f"spells/th15.json = 9 spells {own_spells}", own_spells == set(GEN))
check(f"statuses/th15.json = new statuses {set(own_st)}", set(own_st) == NEW_STATUSES and all(v.get("phrase") for v in own_st.values()))
ST = data.statuses()
for cid in GEN:
    sp = SP[cid]
    check(f"{cid} spell numbers", sp["tiers"] == TIERS[cid] and (sp["b"], sp["cd"]) == BCD[cid] and sp["kind"] == KIND[cid] and sp.get("desc"))
    check(f"{cid} statuses exist", all(e.get("status") is None or e["status"] in ST for e in sp["effects"]))
    check(f"{cid} turns fixed", all(not isinstance(e.get("turns"), str) for e in sp["effects"]))
    for i in range(3):
        check(f"{cid} spell_text tier {i}", len(DS.spell_text(cid, i)) > 10)
check("seiran ignore_def fixed 0.5", SP["seiran"]["effects"][0]["ignore_def"] == 0.5)
check("joon money fixed 1.3", {"do": "money_mult", "value": 1.3} in SP["joon"]["effects"])
check("torch +10% fixed", ST["lunatic_torch"]["mods"]["dmg_taken_pct"] == 0.1)
check("existing statuses reused", all(any(e.get("status") == s for c in GEN for e in SP[c]["effects"]) for s in ("sleep", "breach", "taunt")))
# 🎶 合奏
for key, (ename, members) in ENS.items():
    e = rules.ENSEMBLES.get(key, {})
    check(f"ensemble {key}", e.get("name") == ename and set(e.get("members", ())) == members and e.get("mult") == 1.2)
    check(f"ensemble {key} on members' spells", all(SP[m].get("ensemble") == key for m in members))
check("doremy / sagume no ensemble", not SP["doremy"].get("ensemble") and not SP["sagume"].get("ensemble"))
txt = {c: DS.spell_text(c) for c in GEN}
check("desc th15", "無視敵人 50% 的 DEF" in txt["seiran"] and "月兔偵察隊" in txt["ringo"] and "糰子之力" in txt["ringo"]
      and "BOSS 無效" in txt["doremy"] and "睡著 1 回合" in txt["doremy"] and "逆轉 2 回合" in txt["sagume"]
      and "受到的傷害 +10%" in txt["clownpiece"] and "破綻" in txt["junko"] and "月面侵攻軍" in txt["junko"]
      and "備用的身體" in txt["hecatia"] and "賽錢 × 1.3" in txt["joon"] and "不幸" in txt["shion"] and "最凶最惡的雙子" in txt["shion"])
check("desc tier values", "〔R 1.8・SR 2.1・SSR 2.4〕" in txt["seiran"] and "〔SR 25%・SSR 30%・UR 35%〕機率 💤" in txt["doremy"]
      and "〔SSR 1.1・UR 1.4・LR 1.7〕" in txt["junko"])

# ---------------- 戰鬥 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def battle(team, foes=("lost_spirit",), kind="normal", floor=1, rng=None):
    r = R.new_run("th15", [card(c, rr, i=i) for i, (c, rr) in enumerate(team)], {}, 0, random.Random(5))
    r["floor"] = floor
    combat.start(r, kind, list(foes), rng or Rng())
    return r
def solo_turn(b):   # 我方這回合可以多動幾次，放符卡後不會馬上進敵方回合
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def tanky(b):   # 敵人血加厚，符卡打不死 (測狀態用)
    for f in b["battle"]["foes"]:
        f["hp"] = 10 ** 6
def expect_hit(b, u, f, mult, ignore_def=0.0):
    atk = combat.eff_atk(u, b["battle"]) * mult * status.final_mult(f, "incoming_atk_mult")
    df = combat.eff_def(f) * (1 - ignore_def)
    return max(1, rules.round_half(atk * (1 - rules.dmg_reduction(df)) * (1 + status.mod(f, "dmg_taken_pct"))))
BOSS = dict(foes=("ura_mokou",), kind="boss", floor=10)

# 每一位、每一階都放得出來
for cid, (_, _, rar, _, _) in GEN.items():
    for r in rar:
        b = battle(((cid, r), ("marisa", "SR")), foes=("lost_spirit", "lost_spirit"))
        tanky(b); solo_turn(b)
        tgt = "e0" if SP[cid]["target"] == "enemy_one" else None
        why = R.battle_action(b, "spell", Rng(), uid="p0", target=tgt)
        check(f"{cid} {r} casts ({why})", why is None and b["party"][0]["cd"] > 0 and b["b"] == 50 - SP[cid]["b"])

# 🔫 清蘭：無視一半 DEF；🐰 月兔偵察隊 × 1.2 (無視 DEF 不放大)
b = battle((("seiran", "SR"),), **BOSS)
se, boss = b["party"][0], b["battle"]["foes"][0]
want = expect_hit(b, se, boss, 2.1, 0.5); hp0 = boss["hp"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check(f"seiran ignore 50% DEF ({hp0 - boss['hp']} vs {want})", hp0 - boss["hp"] == want and want > expect_hit(b, se, boss, 2.1))
b = battle((("seiran", "SR"), ("ringo", "SR")), **BOSS)
se, boss = b["party"][0], b["battle"]["foes"][0]
want = expect_hit(b, se, boss, 2.1 * 1.2, 0.5); hp0 = boss["hp"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check(f"eagle rabbit seiran x1.2 ({hp0 - boss['hp']} vs {want})", hp0 - boss["hp"] == want and any("月兔偵察隊" in x for x in b["battle"]["log"]))

# 🍡 鈴瑚：全隊回血 + 糰子之力 (整場、最多 3 層)；合奏 × 1.2
b = battle((("ringo", "SR"), ("marisa", "SR")), **BOSS)
ri, ma = b["party"]
ma["hp"] = 1
for _ in range(4):
    solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
st = status.find(ma, "dango_power")
check(f"ringo dango x3 ({st and st['stacks']})", st["stacks"] == 3 and abs(st["value"] - 0.05) < 1e-9
      and abs(status.stat_mult(ma, "atk_pct") - 1.15) < 1e-9 and ma["hp"] > 1)
combat.finish(b)
check("dango ends with battle", not status.has(ma, "dango_power") and not status.has(ri, "dango_power"))
b = battle((("ringo", "SSR"), ("seiran", "R")), **BOSS)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("eagle rabbit dango 6% x1.2", abs(status.find(b["party"][1], "dango_power")["value"] - 0.072) < 1e-9)
b = battle((("ringo", "SR"), ("merlin", "SR")), **BOSS)   # 跟梅露蘭的強化・ATK 是不同狀態 ➔ 相加
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1"); R.battle_action(b, "spell", Rng(), uid="p0")
check("dango + buff_atk add", abs(status.stat_mult(b["party"][0], "atk_pct") - 1.30) < 1e-9)

# 💭 哆來咪：常識度 + 敵人全體各自擲睡著 (1 回合)；BOSS 無效
b = battle((("doremy", "SR"),), foes=("lost_spirit",) * 3)
tanky(b); b["sanity"] = 500
solo_turn(b); R.battle_action(b, "spell", Rng([0.1, 0.5, 0.2]), uid="p0")
fs = b["battle"]["foes"]
check("doremy sanity + sleep by chance", b["sanity"] == 530 and [status.has(f, "sleep") for f in fs] == [True, False, True])
combat.enemy_phase(b, Rng())
check("sleeping foes skip, sleep wears off", sum("動不了" in x for x in b["battle"]["log"]) == 2 and not any(status.has(f, "sleep") for f in fs))
b = battle((("doremy", "UR"),), **BOSS)
solo_turn(b); R.battle_action(b, "spell", Rng([0.0]), uid="p0")
check("doremy sleep: boss immune", not status.has(b["battle"]["foes"][0], "sleep"))

# 🪶 稀神探女：常識度 + 全隊逆轉 (減傷 + 反彈減傷後的傷害)
b = battle((("sagume", "SSR"), ("marisa", "SR")), **BOSS)
sa, ma, boss = b["party"][0], b["party"][1], b["battle"]["foes"][0]
b["sanity"] = 500
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("sagume sanity + reversal all", b["sanity"] == 530 and all(abs(status.find(m, "reversal")["value"] - 0.2) < 1e-9 for m in (sa, ma))
      and status.find(ma, "reversal")["left"] == 2)
raw = combat.eff_atk(boss) * (1 - rules.dmg_reduction(combat.eff_def(ma)))
bhp = boss["hp"]; d = combat.deal(b, boss, ma, 1.0, Rng())
check(f"reversal -20% ({d} vs {raw:.1f}) + reflect 20% of it", d == max(1, rules.round_half(raw * 0.8))
      and bhp - boss["hp"] == max(1, rules.round_half(d * 0.2)))

# 🗽 克勞恩皮絲：全隊狂氣火炬 (ATK +、受到的傷害 +10%)；🪐 月面侵攻軍 ATK + × 1.2、+10% 不放大
b = battle((("clownpiece", "SR"), ("marisa", "SR")), **BOSS)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
ma = b["party"][1]
check("torch atk +30%, dmg taken +10%, 3 rounds", abs(status.stat_mult(ma, "atk_pct") - 1.3) < 1e-9
      and abs(status.mod(ma, "dmg_taken_pct") - 0.1) < 1e-9 and status.find(ma, "lunatic_torch")["left"] == 3)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")   # 輔助的淨化清不掉 (好狀態)
check("torch survives support cleanse", status.has(ma, "lunatic_torch"))
LUNAR = (("junko", "LR"), ("hecatia", "LR"), ("clownpiece", "UR"))
b = battle(LUNAR, **BOSS)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p2")
ju = b["party"][0]
check("lunar invasion torch 40% x1.2 = 48%, +10% fixed", abs(status.find(ju, "lunatic_torch")["value"] - 0.48) < 1e-9
      and abs(status.mod(ju, "dmg_taken_pct") - 0.1) < 1e-9)

# ⚜️ 純狐：全體 + 打中的破綻 (整場)；🪐 月面侵攻軍 LR 1.7 × 1.2 = 2.04
b = battle((("junko", "LR"),), foes=("lost_spirit",) * 3)
tanky(b)
ju, fs = b["party"][0], b["battle"]["foes"]
want = expect_hit(b, ju, fs[0], 1.7); hp0 = fs[0]["hp"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check(f"junko all x1.7 ({hp0 - fs[0]['hp']} vs {want}) + breach all", hp0 - fs[0]["hp"] == want and all(status.has(f, "breach") for f in fs))
want2 = expect_hit(b, ju, fs[0], 1.7); hp0 = fs[0]["hp"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check(f"breach: second hit harder ({hp0 - fs[0]['hp']} vs {want2} > {want})", hp0 - fs[0]["hp"] == want2 and want2 > want)
check("breach no stack", sum(s["id"] == "breach" for s in fs[0]["statuses"]) == 1 and status.find(fs[0], "breach")["stacks"] == 1)
b = battle(LUNAR, foes=("lost_spirit",) * 2)
tanky(b)
ju, f0 = b["party"][0], b["battle"]["foes"][0]
want = expect_hit(b, ju, f0, 1.7 * 1.2); hp0 = f0["hp"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check(f"lunar invasion junko 2.04 ({hp0 - f0['hp']} vs {want})", hp0 - f0["hp"] == want and any("月面侵攻軍" in x for x in b["battle"]["log"]))
b = battle((("junko", "LR"), ("hecatia", "LR")), foes=("lost_spirit",) * 2)
check("lunar invasion needs all 3", combat.ensemble_mult(b, SP["junko"]) == 1.0)
b = battle(LUNAR, **BOSS); b["party"][2]["alive"] = False
check("lunar invasion off when one is down", combat.ensemble_mult(b, SP["junko"]) == 1.0)

# 🪐 赫卡提亞：嘲諷 + 三副身體 (減傷) + 備用的身體 (倒下復活一次；被救過之後再放只少了復活)
b = battle((("hecatia", "SSR"), ("marisa", "SR")), **BOSS)
he, boss = b["party"][0], b["battle"]["foes"][0]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("hecatia taunt + 3 bodies 20% + spare 25%", status.has(he, "taunt") and abs(status.find(he, "three_bodies")["value"] - 0.2) < 1e-9
      and abs(status.find(he, "spare_body")["value"] - 0.25) < 1e-9 and combat._choose_target(b, Rng()) is he)
he["hp"] = 1; combat.deal(b, boss, he, 1.0, Rng())
check(f"spare body revive 25% ({he['hp']})", he["alive"] and he["hp"] == rules.round_half(combat.max_hp(he) * 0.25)
      and not status.has(he, "spare_body") and combat.saved_this_battle(b, he))
status.remove(he, "three_bodies")
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("recast after saved: 3 bodies yes, spare no", status.has(he, "three_bodies") and not status.has(he, "spare_body")
      and any("已經被救過" in x for x in b["battle"]["log"]))
b = battle(LUNAR, **BOSS)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p1")
he = b["party"][1]
check("lunar invasion hecatia 36% / 42%", abs(status.find(he, "three_bodies")["value"] - 0.36) < 1e-9
      and abs(status.find(he, "spare_body")["value"] - 0.42) < 1e-9 and status.find(he, "taunt")["left"] == 2)

# 💸 依神女苑：單體 + 這場賽錢 × 1.3 (不疊、取高的)；💸 雙子合奏只放大傷害倍率
b = battle((("joon", "SR"),), **BOSS)
jo, boss = b["party"][0], b["battle"]["foes"][0]
want = expect_hit(b, jo, boss, 2.5); hp0 = boss["hp"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check(f"joon x2.5 ({hp0 - boss['hp']} vs {want}) + money 1.3", hp0 - boss["hp"] == want and b["battle"]["spell_money"] == 1.3)
b = battle((("joon", "SR"), ("shion", "SR")), **BOSS)
jo, boss = b["party"][0], b["battle"]["foes"][0]
want = expect_hit(b, jo, boss, 2.5 * 1.2); hp0 = boss["hp"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check(f"yorigami joon x3.0 ({hp0 - boss['hp']} vs {want}), money still 1.3", hp0 - boss["hp"] == want and b["battle"]["spell_money"] == 1.3)
b = battle((("lyrica", "SSR"), ("joon", "SR"), ("koakuma", "SR")), **BOSS)
solo_turn(b)
R.battle_action(b, "spell", Rng(), uid="p0"); m1 = b["battle"]["spell_money"]
R.battle_action(b, "spell", Rng(), uid="p1", target="e0"); m2 = b["battle"]["spell_money"]
R.battle_action(b, "spell", Rng(), uid="p2"); m3 = b["battle"]["spell_money"]
check(f"money no stack ({m1}, {m2}, {m3})", (m1, m2, m3) == (1.2, 1.3, 1.3))
got = []
_orig_loot = R.foe_loot
R.foe_loot = lambda run, kind, rng, mult=1.0: (got.append(mult), {"items": {}, "materials": {}, "treasures": [], "relics": [], "money": 100})[1]
b = battle((("joon", "SR"),), foes=("lost_spirit",))
mult0 = b["battle"]["money_mult"]; pocket0 = b["pocket"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
R.foe_loot = _orig_loot
check(f"joon kill ➔ loot money x1.3 ({got})", got == [mult0 * 1.3] and b["pocket"] == pocket0 + 100 and b["battle"] is None)

# 🧾 依神紫苑：嘲諷 + 敵人全體和自己不幸 (普攻、單體招打空)；雙子合奏 × 1.2；輔助的淨化會清掉她自己的不幸
b = battle((("shion", "SR"), ("marisa", "SR")), foes=("lost_spirit",) * 2)
tanky(b)
sh, ma, fs = b["party"][0], b["party"][1], b["battle"]["foes"]
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("shion taunt + bad luck foes & self", status.has(sh, "taunt") and all(abs(status.find(x, "bad_luck")["value"] - 0.25) < 1e-9 for x in fs + [sh])
      and not status.has(ma, "bad_luck") and status.find(fs[0], "bad_luck")["left"] == 2)
hp0 = sh["hp"]
d_miss = combat.deal(b, fs[0], sh, 1.0, Rng([0.2]), single=True)
d_hit = combat.deal(b, fs[0], sh, 1.0, Rng([0.3]), single=True)
check(f"bad luck: foe misses at 25% ({d_miss}, {d_hit})", d_miss == 0 and d_hit > 0 and any("打空了" in x for x in b["battle"]["log"]))
d_all = combat.deal(b, fs[0], sh, 1.0, Rng([0.0]))
check("bad luck: AoE still hits", d_all > 0)
check("shion herself misses too", combat.deal(b, sh, fs[1], 1.0, Rng([0.1]), single=True) == 0)
b = battle((("shion", "UR"), ("joon", "SR")), **BOSS)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
check("yorigami bad luck 35% x1.2 = 42%, boss too", abs(status.find(b["battle"]["foes"][0], "bad_luck")["value"] - 0.42) < 1e-9
      and abs(status.find(b["party"][0], "bad_luck")["value"] - 0.42) < 1e-9)
b = battle((("shion", "SR"), ("ringo", "R")), **BOSS)
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0")
had = status.has(b["party"][0], "bad_luck")
R.battle_action(b, "spell", Rng(), uid="p1")
check("support cleanse clears shion's own bad luck", had and not status.has(b["party"][0], "bad_luck")
      and status.has(b["battle"]["foes"][0], "bad_luck"))
b = battle((("shion", "SR"), ("mystia", "SSR")), **BOSS)   # 跟夜盲不同狀態 ➔ 打空機率相加
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0"); R.battle_action(b, "spell", Rng(), uid="p1")
check("bad luck + night blind add (25% + 30%)", abs(status.mod(b["battle"]["foes"][0], "miss_pct") - 0.55) < 1e-9)

print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

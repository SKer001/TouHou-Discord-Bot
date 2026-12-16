"""🌪️ TH17 鬼形獸 (+ TH17.5 饕餮尤魔) 8 位：角色檔、符卡、狀態、合奏、每位放一次符卡 (只檢查這一代)"""
import json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 th17 卡池還沒公開
from Utils.character_data import load_characters
from Database.ura import combat, data, rules, status, run as R
from Database.ura import describe as DS

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

class Rng(random.Random):
    """random() 照順序給 values (給完用 last)，uniform 固定 1 (傷害不浮動)"""
    def __init__(s, values=(), last=0.99, seed=1):
        super().__init__(seed); s.values = list(values); s.last = last
    def random(s): return s.values.pop(0) if s.values else s.last
    def uniform(s, a, b): return 1.0

# ---------------- 設計 (docs/dev/characters/th17.md「🎴 設計」) ----------------
DESIGN = {   # id: (名字, emoji, 職業, 階級, 稱號 低 / 中 / 高, 圖鑑稱號)
    "eika": ("戎瓔花", "🪨", "guide", ["R", "SR", "SSR"], ["河原的偶像水子", "苦中作樂的福神", "壘起石林的水子之靈"], "河原的偶像水子"),
    "urumi": ("牛崎潤美", "🐄", "scout", ["R", "SR", "SSR"], ["古代魚的攜子護衛", "多吃魚肉身體棒", "石之嬰兒的牛鬼"], "古代魚的攜子護衛"),
    "kutaka": ("庭渡久侘歌", "🐔", "guide", ["SR", "SSR", "UR"], ["地獄口岸的守護神", "治癒喉疾的神明", "瞭望試練的引路神"], "地獄口岸的守護神"),
    "yachie": ("吉弔八千慧", "🐊", "scout", ["SR", "SSR", "UR"], ["鬼傑組組長", "畜生界的幕後黑手", "奪人鬥志的吉弔"], "鬼傑組組長"),
    "mayumi": ("杖刀偶磨弓", "🏺", "guard", ["SR", "SSR", "UR"], ["埴輪兵長", "陶瓷的杖刀人", "不敗的無盡兵團"], "埴輪兵長"),
    "keiki": ("埴安神袿姬", "🎨", "sup", ["SSR", "UR", "LR"], ["孤立無援的造形神", "靈長園的工匠神", "偶像人馬造形術"], "孤立無援造就的造形神"),
    "saki": ("驪駒早鬼", "🐎", "atk", ["SSR", "UR", "LR"], ["勁牙組組長", "勁疾無雙的驪駒", "黑天馬流星彈"], "勁牙組組長"),
    "yuuma": ("饕餮尤魔", "🐏", "atk", ["SSR", "UR", "LR"], ["無敗的剛欲同盟長", "石油之海的饕餮", "吞噬一切的剛欲獸神"], "戰無不勝的剛欲同盟長"),
}
SPELL_NAME = {"eika": "石符「Stone Woods」", "urumi": "石符「Stone Baby」", "kutaka": "光符「瞭望的試練」",
              "yachie": "鬼符「搦手之畜生」", "mayumi": "埴輪「不敗的無盡兵團」", "keiki": "埴輪「偶像人馬造形術」",
              "saki": "勁疾技「Black Pegasus流星彈」", "yuuma": "剛欲「不應存在於此世的暴食」"}
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
VARIANTS = "汚撃倶彦徳黒絶呑郷戸闘霊竜亀鶏戦剣姫"   # 稱號資料寫繁體原字 (卡面才換異體字)
NEW_STATUSES = {"stone_baby", "lose_will", "haniwa_repair", "haniwa_guard", "gluttony"}
IDS = list(DESIGN)

# ---------------- 角色檔 ----------------
lc = load_characters()
chars = data.characters()
for cid, (name, emoji, cls, rar, titles, ptitle) in DESIGN.items():
    c = lc.get(cid)
    check(f"{cid} loaded (character_data)", c is not None)
    check(f"{cid} loaded (ura)", cid in chars)
    if not c or cid not in chars:
        continue
    check(f"{cid} file in TH17", os.path.exists(os.path.join(ROOT, "Characters", "TH17", f"{cid}.json")))
    check(f"{cid} name / emoji / category", c["name"] == name and c["emoji"] == emoji and c["category"] == "th17")
    check(f"{cid} class {c['ura_class']}", c["ura_class"] == cls and chars[cid]["class"] == cls)
    check(f"{cid} rarities", c["gacha"]["rarities"] == rar and c["gacha"]["enabled"] is True)
    check(f"{cid} titles", [c["gacha"]["titles"][r] for r in rar] == titles and len(set(titles)) == 3)
    check(f"{cid} titles <= 9 chars", all(len(t) <= 9 for t in titles))
    check(f"{cid} no variant glyphs", not any(ch in VARIANTS for t in titles + [c["profile"]["title"]] for ch in t))
    check(f"{cid} profile", c["profile"]["title"] == ptitle and all(c["profile"].get(k) for k in ("species", "ability", "description")))
    u = c["gacha"]["uuid"]
    parts = u.split("-")
    check(f"{cid} uuid {u}", len(parts) == 4 and parts[0] == "th17" and [len(p) for p in parts[1:]] == [8, 4, 4]
          and all(ch in "0123456789abcdef" for p in parts[1:] for ch in p))
    base = c["base_stats"]
    check(f"{cid} base ±10% {base}", all(abs(base[k] / CLASS_BASE[cls][i] - 1) <= 0.1 + 1e-9 for i, k in enumerate(("hp", "atk", "def"))))
    sp = c["special_powers"]
    check(f"{cid} SP id / name", sp["id"] == f"{cid}_SP" and sp["name"] == SPELL_NAME[cid])
    check(f"{cid} SP levels = rarities", list(sp["levels"]) == rar)
    spell = data.spells().get(cid)
    for i, r in enumerate(rar):
        lv = sp["levels"][r]
        pre = ("Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・")[i]
        check(f"{cid} {r} level", lv["id"] == f"{cid}_SP_{('I', 'II', 'III')[i]}" and lv["name"] == pre + SPELL_NAME[cid]
              and spell and lv["type"] == spell["kind"] and lv["spent"] == spell["b"] and lv["cooldown"] == spell["cd"])
        txt = DS.spell_text(cid, i)
        check(f"{cid} {r} desc = spell_text", txt and lv["desc"] == txt and "$" not in txt and "{v}" not in txt)
uuids = [c["gacha"]["uuid"] for c in lc.values()]
check("uuid unique", len(uuids) == len(set(uuids)))
check("th17 count 8, classes", sorted(chars[c]["class"] for c in IDS if c in chars)
      == sorted(["atk"] * 2 + ["guard"] + ["sup"] + ["scout"] * 2 + ["guide"] * 2))
check("emoji unique", len({lc[c]["emoji"] for c in IDS if c in lc}) == 8)

# ---------------- 符卡 / 狀態檔 ----------------
with open(os.path.join(data.DATA_DIR, "spells", "th17.json"), encoding="utf-8") as f:
    own_sp = {k for k in json.load(f) if not k.startswith("_")}
with open(os.path.join(data.DATA_DIR, "statuses", "th17.json"), encoding="utf-8") as f:
    own_st = json.load(f)
check("spells/th17.json = 8 ids", own_sp == set(IDS))
check("statuses/th17.json = new statuses", {k for k in own_st if not k.startswith("_")} == NEW_STATUSES)
check("new statuses have phrase", all(own_st[s].get("phrase") for s in NEW_STATUSES))
SP = data.spells()
ST = data.statuses()
for cid in IDS:
    s = SP.get(cid)
    check(f"{cid} spell exists", s is not None)
    if not s:
        continue
    check(f"{cid} spell fields", all(k in s for k in ("kind", "b", "cd", "target", "tiers", "effects", "desc")) and len(s["tiers"]) == 3)
    check(f"{cid} statuses exist", all(e.get("status") is None or e["status"] in ST for e in s["effects"]))
    check(f"{cid} spell_text all tiers", all(DS.spell_text(cid, i) for i in range(3)) and DS.spell_text(cid))
# 數字照設計 (回合數 / 關數不放大 ➔ 寫死)
check("eika numbers", SP["eika"]["b"] == 8 and SP["eika"]["cd"] == 5 and [(t["s"], t["v"]) for t in SP["eika"]["tiers"]] == [(30, 0.2), (40, 0.25), (50, 0.3)])
check("urumi numbers", SP["urumi"]["b"] == 10 and SP["urumi"]["cd"] == 5 and [t["t"] for t in SP["urumi"]["tiers"]] == [[1, 1], [1, 2], [2, 2]])
check("kutaka numbers", SP["kutaka"]["b"] == 8 and SP["kutaka"]["cd"] == 6 and SP["kutaka"].get("outside") is True
      and [(t["s"], t["n"]) for t in SP["kutaka"]["tiers"]] == [(20, 2), (30, 3), (40, 4)])
check("yachie numbers", SP["yachie"]["b"] == 8 and SP["yachie"]["cd"] == 4 and [t["v"] for t in SP["yachie"]["tiers"]] == [0.35, 0.4, 0.45]
      and SP["yachie"]["effects"][0]["turns"] == 3)
check("mayumi numbers", SP["mayumi"]["b"] == 8 and SP["mayumi"]["cd"] == 4 and [t["r"] for t in SP["mayumi"]["tiers"]] == [0.2, 0.25, 0.3]
      and SP["mayumi"]["effects"][0]["turns"] == 2)
check("keiki numbers", SP["keiki"]["b"] == 8 and SP["keiki"]["cd"] == 4 and [t["v"] for t in SP["keiki"]["tiers"]] == [0.2, 0.25, 0.3]
      and SP["keiki"]["effects"][0]["turns"] == 3 and ST["haniwa_guard"]["on"]["round_end"][0]["mult"] == 0.3
      and "use" not in ST["haniwa_guard"]["on"]["round_end"][0])
check("saki numbers", SP["saki"]["b"] == 12 and SP["saki"]["cd"] == 4
      and [(t["m"], t["a"]) for t in SP["saki"]["tiers"]] == [(2.0, 0.5), (2.4, 0.6), (2.8, 0.7)])
check("yuuma numbers", SP["yuuma"]["b"] == 15 and SP["yuuma"]["cd"] == 5 and SP["yuuma"]["effects"][0]["turns"] == 3
      and [(t["l"], t["m"]) for t in SP["yuuma"]["tiers"]] == [(0.2, 1.1), (0.25, 1.4), (0.3, 1.7)])
# 合奏
check("ensemble haniwa", rules.ENSEMBLES.get("haniwa", {}).get("members") == ("keiki", "mayumi") and rules.ENSEMBLES["haniwa"]["mult"] == 1.2)
check("ensemble beast_realm", rules.ENSEMBLES.get("beast_realm", {}).get("members") == ("yachie", "saki", "yuuma")
      and rules.ENSEMBLES["beast_realm"]["mult"] == 1.2)
for key, members in (("haniwa", ("keiki", "mayumi")), ("beast_realm", ("yachie", "saki", "yuuma"))):
    check(f"{key} spells tagged", all(SP[c].get("ensemble") == key for c in members))
    check(f"{key} text", all(rules.ENSEMBLES[key]["name"] in DS.spell_text(c) for c in members))
check("no ensemble on others", all(not SP[c].get("ensemble") for c in ("eika", "urumi", "kutaka")))
check("desc texts", "BOSS 無效" in DS.spell_text("urumi") and "提燈〔SR 2・SSR 3・UR 4〕關" in DS.spell_text("kutaka")
      and "護盾" in DS.spell_text("eika") and "傷害倍率" in DS.spell_text("saki") and "暴食、傷害倍率" in DS.spell_text("yuuma")
      and "那位隊友自己的 ATK × 0.3" in DS.spell_text("keiki") and "埴輪修復" in DS.spell_text("mayumi"))

# ---------------- 戰鬥 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def new(team, bag=None, seed="s1"):
    return R.new_run(seed, [card(c, r, i=i) for i, (c, r) in enumerate(team)], bag or {}, 0, random.Random(5))
def battle(team, foes=("lost_spirit",), kind="normal", floor=1, bag=None):
    r = new(team, bag)
    r["floor"] = floor
    combat.start(r, kind, list(foes), Rng())
    return r
def solo_turn(b):   # 這回合可以多動幾次 (放完符卡不會馬上進敵方回合)
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def cast(b, uid, target=None):
    return R.battle_action(b, "spell", Rng(), uid=uid, target=target)
def hit(att, f, mult):   # 不浮動時一下的傷害 (跟 combat.deal 同一條公式)
    atk = combat.eff_atk(att) * mult * status.final_mult(f, "incoming_atk_mult")
    d = atk * (1 - rules.dmg_reduction(combat.eff_def(f))) * (1 + status.mod(f, "dmg_taken_pct")) * (1 - status.mod(f, "block_pct"))
    return max(1, rules.round_half(d))

# 每位都放一次 (不出錯)
for cid in IDS:
    for i, r in enumerate(DESIGN[cid][3]):
        b = battle(team=((cid, r), ("marisa", "SR")), foes=("ura_mokou", "lost_spirit"), kind="boss", floor=10)
        solo_turn(b)
        tgt = "e1" if SP[cid]["target"] == "enemy_one" else None
        why = cast(b, "p0", tgt)
        check(f"{cid} {r} casts ({why})", why is None and b["party"][0]["cd"] > 0 and 50 - SP[cid]["b"] <= b["b"] <= 50 - SP[cid]["b"] + 2)

# 🪨 戎瓔花：常識度 + 全隊護盾 (現有的 shield，跟夢子同一個)
b = battle(team=(("eika", "SR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
b["sanity"] = 500
solo_turn(b); cast(b, "p0")
check("eika sanity +40", b["sanity"] == 540)
check("eika shield 25% on all", all(abs(status.find(m, "shield")["value"] - 0.25) < 1e-9 for m in b["party"]))
ma, boss = b["party"][1], b["battle"]["foes"][0]
want = hit(boss, ma, 1.0); d = combat.deal(b, boss, ma, 1.0, Rng())
check(f"eika shield blocks 25% once ({d} vs {want})", d == want and not status.has(ma, "shield") and want < hit(boss, ma, 1.0))
# 🐄 牛崎潤美：石之嬰兒 (跳過行動、被打不會醒、BOSS 無效)
b = battle(team=(("urumi", "SSR"), ("marisa", "SR")), foes=("mad_rabbit",), kind="elite", floor=1)
el = b["battle"]["foes"][0]
solo_turn(b); cast(b, "p0", "e0")
check("urumi stone baby 2 turns", status.find(el, "stone_baby")["left"] == 2)
combat.deal(b, b["party"][1], el, 0.01, Rng())
check("stone baby: hit doesn't wake", status.has(el, "stone_baby") and el["alive"])
hp_party = [m["hp"] for m in b["party"]]
combat.enemy_phase(b, Rng())
check("stone baby: foe skips", any("動不了" in x for x in b["battle"]["log"]) and [m["hp"] for m in b["party"]] == hp_party)
b = battle(team=(("urumi", "SSR"),), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); cast(b, "p0", "e0")
check("stone baby: boss immune", not status.has(b["battle"]["foes"][0], "stone_baby"))
b = battle(team=(("urumi", "SR"),), foes=("mad_rabbit",), kind="elite")
solo_turn(b); R.battle_action(b, "spell", Rng(), uid="p0", target="e0")
check("urumi SR 1 or 2 turns", status.find(b["battle"]["foes"][0], "stone_baby")["left"] in (1, 2))
# 🐔 庭渡久侘歌：常識度 + 提燈 (斥候效果)；選門時也能放
r = new(team=(("kutaka", "SSR"),))
r["sanity"], r["b"] = 500, 50
check("kutaka no scout before", not combat.has_scout(r))
check("kutaka outside cast", R.cast_outside(r, "p0", Rng()) is None and r["sanity"] == 530
      and status.find(r["team"], "lantern")["left"] == 3 and r["party"][0]["cd"] > 0 and r["b"] == 42)
check("lantern = scout effect", combat.has_scout(r) and not combat.scout_alive(r))
b = battle(team=(("kutaka", "UR"),), foes=("lost_spirit",))
solo_turn(b); cast(b, "p0")
check("kutaka in battle lantern 4", status.find(b["team"], "lantern")["left"] == 4)
# 🐊 吉弔八千慧：失去鬥志 (ATK −)；跟全體的弱化・ATK 相加
b = battle(team=(("yachie", "UR"), ("rumia", "SSR")), foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
solo_turn(b); cast(b, "p0", "e0")
check("yachie lose_will 45% 3 turns", abs(status.find(boss, "lose_will")["value"] - 0.45) < 1e-9 and status.find(boss, "lose_will")["left"] == 3)
cast(b, "p1")
check("lose_will + debuff_atk add up", abs(status.stat_mult(boss, "atk_pct") - (1 - 0.45 - 0.3)) < 1e-9)
# 🏺 杖刀偶磨弓：嘲諷 + 埴輪修復 (倒下時復活一次，嘲諷還在)
b = battle(team=(("mayumi", "SSR"), ("marisa", "SR")), foes=("ura_mokou",), kind="boss", floor=10)
mo, boss = b["party"][0], b["battle"]["foes"][0]
solo_turn(b); cast(b, "p0")
check("mayumi taunt + repair 25%", status.has(mo, "taunt") and abs(status.find(mo, "haniwa_repair")["value"] - 0.25) < 1e-9)
mo["hp"] = 1; combat.deal(b, boss, mo, 50.0, Rng())
check("mayumi revives 25%, taunt kept", mo["alive"] and mo["hp"] == rules.round_half(combat.max_hp(mo) * 0.25)
      and status.has(mo, "taunt") and not status.has(mo, "haniwa_repair") and any("埴輪修復" in x for x in b["battle"]["log"]))
solo_turn(b); cast(b, "p0")
check("repair once per battle", not status.has(mo, "haniwa_repair") and any("已經被救過" in x for x in b["battle"]["log"]))
mo["hp"] = 1; combat.deal(b, boss, mo, 50.0, Rng())
check("second down stays down", not mo["alive"])
# 🎨 埴安神袿姬：全隊 DEF + 埴輪護衛 (每位隊友回合結束用自己的 ATK × 0.3 打一隻)
b = battle(team=(("keiki", "SSR"), ("saki", "SSR")), foes=("ura_mokou",), kind="boss", floor=10)
ke, sa, boss = b["party"][0], b["party"][1], b["battle"]["foes"][0]
solo_turn(b); cast(b, "p0")
check("keiki guard def +20% all", all(abs(status.find(m, "haniwa_guard")["value"] - 0.2) < 1e-9 for m in b["party"])
      and abs(status.stat_mult(sa, "def_pct") - 1.2) < 1e-9 and status.find(sa, "haniwa_guard")["left"] == 3)
for m in (ke, sa):
    hp0, want = boss["hp"], hit(m, boss, 0.3)
    combat._trigger(b, m, "round_end", Rng())
    check(f"haniwa uses {m['cid']}'s own ATK ({hp0 - boss['hp']} vs {want})", hp0 - boss["hp"] == want)
# 🐎 驪駒早鬼：單體 + 全體，主目標兩段都吃
b = battle(team=(("saki", "UR"),), foes=("ura_mokou", "bamboo_wraith"), kind="boss", floor=10)
sa, boss, other = b["party"][0], b["battle"]["foes"][0], b["battle"]["foes"][1]
want_boss, want_other = hit(sa, boss, 2.4) + hit(sa, boss, 0.6), hit(sa, other, 0.6)
h0, h1 = boss["hp"], other["hp"]
solo_turn(b); cast(b, "p0", "e0")
check(f"saki main target both ({h0 - boss['hp']} vs {want_boss})", h0 - boss["hp"] == want_boss)
check(f"saki others only rush ({h1 - other['hp']} vs {want_other})", h1 - other["hp"] == want_other or not other["alive"])
b = battle(team=(("saki", "LR"),), foes=("lost_spirit", "lost_spirit"))
solo_turn(b); cast(b, "p0", "e0")
check("saki: first hit kills, no error", not b["battle"]["foes"][0]["alive"])
# 🐏 饕餮尤魔：先暴食 (吸血)，再全體 ➔ 全體招每一下都回血
b = battle(team=(("yuuma", "LR"),), foes=("ura_mokou", "bamboo_wraith"), kind="boss", floor=10)
yu, foes = b["party"][0], b["battle"]["foes"]
yu["hp"] = 10
wants = [hit(yu, f, 1.7) for f in foes]
solo_turn(b); cast(b, "p0")
heal = sum(max(1, rules.round_half(w * 0.3)) for w in wants)
check(f"yuuma gluttony 30% 3 turns", abs(status.find(yu, "gluttony")["value"] - 0.3) < 1e-9 and status.find(yu, "gluttony")["left"] == 3)
check(f"yuuma aoe lifesteal ({yu['hp']} vs {min(combat.max_hp(yu), 10 + heal)})", yu["hp"] == min(combat.max_hp(yu), 10 + heal))
hp0 = yu["hp"]; d = combat.deal(b, yu, foes[0], 1.0, Rng(), single=True)
check("gluttony: normal attack also heals", yu["hp"] == min(combat.max_hp(yu), hp0 + max(1, rules.round_half(d * 0.3))))
combat.finish(b)
check("gluttony ends with battle", not status.has(yu, "gluttony"))

# ---------------- 合奏 ----------------
# 🏺 埴輪兵團 (袿姬 + 磨弓)：兩人的 $ 數字 × 1.2；埴輪打的 × 0.3 不放大
b = battle(team=(("keiki", "SSR"), ("mayumi", "SSR")), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); cast(b, "p1"); cast(b, "p0")
check("haniwa ensemble: repair 30%", abs(status.find(b["party"][1], "haniwa_repair")["value"] - 0.3) < 1e-9)
check("haniwa ensemble: guard 24%", abs(status.find(b["party"][1], "haniwa_guard")["value"] - 0.24) < 1e-9
      and any("埴輪兵團" in x for x in b["battle"]["log"]))
boss = b["battle"]["foes"][0]; hp0, want = boss["hp"], hit(b["party"][0], boss, 0.3)
combat._trigger(b, b["party"][0], "round_end", Rng())
check("haniwa auto attack x0.3 not scaled", hp0 - boss["hp"] == want)
b = battle(team=(("keiki", "SSR"), ("mayumi", "SSR")), foes=("ura_mokou",), kind="boss", floor=10)
b["party"][0]["alive"] = False
solo_turn(b); cast(b, "p1")
check("haniwa: dead member ➔ no ensemble", abs(status.find(b["party"][1], "haniwa_repair")["value"] - 0.25) < 1e-9)
# 🔱 畜生界三巨頭 (八千慧 + 早鬼 + 尤魔)：三人的 $ 數字 × 1.2，傷害倍率也放大
BEAST = (("yachie", "UR"), ("saki", "LR"), ("yuuma", "LR"))
b = battle(team=BEAST, foes=("ura_mokou",), kind="boss", floor=10)
boss = b["battle"]["foes"][0]
solo_turn(b); cast(b, "p0", "e0")
check("beast realm: lose_will 54%", abs(status.find(boss, "lose_will")["value"] - 0.54) < 1e-9 and status.find(boss, "lose_will")["left"] == 3
      and any("畜生界三巨頭" in x for x in b["battle"]["log"]))
status.remove(boss, "lose_will")
sa = b["party"][1]
want = hit(sa, boss, 2.8 * 1.2) + hit(sa, boss, 0.7 * 1.2); h0 = boss["hp"]
solo_turn(b); cast(b, "p1", "e0")
check(f"beast realm: saki x1.2 ({h0 - boss['hp']} vs {want})", h0 - boss["hp"] == want)
solo_turn(b); cast(b, "p2")
check("beast realm: gluttony 36%, turns 3", abs(status.find(b["party"][2], "gluttony")["value"] - 0.36) < 1e-9
      and status.find(b["party"][2], "gluttony")["left"] == 3)
b = battle(team=(("saki", "LR"), ("yuuma", "LR")), foes=("ura_mokou",), kind="boss", floor=10)
solo_turn(b); cast(b, "p1")
check("beast realm needs all three", abs(status.find(b["party"][1], "gluttony")["value"] - 0.3) < 1e-9)

print(f"passed {ok}, failed {fail}")
if fail:
    sys.exit(1)

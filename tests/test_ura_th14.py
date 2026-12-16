"""🏯 TH14 輝針城 + TH14.5 深秘錄 (10 位，2026-12-10 統整設計)：角色檔、符卡、新狀態、合奏、引擎實際放一次 (只檢查這一代)"""
import os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 th14 卡池還沒公開
from Utils.character_data import load_characters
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

ORDER = ["N", "R", "SR", "SSR", "UR", "LR"]
# id: (職業, 最低階, 卡牌稱號 低 / 中 / 高, 符卡名)
TH14 = {
    "wakasagihime": ("guard", "R", ("棲息於淡水的人魚", "需保護的漁業資源", "掀起逆鱗驚濤的人魚"), "鱗符「逆鱗的大驚濤」"),
    "sekibanki": ("scout", "R", ("轆轤首的怪奇", "柳樹下的杜拉罕", "九頭齊發的飛頭蠻"), "飛頭「Ninth Head」"),
    "kagerou": ("atk", "SR", ("竹林的狼人", "外界絕跡的日本狼", "高速猛撲的滿月天狼"), "天狼「High-Speed Pounce」"),
    "benben": ("sup", "SR", ("古舊琵琶的付喪神", "女子二樂坊的姐姐", "祇園精舍的琵琶女"), "平曲「祇園精舍的鐘聲」"),
    "yatsuhashi": ("scout", "SR", ("古舊的琴的付喪神", "女子二樂坊的妹妹", "諸行無常的琴女"), "琴符「諸行無常的琴聲」"),
    "seija": ("guide", "SR", ("逆襲的天邪鬼", "下克上的起義軍", "天下翻覆的叛逆者"), "逆符「天下翻覆」"),
    "shinmyoumaru": ("sup", "SSR", ("小人的末裔", "輝光之針的利立浦特", "揮舞萬寶槌的城主"), "小槌「你給我變大吧」"),
    "raiko": ("atk", "SSR", ("夢幻的打擊樂手", "堀茲姆利巴樂團隊長", "敲響原初節拍的鼓手"), "「Pristine beat」"),
    "sumireko": ("guide", "SSR", ("秘封俱樂部初代會長", "奢侈文弱的女高中生", "現世的神秘主義者"), "念力「Telekinesis 電波塔」"),
    "kasen": ("guard", "SR", ("聆聽願望的仙人", "獨臂有角的仙人", "使役幻獸的茨華仙"), "「猿之手啊！捏碎敵人！」"),
}
CLASS_BASE = {"atk": (80, 30, 8), "guard": (140, 15, 20), "sup": (100, 18, 12), "scout": (90, 22, 10), "guide": (100, 18, 12)}
VARIANTS = set("汚撃倶彦徳黒絶呑郷戸妬葱剥莱")   # 卡面字型的異體字：資料一律寫繁體原字 (卡面合成時才換)
NEW_STATUSES = ("scale_wave", "bell_toll", "impermanence", "mallet_grow", "drum_beat")
# 符卡數字照設計 (docs/dev/characters/th14.md「🎴 設計」)：(kind, B, 冷卻, target, tiers, 合奏)
SPELLS = {
    "wakasagihime": ("shield", 8, 4, "self", [{"v": 0.3}, {"v": 0.35}, {"v": 0.4}], "grassroots"),
    "sekibanki": ("damage", 8, 4, "none", [{"h": [5, 5]}, {"h": [7, 7]}, {"h": [9, 9]}], None),
    "kagerou": ("damage", 10, 4, "enemy_one", [{"m": 2.3, "a": 0.1}, {"m": 2.8, "a": 0.15}, {"m": 3.3, "a": 0.2}], "grassroots"),
    "benben": ("heal", 8, 5, "self", [{"h": 0.13}, {"h": 0.14}, {"h": 0.15}], "tsukumo"),   # 使用者 2026-12-16：〔12・14・16%〕➔〔13・14・15%〕
    "yatsuhashi": ("debuff", 8, 4, "enemy_all", [{"m": 0.5, "v": 0.1}, {"m": 0.6, "v": 0.15}, {"m": 0.7, "v": 0.2}], "tsukumo"),
    "seija": ("control", 8, 5, "enemy_one", [{"s": 30}, {"s": 40}, {"s": 50}], "gekokujou"),
    "shinmyoumaru": ("buff", 8, 4, "ally_one", [{"v": 0.4}, {"v": 0.5}, {"v": 0.6}], "gekokujou"),
    "raiko": ("damage", 15, 5, "enemy_all", [{"m": 1.2}, {"m": 1.5}, {"m": 1.8}], None),
    "sumireko": ("damage", 12, 5, "enemy_one", [{"m": 2.5, "s": 40}, {"m": 3.0, "s": 60}, {"m": 3.5, "s": 80}], None),
    "kasen": ("shield", 8, 4, "enemy_one", [{"m": 1.5, "a": 0.2}, {"m": 1.8, "a": 0.25}, {"m": 2.1, "a": 0.3}], None),
}
ENSEMBLES = {"grassroots": ("wakasagihime", "kagerou"), "tsukumo": ("benben", "yatsuhashi"), "gekokujou": ("seija", "shinmyoumaru")}

# ---------------- 角色檔 ----------------
raw = load_characters()
chars = data.characters()
spells = data.spells()
for cid, (cls, low, titles, spname) in TH14.items():
    c = raw.get(cid)
    check(f"{cid}: load_characters", c is not None)
    check(f"{cid}: data.characters", cid in chars)
    if not c or cid not in chars:
        continue
    rar = ORDER[ORDER.index(low):ORDER.index(low) + 3]
    check(f"{cid}: file Characters/TH14", os.path.isfile(os.path.join(ROOT, "Characters", "TH14", f"{cid}.json")))
    check(f"{cid}: category th14", c["category"] == "th14")
    check(f"{cid}: class {cls}", c["ura_class"] == cls and chars[cid]["class"] == cls)
    check(f"{cid}: rarities {rar}", c["gacha"]["rarities"] == rar and chars[cid]["rarities"] == rar)
    check(f"{cid}: gacha enabled", c["gacha"]["enabled"] is True)
    u = c["gacha"]["uuid"].split("-")
    check(f"{cid}: uuid format {c['gacha']['uuid']}", u[0] == "th14" and [len(x) for x in u[1:]] == [8, 4, 4]
          and all(ch in "0123456789abcdef" for x in u[1:] for ch in x))
    check(f"{cid}: titles", c["gacha"]["titles"] == dict(zip(rar, titles)))
    check(f"{cid}: profile title = 最低階稱號", c["profile"]["title"] == titles[0])
    for t in list(titles) + [c["name"], c["profile"]["title"]]:
        check(f"{cid}: '{t}' 沒有異體字", not (set(t) & VARIANTS))
    check(f"{cid}: titles ≤ 9", all(len(t) <= 9 for t in titles))
    check(f"{cid}: profile fields", all(c["profile"].get(k) for k in ("title", "species", "ability", "description")))
    base = c["base_stats"]
    check(f"{cid}: base ±10% {base}", all(abs(base[k] / CLASS_BASE[cls][i] - 1) <= 0.1 + 1e-9 for i, k in enumerate(("hp", "atk", "def"))))
    sp = c["special_powers"]
    check(f"{cid}: SP id / name", sp["id"] == f"{cid}_SP" and sp["name"] == spname and chars[cid]["spell_name"] == spname)
    check(f"{cid}: SP levels = rarities", list(sp["levels"]) == rar)
    s = spells.get(cid, {})
    for k, r in enumerate(rar):
        lv = sp["levels"][r]
        check(f"{cid} {r}: level id / name", lv["id"] == f"{cid}_SP_{'I' * (k + 1) if k < 2 else 'III'}"
              and lv["name"] == ("Easy・初陣・", "Lunatic・瘋狂・", "Phantasm・幻象・")[k] + spname)
        check(f"{cid} {r}: type / spent / cooldown", (lv["type"], lv["spent"], lv["cooldown"]) == (s.get("kind"), s.get("b"), s.get("cd")))
        txt = describe.spell_text(cid, k)
        check(f"{cid} {r}: desc = spell_text", lv["desc"] == txt and txt and "$" not in txt)
    check(f"{cid}: 3-tier text", "〔" in describe.spell_text(cid) or s.get("tiers", [{}])[0] == s.get("tiers", [{}])[-1])
# 稱號、uuid、emoji 跟別的角色不重複
others = {k: v for k, v in raw.items() if k not in TH14}
other_titles = {t for v in others.values() for t in v["gacha"].get("titles", {}).values()}
check("titles not used by other characters", not ({t for v in TH14.values() for t in v[2]} & other_titles))
check("uuids unique", len({v["gacha"]["uuid"] for v in raw.values()}) == len(raw))
check("emojis not used by other characters", not ({raw[c]["emoji"] for c in TH14 if c in raw} & {v["emoji"] for v in others.values()}))
check("th14 classes 2/2/2/2/2", sorted(TH14[c][0] for c in TH14) == sorted(["atk", "guard", "sup", "scout", "guide"] * 2))
check("th14 LR 3", sum(TH14[c][1] == "SSR" for c in TH14) == 3)

# ---------------- 符卡 / 狀態 ----------------
sts = data.statuses()
for cid, (kind, b, cd, target, tiers, ens) in SPELLS.items():
    s = spells.get(cid)
    check(f"{cid}: spell exists", s is not None)
    if not s:
        continue
    check(f"{cid}: kind / b / cd / target", (s["kind"], s["b"], s["cd"], s["target"]) == (kind, b, cd, target))
    check(f"{cid}: tiers {s['tiers']}", s["tiers"] == tiers)
    check(f"{cid}: ensemble {ens}", s.get("ensemble") == ens)
    check(f"{cid}: statuses exist", all(e.get("status") is None or e["status"] in sts for e in s["effects"]))
    check(f"{cid}: fixed numbers are literals", all(not (isinstance(e.get(k), str)) for e in s["effects"]
                                                   for k in ("turns", "chance", "boss_chance")))
    check(f"{cid}: desc", bool(s.get("desc")))
for sid in NEW_STATUSES:
    st = sts.get(sid)
    check(f"status {sid} exists", st is not None)
    if st:
        check(f"status {sid}: phrase / desc / rounds", st.get("phrase") and st.get("desc") and st["duration"] == "rounds")
check("scale_wave", sts["scale_wave"]["good"] and sts["scale_wave"]["mods"] == {"dodge_pct": "value"} and sts["scale_wave"]["default"] == 2)
check("bell_toll", sts["bell_toll"]["good"] and sts["bell_toll"]["on"]["round_end"] == [{"do": "heal_lowest_pct", "value": "value"}])
check("impermanence", not sts["impermanence"]["good"] and sts["impermanence"]["mods"] == {"dmg_taken_pct": "value"}
      and "cleanse" in sts["impermanence"]["flags"])
check("mallet_grow", sts["mallet_grow"]["good"] and sts["mallet_grow"]["group"] == "spell"
      and sts["mallet_grow"]["mods"] == {"atk_pct": "value", "def_pct": "value"})
check("drum_beat", sts["drum_beat"]["good"] and sts["drum_beat"]["group"] == "spell" and sts["drum_beat"]["mods"] == {"atk_pct": 0.1})
check("seija chance fixed 1 / boss 0.5", [(e.get("chance"), e.get("boss_chance"), e.get("turns")) for e in spells["seija"]["effects"]
                                         if e["do"] == "apply"] == [(1, 0.5, 1)])
check("sekibanki multi_hit $h, mult 0.35", spells["sekibanki"]["effects"] == [{"do": "multi_hit", "mult": 0.35, "hits": "$h"}])
check("raiko drum_beat 3 rounds", {"do": "apply", "status": "drum_beat", "to": "allies", "turns": 3} in spells["raiko"]["effects"])
# 合奏
for key, members in ENSEMBLES.items():
    e = rules.ENSEMBLES.get(key)
    check(f"ensemble {key} members", e is not None and tuple(e["members"]) == members and e["mult"] == 1.2)
    check(f"ensemble {key}: both spells use it", all(spells[m].get("ensemble") == key for m in members))
    for m in members:
        check(f"ensemble {key} text on {m}", all(rules.ENSEMBLES[key]["name"] in describe.spell_text(m, k) for k in range(3)))
# 說明文字的新寫法
check("sekibanki text 5/7/9 hits", [f"連打 {n} 下" in describe.spell_text("sekibanki", k) for k, n in enumerate((5, 7, 9))] == [True] * 3
      and "〔R 5・SR 7・SSR 9〕" in describe.spell_text("sekibanki"))
check("shinmyoumaru text 一位隊友", describe.spell_text("shinmyoumaru", 0).startswith("一位隊友 🔨 變大 3 回合（ATK、DEF 各 +40%）"))
check("benben phrase", "血最少 (HP 比例) 的隊友回最大 HP 的 15%" in describe.spell_text("benben", 2))
check("yatsuhashi phrase", "受到的傷害 +20%" in describe.spell_text("yatsuhashi", 2))
check("wakasagihime phrase", "閃避 +40%" in describe.spell_text("wakasagihime", 2))
check("raiko phrase", "全隊 🥁 鼓動 3 回合（ATK +10%）" in describe.spell_text("raiko", 0))
check("seija boss half", "BOSS 機率減半" in describe.spell_text("seija", 0))

# ---------------- 引擎：每位都實際放一次 ----------------
def card(cid, r, c=0.65, i=0): return ({"instance_id": f"c{i}", "character_key": cid, "rarity": r, "completeness": c}, chars[cid])
def battle(team, foes=("lost_spirit", "lost_spirit"), kind="normal", floor=1):
    r = R.new_run("th14", [card(c, rr, i=i) for i, (c, rr) in enumerate(team)], {}, 0, random.Random(5))
    r["floor"] = floor
    combat.start(r, kind, list(foes), Rng())
    return r
def solo_turn(b):   # 這回合可以多動幾次，放符卡後不會馬上進敵方回合 (測狀態用)
    b["battle"]["acted"], b["battle"]["actions_left"] = [], 9
    for m in b["party"]:
        m["cd"] = 0
    b["b"] = 50
def boss(team):
    b = battle(team, foes=("ura_mokou",), kind="boss", floor=10)
    b["battle"]["foes"][0]["skills"] = []
    return b
def cast(b, uid="p0", target=None, rng=None):
    solo_turn(b)
    return R.battle_action(b, "spell", rng or Rng(), uid=uid, target=target)
def val(u, sid):
    s = status.find(u, sid)
    return s and s.get("value")
def hit(b, attacker, target, mult=1.0):
    """attacker 打 target 一下 (傷害浮動固定)，回傳實際扣的血"""
    hp0 = target["hp"]
    combat.deal(b, attacker, target, mult, Rng())
    return hp0 - target["hp"]

# 🧜‍♀️ 若鷺姬：嘲諷 + 鱗之波 (閃避)；單體攻擊閃得掉、全體招必中；草根妖怪網路 × 1.2
b = battle((("wakasagihime", "R"),), foes=("lost_spirit",))
wa = b["party"][0]
check("wakasagihime cast", cast(b) is None and status.has(wa, "taunt") and abs(val(wa, "scale_wave") - 0.3) < 1e-9)
foe = b["battle"]["foes"][0]; foe["skills"] = []
hp0 = wa["hp"]; combat._foe_act(b, foe, Rng([0.29]))
check("scale_wave dodges a single attack", wa["hp"] == hp0 and any("閃開了" in x for x in b["battle"]["log"]))
combat._foe_act(b, foe, Rng([0.31]))
check("scale_wave 30%: 0.31 hits", wa["hp"] < hp0)
hp1 = wa["hp"]; combat.deal(b, foe, wa, 1.0, Rng([0.0]))
check("scale_wave: aoe always hits", wa["hp"] < hp1)
b = battle((("wakasagihime", "SSR"), ("kagerou", "SR")))
check("grassroots: dodge 0.4 × 1.2", cast(b) is None and abs(val(b["party"][0], "scale_wave") - 0.48) < 1e-9)
b = battle((("wakasagihime", "SSR"), ("kagerou", "SR")))
b["party"][1]["alive"] = False
check("grassroots off when kagerou is down", cast(b) is None and abs(val(b["party"][0], "scale_wave") - 0.4) < 1e-9)
status.apply(b["party"][0], "gale")
check("scale_wave + gale add up", abs(status.mod(b["party"][0], "dodge_pct") - 0.7) < 1e-9)

# 🧣 赤蠻奇：〔5・7・9〕下，每下 ATK × 0.35；只有一隻敵人時每下都打牠
for k, (r, n) in enumerate((("R", 5), ("SR", 7), ("SSR", 9))):
    b = boss((("sekibanki", r),))
    se, foe = b["party"][0], b["battle"]["foes"][0]
    per = max(1, rules.round_half(combat.eff_atk(se) * 0.35 * (1 - rules.dmg_reduction(combat.eff_def(foe)))))
    hp0 = foe["hp"]
    check(f"sekibanki {r} cast", cast(b) is None)
    check(f"sekibanki {r}: {n} hits", any(f"打了 {n} 下" in x for x in b["battle"]["log"]) and hp0 - foe["hp"] == per * n)

# 🐾 今泉影狼：打一隻 + 敵人全體弱化・ATK 2 回合；草根妖怪網路：倍率、弱化都 × 1.2
b = battle((("kagerou", "SSR"),), foes=("ura_mokou", "lost_spirit"), kind="boss", floor=10)
ka, f0, f1 = b["party"][0], *b["battle"]["foes"]
exp = max(1, rules.round_half(combat.eff_atk(ka) * 2.8 * (1 - rules.dmg_reduction(combat.eff_def(f0)))))
hp0 = f0["hp"]
check("kagerou cast", cast(b, target="e0") is None and hp0 - f0["hp"] == exp)
check("kagerou: all enemies debuff_atk 0.15 / 2 rounds", all(abs(val(f, "debuff_atk") - 0.15) < 1e-9 and status.find(f, "debuff_atk")["left"] == 2
                                                     for f in (f0, f1) if f["alive"]))
b = battle((("kagerou", "SSR"), ("wakasagihime", "R")), foes=("ura_mokou", "lost_spirit"), kind="boss", floor=10)
ka, f0 = b["party"][0], b["battle"]["foes"][0]
exp = max(1, rules.round_half(combat.eff_atk(ka) * 2.8 * 1.2 * (1 - rules.dmg_reduction(combat.eff_def(f0)))))
hp0 = f0["hp"]
check("grassroots: kagerou mult × 1.2", cast(b, target="e0") is None and hp0 - f0["hp"] == exp and abs(val(f0, "debuff_atk") - 0.18) < 1e-9)

# 🪕 九十九弁弁：鐘聲 3 回合，每回合結束回血最少的隊友；她倒下就停
def bell_team(team=(("benben", "SR"), ("marisa", "SR"))):
    b = boss(team)
    status.apply(b["battle"]["foes"][0], "freeze", turns=9)   # 敵人不動，只看回合結束
    return b
b = bell_team()
be, ma = b["party"]
ma["hp"] = 10
check("benben cast", cast(b) is None and abs(val(be, "bell_toll") - 0.13) < 1e-9)
heals = []
for _ in range(4):
    h0 = ma["hp"]; combat.enemy_phase(b, Rng()); heals.append(ma["hp"] - h0)
step = max(1, rules.round_half(combat.max_hp(ma) * 0.13))
check(f"bell_toll heals 3 round ends {heals}", heals == [step, step, step, 0] and not status.has(be, "bell_toll"))
b = bell_team()
be, ma = b["party"]
ma["hp"] = 10; cast(b); be["hp"] = combat.max_hp(be) // 3   # 弁弁自己血少一點也一樣：回的是「比例最低」的那位
h0 = ma["hp"]; combat.enemy_phase(b, Rng())
check("bell_toll heals the lowest ratio", ma["hp"] > h0)
b = bell_team()
be, ma = b["party"]
ma["hp"] = 10; cast(b); be["alive"] = False
h0 = ma["hp"]; combat.enemy_phase(b, Rng())
check("bell_toll stops when benben is down", ma["hp"] == h0)
b = bell_team((("benben", "UR"), ("yatsuhashi", "SR")))
check("tsukumo: bell 0.15 × 1.2", cast(b) is None and abs(val(b["party"][0], "bell_toll") - 0.18) < 1e-9)

# 🎶 九十九八橋：全體傷害 + 無常 (受到的傷害 +)，算有罪；九十九姊妹 × 1.2
b = boss((("yatsuhashi", "UR"), ("marisa", "SR")))
ya, ma = b["party"]; foe = b["battle"]["foes"][0]
d_plain = hit(b, ma, foe)
check("yatsuhashi cast", cast(b) is None and abs(val(foe, "impermanence") - 0.2) < 1e-9 and status.find(foe, "impermanence")["left"] == 3)
d_imp = hit(b, ma, foe)
check(f"impermanence +20% damage taken ({d_plain} ➔ {d_imp})", abs(d_imp / d_plain - 1.2) < 0.03)
check("impermanence is guilty", combat.is_guilty(foe))
b = boss((("yatsuhashi", "UR"), ("benben", "SR")))
check("tsukumo: impermanence 0.2 × 1.2", cast(b) is None and abs(val(b["battle"]["foes"][0], "impermanence") - 0.24) < 1e-9)

# 🙃 鬼人正邪：常識度 + 一定中的波長錯亂 (BOSS 機率減半，合奏不放大機率)
b = battle((("seija", "SR"),))
b["sanity"] = 500
check("seija cast", cast(b, target="e1") is None and b["sanity"] == 530
      and status.has(b["battle"]["foes"][1], "wave_confusion") and not status.has(b["battle"]["foes"][0], "wave_confusion"))
b = battle((("seija", "SR"), ("shinmyoumaru", "SSR")))
b["sanity"] = 500
check("gekokujou: sanity 30 × 1.2", cast(b, target="e0") is None and b["sanity"] == 536 and status.has(b["battle"]["foes"][0], "wave_confusion"))
for roll, want in ((0.45, True), (0.55, False)):
    b = boss((("seija", "UR"), ("shinmyoumaru", "SSR")))
    cast(b, rng=Rng([roll]))
    check(f"seija vs boss 50% even with gekokujou (roll {roll})", status.has(b["battle"]["foes"][0], "wave_confusion") == want)

# 🪡 少名針妙丸：一位隊友變大 (ATK、DEF 各 +)，跟強化・ATK 同一類相加；小人族的下克上 × 1.2
b = battle((("shinmyoumaru", "UR"), ("marisa", "SR"), ("meiling", "SR")))
sh, ma, me = b["party"]
check("shinmyoumaru needs an ally target", cast(b) is not None)
check("shinmyoumaru cast on marisa", cast(b, target="p1") is None and abs(val(ma, "mallet_grow") - 0.5) < 1e-9
      and not status.has(sh, "mallet_grow") and not status.has(me, "mallet_grow"))
check("mallet_grow ATK / DEF +50%", abs(combat.eff_atk(ma) - ma["base_atk"] * 1.5) < 1e-6 and abs(combat.eff_def(ma) - ma["base_def"] * 1.5) < 1e-6)
status.apply(ma, "buff_atk", value=0.25)
check("mallet_grow + buff_atk add up (same group)", abs(combat.eff_atk(ma) - ma["base_atk"] * 1.75) < 1e-6)
b = battle((("shinmyoumaru", "UR"), ("seija", "SR")))
check("gekokujou: grow 0.5 × 1.2", cast(b, target="p1") is None and abs(val(b["party"][1], "mallet_grow") - 0.6) < 1e-9)

# 🥁 堀川雷鼓：全體傷害 + 全隊鼓動 (ATK +10%)
b = boss((("raiko", "SSR"), ("marisa", "SR")))
ra, ma = b["party"]; foe = b["battle"]["foes"][0]
exp = max(1, rules.round_half(combat.eff_atk(ra) * 1.2 * (1 - rules.dmg_reduction(combat.eff_def(foe)))))
hp0 = foe["hp"]
check("raiko cast", cast(b) is None and hp0 - foe["hp"] == exp and all(status.find(m, "drum_beat")["left"] == 3 for m in b["party"]))
check("drum_beat ATK +10%", abs(combat.eff_atk(ma) - ma["base_atk"] * 1.1) < 1e-6)
b = battle((("raiko", "LR"), ("marisa", "SR")), foes=("ura_mokou", "lost_spirit"), kind="boss", floor=10)
fs = list(b["battle"]["foes"])
check("raiko hits all", cast(b) is None and all(f["hp"] < combat.max_hp(f) or not f["alive"] for f in fs))

# 👓 宇佐見菫子：單體傷害 + 常識度
b = boss((("sumireko", "LR"),))
su, foe = b["party"][0], b["battle"]["foes"][0]
b["sanity"] = 500
exp = max(1, rules.round_half(combat.eff_atk(su) * 3.5 * (1 - rules.dmg_reduction(combat.eff_def(foe)))))
hp0 = foe["hp"]
check("sumireko cast", cast(b) is None and hp0 - foe["hp"] == exp and b["sanity"] == 580)

# 🦅 茨木華扇：自己嘲諷 + 打一隻 + 打中的那隻弱化・ATK
b = battle((("kasen", "SR"), ("marisa", "SR")), foes=("ura_mokou", "lost_spirit"), kind="boss", floor=10)
ks, ma = b["party"]; f0, f1 = b["battle"]["foes"]
check("kasen needs an enemy target", cast(b) is not None)
hp0 = f0["hp"]
check("kasen cast", cast(b, target="e0") is None and status.has(ks, "taunt") and f0["hp"] < hp0
      and abs(val(f0, "debuff_atk") - 0.2) < 1e-9 and status.find(f0, "debuff_atk")["left"] == 2 and not status.has(f1, "debuff_atk"))
check("kasen taunt pulls attacks", combat._choose_target(b, Rng()) is ks)

# 全部一起：每位都在一般流程 (不是 solo_turn) 放一次，敵方回合跑完不出錯
for cid, (cls, low, *_r) in TH14.items():
    team = [(cid, low), ("marisa", "SR"), ("meiling", "SR")]
    b = battle(team, foes=("lost_spirit", "lost_spirit"))
    b["b"] = 50
    t = SPELLS[cid][3]
    tgt = "e0" if t == "enemy_one" else "p1" if t == "ally_one" else None
    why = R.battle_action(b, "spell", random.Random(3), uid="p0", target=tgt)
    check(f"{cid}: casts in a normal turn ({why})", why is None and b["b"] <= 50 - SPELLS[cid][1] + 4)   # 敵方回合 +1、下一回合 +1、打倒 +1
    check(f"{cid}: target kind", R.target_kind(b, "spell", "p0") in (None, "enemy", "ally"))

print(f"passed {ok}, failed {fail}")
sys.exit(1 if fail else 0)

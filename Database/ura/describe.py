"""
📝 裏世界的白話說明 (純函式，不 import discord)：職業特性、符卡效果、法具效果
- 🔍 查看詳情、出發選角色、/character 圖鑑的特殊能力、tools/ura_roster.py (docs/gameplay/ura_roster.md) 都用這裡，寫法一樣
- 敵人招式的說明在 bestiary.skill_text

符卡「效果」的寫法 (使用者 2026-11-22 定，分支 ura-skill-desc)：
- 效果從數值自動產生；給 tier 只寫那一檔的數字，沒給就三檔都寫、標出階級「〔SR 2.8・SSR 3.3・UR 3.8〕」
- 傷害「對一隻敵人 / 全部敵人造成 ATK × 2.8 的傷害」；狀態寫出作用和數字「自己 🌀 反擊架式 2 回合（被打時反擊 ATK × 50%）」
- spells.json 的 desc = 一句定位 / 用法 (不重複效果的機制)，空的就不顯示
"""
from Database.ura import data

CLASS_NOTE = {
    "atk": "普攻 / 單體符卡打中有 ⚖️ 審判的敵人 ➔ 審判破掉 (裏・四季映姬的破解)",
    "guard": "敵人選目標時比重 × 4 (大多打守護者)；嘲諷時全部打這位 (裏・藤原妹紅的破解：嘲諷時火之鳥只打守護者)",
    "sup": "放任何符卡都順便淨化全隊的壞狀態 (裏・神綺的破解)",
    "scout": "看穿陷阱、門後面多看一點、隱藏寶箱；活著時所有敵人的閃避減半 (裏・射命丸文的破解)",
    "guide": "每關少扣 30% 常識度 (逃跑也算)；敵人扣常識度的招式也少扣 30% (裏・西行寺幽幽子的破解)",
}
COOLDOWN_NOTE = "冷卻：戰鬥中每回合減 1，戰鬥外每過一關也減 1"
# 狀態的作用 ({v} = 這一檔的數字)；沒列的用 statuses.json 的 desc
STATUS_PHRASE = {
    "taunt": "敵人全部打這位",
    "counter": "被打時反擊 ATK × {v}",
    "shield": "下一次受到的傷害少 {v}",
    "invuln": "不會受到傷害",
    "buff_def": "DEF +{v}",
    "buff_atk": "ATK +{v}",
    "debuff_def": "DEF −{v}",
    "debuff_atk": "ATK −{v}",
    "evil_eye": "DEF −{v}",
    "sleep": "跳過行動，被打就醒",
    "freeze": "跳過行動，被打也不會醒",
    "doll_guard": "受到的傷害 −{v}",
    "spring_blessing": "ATK +{v}",
    "death_butterfly": "回合結束扣 5% 最大 HP，BOSS 扣一半",
    "burn": "回合結束扣 5% 最大 HP",
    "night_blind": "普攻、單體招有 {v} 機率打空，全體招照樣打中",
    "wave_confusion": "下一次行動改成普攻自己的同伴，沒有同伴就照常行動",
    "hourai_elixir": "這場戰鬥倒下時以 1 HP 撐住一次；一位角色一場戰鬥只能被救一次",
    "phoenix": "這場戰鬥倒下時以最大 HP 的 {v} 復活一次；一位角色一場戰鬥只能被救一次",
    "clover": "每個事件用掉一次，那個事件一定是好事件",
    "scoop": "這場戰鬥受到的傷害 +{v}",
    "lily_poison": "回合結束扣 {v} 最大 HP，BOSS 扣一半",
    "shorten_distance": "這幾關每關少扣 25% 常識度，跟嚮導的少扣相乘",
    "fallen_leaves": "閃避 +{v}，普攻、單體招才閃得掉",
    "misfortune_wheel": "被打時反彈 {v} 傷害",
    "tatari": "回合結束扣 {v} 最大 HP、ATK −10%，BOSS 扣血一半",
    "drunk": "這場戰鬥 ATK +10%，最多疊 3 層",
    "camo": "每進一場一般戰鬥用掉一次，悄悄繞過那場戰鬥 (沒有獎勵)",
    "lantern": "斥候效果：看穿門後面",
    "clairvoyance": "這幾關選門時都多看下下一關的門",
}
WHO = {"self": "自己", "allies": "全隊", "enemies": "讓敵人全體", "target": "讓一隻敵人", "lowest": "血最少的隊友", "team": "獲得"}
# ⏳ 延長狀態不延長的 (rules.EXTEND_SKIP_FLAGS) 怎麼說
EXTEND_SKIP_TEXT = {"skip_turn": "凍住、睡著這類跳過行動的", "invuln": "無敵"}
DAMAGE_DOS = ("damage", "damage_all", "multi_hit")


def num(v) -> str:
    v = round(float(v), 1)
    return str(int(v)) if v == int(v) else f"{v:g}"


def num2(v) -> str:
    """符卡效果的數字：到小數兩位 (TH10 萃香 1.35)；角色的 ATK / DEF 照 num (一位)"""
    v = round(float(v), 2)
    return str(int(v)) if v == int(v) else f"{v:g}"


def pct(v) -> str:
    return f"{round(float(v) * 100, 1):g}%"


def tier_vals(sp: dict, key: str) -> list:
    return [t.get(key[1:]) for t in sp["tiers"]]


def _one(x, fmt) -> str:
    if isinstance(x, list):
        return str(x[0]) if x[0] == x[-1] else f"{x[0]}～{x[-1]}"
    return fmt(x)


def show(sp: dict, v, fmt=num, tier: int | None = None, rarities: list | None = None) -> str:
    """
    $x ➔ 符卡那一檔的數字；給 tier 只寫那一檔 (跟引擎一樣：第 tier 檔，超過就用最後一檔)
    沒給 tier：三檔一樣寫一個，不一樣的話有 rarities 就標出階級「〔SR 2.8・SSR 3.3・UR 3.8〕」，沒有就「a / b / c」
    不是 $ 開頭就直接格式化
    """
    if not (isinstance(v, str) and v.startswith("$")):
        return fmt(v)
    vals = tier_vals(sp, v)
    if tier is not None:
        return _one(vals[min(tier, len(vals) - 1)], fmt)
    n = len(rarities) if rarities else len(vals)
    txt = [_one(vals[min(i, len(vals) - 1)], fmt) for i in range(n)]
    if len(set(txt)) == 1:
        return txt[0]
    if rarities:
        return "〔" + "・".join(f"{r} {t}" for r, t in zip(rarities, txt)) + "〕"
    return " / ".join(txt)


def _tier_values(sp: dict, v, tier: int | None) -> list:
    """一個欄位會用到的所有數字 (給 tier 只有那一檔)"""
    if not (isinstance(v, str) and v.startswith("$")):
        return [v]
    vals = tier_vals(sp, v)
    return [vals[min(tier, len(vals) - 1)]] if tier is not None else vals


def status_name(sid: str) -> str:
    st = data.statuses().get(sid, {})
    return f"{st.get('emoji', '')} {st.get('name', sid)}".strip()


def _status_phrase(sid: str, value_txt: str, caster: str | None, counter_txt: str = "") -> str:
    st = data.statuses().get(sid, {})
    if sid == "doll_legion":   # 人形：每位有這個狀態的隊友回合結束各打一隻 (用放的人的 ATK)
        mult = next((a.get("mult") for a in st.get("on", {}).get("round_end", []) if a.get("do") == "auto_attack"), 0.3)
        return f"ATK +{value_txt}；每回合結束，每位隊友的人形各幫忙打一隻敵人：{caster or '放的人'} ATK × {num(mult)}"
    if sid == "mima_power":
        return f"ATK +{pct(st.get('mods', {}).get('atk_pct', 0.1))}"
    if sid == "sunflower_field" and counter_txt:   # TH09 幽香：減傷 + 反擊 (反擊倍率 = 減傷的數字 × 2)
        return f"受到的傷害 −{value_txt}，被打時反擊 ATK × {counter_txt}"
    tmpl = STATUS_PHRASE.get(sid) or st.get("phrase")   # phrase = 狀態檔自己寫的作用 (TH10.5 起每一代的 statuses/thxx.json)
    return tmpl.format(v=value_txt) if tmpl else st.get("desc", "")


def _scaled(sp: dict, v, k: float) -> dict:
    """符卡的 $ 參數 v 每一檔都 × k (給說明文字用的假符卡)"""
    if not (isinstance(v, str) and v.startswith("$")):
        return sp
    key = v[1:]
    return {"tiers": [{key: t.get(key, 0) * k} for t in sp["tiers"]]}


def _boss_note(sid: str, turns: list) -> str:
    """控場類對 BOSS：boss_immune 無效；boss_half 回合數減半 (1 回合的減半 = 0 = 無效)"""
    flags = data.statuses().get(sid, {}).get("flags", [])
    if "boss_immune" in flags:
        return "BOSS 無效"
    if "boss_half" in flags:
        flat = [t for x in turns for t in (x if isinstance(x, list) else [x])]
        if max(flat) <= 1:
            return "BOSS 無效"
        if min(flat) <= 1:
            return "BOSS 回合數減半、1 回合的對 BOSS 無效，每控一次下次成功率再減半"
        return "BOSS 回合數減半，每控一次下次成功率再減半"
    return ""


def _apply_text(sp: dict, e: dict, tier, rarities, caster, after_damage: bool) -> str:
    sid = e["status"]
    st = data.statuses().get(sid, {})
    if e.get("turns_choice"):
        turns = _tier_values(sp, e["turns_choice"], tier)
        t_txt = show(sp, e["turns_choice"], tier=tier, rarities=rarities) + " 回合"
        if tier is not None and isinstance(turns[0], list) and turns[0][0] != turns[0][-1]:
            coin = f"{turns[0][0]}、{turns[0][-1]} 回合各一半機率"
        else:
            coin = ""
    else:
        unit = {"count": "次", "steps": "關"}.get(st.get("duration"), "回合")
        if isinstance(e.get("turns"), str) and e["turns"].startswith("$"):   # 每檔不同 (例：因幡帝的四葉草〔1・2・3〕次)
            turns = _tier_values(sp, e["turns"], tier)
            t_txt = show(sp, e["turns"], tier=tier, rarities=rarities) + f" {unit}"
        else:
            turns = [e.get("turns", st.get("default", 1))]
            t_txt = f"{num(turns[0])} {unit}"
        coin = ""
    # 次數型 / 步數型的只有符卡寫了次數才標 (護盾這類固定 1 次的不寫)
    length = f" {t_txt}" if st.get("duration") == "rounds" or (st.get("duration") in ("count", "steps") and "turns" in e) else ""
    value_txt = show(sp, e["value"], pct, tier, rarities) if e.get("value") is not None else ""
    counter_txt = ""
    if sid == "sunflower_field" and e.get("value") is not None:
        counter_txt = show(_scaled(sp, e["value"], 2), e["value"], num, tier, rarities)
    phrase = _status_phrase(sid, value_txt, caster, counter_txt)
    if coin:
        phrase = f"{coin}；{phrase}" if phrase else coin
    to = e.get("to")
    if to in ("enemies", "target", "hit"):
        note = _boss_note(sid, turns)
        bc = e.get("boss_chance")
        if bc is not None and bc != 1:
            note = (f"{note}；" if note else "") + ("BOSS 機率減半" if bc == 0.5 else f"BOSS 機率 × {num(bc)}")
        if note and note not in phrase:   # 狀態的 desc 已經寫了 (封印「跳過回合 (BOSS 無效)」) 就不重複
            phrase = f"{phrase}；{note}" if phrase else note
    chance = show(sp, e["chance"], pct, tier, rarities) if e.get("chance") is not None else None
    single = sp.get("target") == "enemy_one" and not any(x["do"] in ("damage_all", "multi_hit") for x in sp["effects"])
    if to == "hit":
        lead = (("打中的那一隻有" if single else "打中的每一隻各有") + f" {chance} 機率") if chance is not None else "打中的敵人"
        text = f"{lead} {status_name(sid)}{length}"
    elif to == "enemies" and chance is not None:
        text = f"敵人全體各有 {chance} 機率 {status_name(sid)}{length}"
    else:
        who = "一位隊友" if to == "target" and sp.get("target") == "ally_one" else WHO.get(to, to or "")   # TH14 針妙丸：選一位隊友
        text = f"{who} {status_name(sid)}{length}"
        if chance == "100%":   # TH14 正邪：一定中 (chance 1 才能套 BOSS 機率減半)
            text = f"一定{text}"
        elif chance is not None:
            text = f"{chance} 機率{text}"
    if to == "self" and after_damage:
        text = "之後" + text
    return text + (f"（{phrase}）" if phrase else "")


def effect_text(sp: dict, e: dict, tier: int | None = None, rarities: list | None = None,
                caster: str | None = None, after_damage: bool = False) -> str:
    """
    符卡的一個效果 ➔ 白話；tier = 那張卡的符卡檔次 (None = 三檔都寫，有 rarities 就標出階級)
    caster = 放的人的名字 (人形助陣用)；after_damage = 前面有傷害效果 (自己的增益寫「之後」)
    """
    text = _effect_text(sp, e, tier, rarities, caster, after_damage)
    return text.replace(" 〔", "〔").replace("〕 ", "〕")


def _effect_text(sp, e, tier, rarities, caster, after_damage) -> str:
    do = e["do"]

    def s(v, fmt=num2):
        return show(sp, v, fmt, tier, rarities)
    if do == "damage":
        t = f"對一隻敵人造成 ATK × {s(e['mult'])} 的傷害"
        if e.get("vs_strong"):   # 傷害的加成，接在傷害後面 (TH18 百百世：不然讀起來像吸血 × 1.2)
            t += f"（打精英 / 寶箱怪 / BOSS 再 × {num(e['vs_strong'])}）"
        if e.get("ignore_def"):
            t += f"，無視敵人 {pct(e['ignore_def'])} 的 DEF"
        if e.get("drain"):
            t += f"，回自己造成傷害的 {pct(e['drain'])} HP"
        if e.get("pursuit"):
            t += f"；打倒的話 👻 半靈追擊另一隻敵人 ATK × {num(e['pursuit'])}（沒有別隻就不打）"
        if e.get("guilty"):
            t += f"；目標身上有壞狀態 (⚖️ 有罪) 傷害再 × {num(e['guilty'])}"
        return t
    if do == "damage_all":
        t = f"對全部敵人造成 ATK × {s(e['mult'])} 的傷害"
        if e.get("guilty"):
            t += f"；身上有壞狀態的敵人 (⚖️ 有罪) 傷害再 × {num(e['guilty'])}"
        return t
    if do == "multi_hit":
        if isinstance(e["hits"], str):   # 下數跟著階級變 (TH14 赤蠻奇〔5・7・9〕下)
            return f"連打 {s(e['hits'])} 下，每下對隨機一隻敵人造成 ATK × {s(e['mult'])} 的傷害"
        lo, hi = e["hits"]
        if lo == hi:
            return f"連打 {lo} 下，每下對隨機一隻敵人造成 ATK × {s(e['mult'])} 的傷害"
        ks = list(range(lo, hi + 1))
        ws = list(range(len(ks), 0, -1))   # 跟 rules.weighted_count 一樣：下數越多機率越低
        dist = "、".join(f"{k} 下 {round(w * 100 / sum(ws))}%" for k, w in zip(ks, ws))
        return f"連打 {lo}～{hi} 下（{dist}），每下對隨機一隻敵人造成 ATK × {s(e['mult'])} 的傷害"
    if do == "heal":
        return f"一位隊友回最大 HP 的 {s(e['pct'], pct)}"
    if do == "heal_all":
        return f"全隊回最大 HP 的 {s(e['pct'], pct)}"
    if do == "heal_self":
        return f"自己回最大 HP 的 {s(e['pct'], pct)}"
    if do == "apply":
        return _apply_text(sp, e, tier, rarities, caster, after_damage)
    if do == "time_stop":
        t = "時間停止：這回合其他隊友也都能行動（平常一回合只有一位能行動）"
        m = e.get("mult", 1.0)
        if isinstance(m, str) and m.startswith("$"):
            vals = _tier_values(sp, m, tier)
            if tier is not None:
                if vals[0] != 1:
                    t += f"，這回合我方的傷害再 × {num(vals[0])}"
            else:
                n = len(rarities) if rarities else len(vals)
                full = [tier_vals(sp, m)[min(i, len(tier_vals(sp, m)) - 1)] for i in range(n)]
                up = [(rarities[i] if rarities else f"第 {i + 1} 檔", v) for i, v in enumerate(full) if v != 1]
                if up:
                    t += "；" + "・".join(f"{r}" for r, _ in up) + f" 時這回合我方的傷害再 × {'／'.join(sorted({num(v) for _, v in up}))}"
        elif m != 1:
            t += f"，這回合我方的傷害再 × {num(m)}"
        return t
    if do == "sanity":
        return f"常識度 +{s(e['value'])}"
    if do == "money_mult":
        return f"這場戰鬥的賽錢 × {num(e['value'])}（不疊）"
    if do == "drop_mult":
        return f"這場戰鬥的料理素材 × {num(e['value'])}（不疊）"
    if do == "b_point":
        return f"🙏 B 點 +{s(e['value'])}"
    if do == "reroll_doors":
        return "選門時：重抽這一關的門"
    if do == "skip_battle":
        return "戰鬥中：跳過一場一般戰鬥（沒有獎勵；精英 / BOSS 戰不能用）"
    if do == "extend":
        from Database.ura import rules
        skip = "、".join(EXTEND_SKIP_TEXT.get(f, f) for f in rules.EXTEND_SKIP_FLAGS)
        return (f"⏳ 我方的好狀態、敵人的壞狀態，回合數各 +{num(e.get('turns', 1))}"
                f"（只算有回合數的{'；' + skip + '不延長' if skip else ''}）")
    if do == "cleanse_all":
        return _cleanse_text(sp, e.get("if", 1), tier, rarities, bool(e.get("others")))
    if do == "recall":   # 🧠 想起 (TH11 覺)
        return (f"🧠 想起：重現這場戰鬥裡其他隊友最後放的一招符卡（倒下的隊友放過的也算），那一招的數字 × {s(e['mult'])}"
                "（回合數、次數、機率不變；傷害用自己的 ATK；時間停止、重抽門、跳過戰鬥的符卡不能想起；還沒有隊友放過就不能用）")
    return do


def _cleanse_text(sp: dict, cond, tier, rarities, others: bool = False) -> str:
    """淨化全隊；cond 是 $ 參數的話只有那幾檔有 (TH08 慧音：最高階白澤才有)，沒有的檔回傳空字串；others = 不清自己 (TH10 雛)"""
    what = "把其他隊友身上可以清除的壞狀態全部收走" if others else "淨化全隊可以清除的壞狀態"
    if not (isinstance(cond, str) and cond.startswith("$")):
        return what if cond else ""
    if tier is not None:
        return what if _tier_values(sp, cond, tier)[0] else ""
    full = tier_vals(sp, cond)
    n = len(rarities) if rarities else len(full)
    on = [rarities[i] if rarities else f"第 {i + 1} 檔" for i in range(n) if full[min(i, len(full) - 1)]]
    if len(on) == n:
        return what
    return f"{'・'.join(on)} 再{what}" if on else ""


def spell_text(cid: str, tier: int | None = None) -> str:
    """一位角色的符卡全部效果 (用「；」接起來)；tier = None 三檔都寫 (標出階級)"""
    sp = data.spells()[cid]
    ch = data.characters().get(cid, {})
    out, after = [], False
    for e in sp["effects"]:
        t = effect_text(sp, e, tier, ch.get("rarities"), ch.get("name"), after)
        if t:   # 只有某幾檔才有的效果 (慧音的淨化)，沒有的檔是空的
            out.append(t)
        after = after or e["do"] in DAMAGE_DOS
    ens = ensemble_text(sp)
    return _same_target("；".join(out), sp) + (f"；{ens}" if ens else "")


def _same_target(text: str, sp: dict) -> str:
    """選一位隊友 / 一隻敵人的符卡：第二次以後提到的是同一位，改寫「那位隊友」「讓那隻敵人」"""
    first, again = {"ally_one": ("一位隊友", "那位隊友"), "enemy_one": ("一隻敵人", "讓那隻敵人")}.get(sp.get("target"), (None, None))
    if not first or first not in text:
        return text
    i = text.index(first) + len(first)
    return text[:i] + text[i:].replace("一位隊友" if first == "一位隊友" else "讓一隻敵人", again)


def ensemble_text(sp: dict) -> str:
    """🎻 合奏 (rules.ENSEMBLES)：「🎻 騷靈合奏：露娜薩、梅露蘭、莉莉卡都在隊上時，上面的數字 × 1.2」"""
    from Database.ura import rules
    ens = rules.ENSEMBLES.get(sp.get("ensemble") or "")
    if not ens:
        return ""
    chars = data.characters()
    names = "、".join(chars.get(c, {}).get("name", c).split("·")[0] for c in ens["members"])
    scaled = []   # 會放大的：有 $ 參數的效果 (固定的數字像賽錢 × 1.2 不變)
    for e in sp["effects"]:
        if any(isinstance(v, str) and v.startswith("$") for k, v in e.items() if k != "do"):
            what = (data.statuses().get(e["status"], {}).get("name", e["status"]) if e["do"] == "apply"
                    else {"sanity": "常識度", "heal": "回血量", "heal_all": "回血量", "b_point": "B 點",
                          "recall": "想起倍率"}.get(e["do"], "傷害倍率"))
            if what not in scaled:
                scaled.append(what)
    joined = "、".join(scaled)
    return f"{ens['name']}：{names}都在隊上 (活著) 時，{joined}{' ' if joined[-1:].isascii() else ''}的數字 × {num(ens['mult'])}"


def spell_note(cid: str) -> str:
    """符卡的一句定位 / 用法 (spells.json 的 desc；空的 = 不顯示)"""
    return data.spells().get(cid, {}).get("desc", "")


def relic_effect(rel: dict, cls: str | None = None) -> str:
    """法具效果：說明 + 這一檔的數字 (+ 職業對上的加成)；cls = 裝的人的職業"""
    rd = data.relics().get(rel["rid"], {})
    tier = rel.get("tier", 0)
    bits = [rd.get("desc", "")]
    vals = rd.get("values")
    if vals:
        v = vals[min(tier, len(vals) - 1)]
        bits.append(f"這一檔 {pct(v) if v < 1 else num(v)}")
    bonus = rd.get("class_bonus") or {}
    if bonus and cls == rd.get("class"):
        b = (f"× {num(bonus['mult'])}" if "mult" in bonus else f"+{pct(bonus['add']) if bonus['add'] < 1 else num(bonus['add'])}"
             if "add" in bonus else f"次數 +{bonus['uses']}")
        bits.append(f"職業對上 {b}")
    return "，".join(b for b in bits if b)

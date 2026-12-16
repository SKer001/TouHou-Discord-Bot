import asyncio, os, sys, json, shutil, tempfile, importlib, types
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 專案根目錄
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ.setdefault("SHOW_UNRELEASED", "1")   # 🙈 測試預設看得到未公開卡池 (Utils/config.py)
import discord
from discord.ext import commands
from Utils import character_data as cd
from Database import User_DB_Manager as udm
TMPDB = tempfile.mkdtemp()
udm.DB_PATH = os.path.join(TMPDB, 'Users.db')

ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1
    else: fail += 1; print("FAIL:", name)

class Resp:
    def __init__(s, it): s.it = it; s.done = False
    def is_done(s): return s.done
    async def send_message(s, content=None, **kw):
        assert content is None and "embed" not in kw; s.done = True; s.it.view = kw.get("view"); s.it.kw = kw
    async def edit_message(s, content=None, **kw):
        assert content is None; s.done = True; s.it.view = kw.get("view")
class Interaction:
    def __init__(s, data=None):
        s.user = types.SimpleNamespace(id=1, display_name="t"); s.response = Resp(s); s.data = data or {}; s.view = None
    async def original_response(s): return None

def texts(v): return "\n".join(i.content for i in v.walk_children() if isinstance(i, discord.ui.TextDisplay))
def count(v): return sum(1 for _ in v.walk_children())
def thumbs(v): return [i.media.url for i in v.walk_children() if isinstance(i, discord.ui.Thumbnail)]
# 卡牌階級每一行 (Section) 右側的縮圖，依序對應各階級
def rarity_rows(v): return [(i.children[0].content, i.accessory.media.url) for i in v.walk_children()
                           if isinstance(i, discord.ui.Section) and i.children[0].content.startswith("`[")]

async def main():
    await udm.init_db()
    p = {'name': '博麗靈夢', 'emoji': '☯️'}
    await udm.add_gacha_cards(1, [dict(instance_id=f'c_x_{i}', character_key='reimu', name='博麗靈夢', emoji='☯️', rarity='SR', title='t', completeness=0.5, obtained_at='x') for i in range(3)])
    cats = cd.load_categories()
    check(f"categories order {list(cats)}", list(cats) == ["Main", "TH01", "TH02", "TH03", "TH04", "TH05", "TH06", "TH07", "TH08", "TH09", "TH10", "TH11", "TH12", "TH13", "TH14", "TH15", "TH16", "TH17", "TH18", "TH19"])
    check("133 chars", sum(len(c["characters"]) for c in cats.values()) == 133)   # 🌕 永夜抄 +8、🌻 花映塚 +5、🍁 風神錄 +8 與萃香、🌋 地靈殿 +10、🛸 星蓮船 +11、🏛️ 神靈廟 +8、🏯 輝針城 +10、🌏 紺珠傳 +9、⭐ 天空璋 +7、🌪️ 鬼形獸 +8、🐲 虹龍洞 +8、🐗 獸王園 +5 (含衣玖、天子)
    check("th07 category name", cats["TH07"]["category_name"] == "🌸 東方妖妖夢 (TH07)" and len(cats["TH07"]["characters"]) == 12)   # 萃香併入妖妖夢 (2026-12-03)

    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    await bot.load_extension("Cogs.load-character.character")
    cog = bot.get_cog("CharacterProfileCog")
    cmd = next(c for c in cog.walk_app_commands() if c.name == "character")
    mod = sys.modules["Cogs.load-character.character"]

    it = Interaction(); await cmd.callback(cog, it)
    view = it.view
    check("home", "角色圖鑑資料庫" in texts(view) and "133 位角色" in texts(view) and "`1 / 133`" in texts(view))
    real_thumbs = json.load(open("images/Thumbnails.json", encoding="utf-8"))
    fill = real_thumbs["fill"]
    # 每頁的卡面：有任何階級的專屬卡面 ➔ 「卡牌階級」每一行右側放該階級縮圖 (缺的退回角色圖 / fill)；
    # 一張都沒有 ➔ 只在標題右側放一張縮圖 (最低階級 ➔ 角色圖 ➔ fill)
    def expect_art(ch):
        rs = ch["gacha"]["rarities"]
        if any(real_thumbs.get(f"{ch['id']}_{r}") for r in rs):
            return [real_thumbs.get(f"{ch['id']}_{r}") or real_thumbs.get(ch["id"]) or fill for r in rs]
        return [real_thumbs.get(f"{ch['id']}_{rs[0]}") or real_thumbs.get(ch["id"]) or fill]
    max_count = 0
    for key, cat in cats.items():
        i2 = Interaction(data={"values": [key]}); await view.on_category(i2)
        check(f"category {key}", cat["category_name"] in texts(i2.view))
        max_count = max(max_count, count(i2.view))
        for ch in cat["characters"]:
            i3 = Interaction(data={"values": [ch["id"]]}); await view.on_character(i3)
            t = texts(i3.view)
            ok_page = (ch["name"] in t and ch["special_powers"]["name"] in t
                       and all(lv["name"] in t for lv in ch["special_powers"]["levels"].values())
                       and f"HP `{ch['base_stats']['hp']:,}`" in t   # 0.35.079 起填了裏世界的數值與符卡 B 點
                       and all(f"B 點 `{lv['spent']}`" in t for lv in ch["special_powers"]["levels"].values())
                       and "威力" not in t and thumbs(i3.view) == expect_art(ch)
                       and ch["special_powers"]["name"] != ch["profile"]["ability"]
                       and all(set(lv) == {"id", "name", "type", "spent", "cooldown", "desc"}
                               and lv["name"].endswith("・" + ch["special_powers"]["name"])
                               for lv in ch["special_powers"]["levels"].values()))
            check(f"page {ch['id']}", ok_page)
            # 特殊能力 (使用者 2026-11-22)：每一級寫自己的效果數字，一句定位 / 用法只寫一次
            from Database.ura import describe as DS, data as UD
            if ch["id"] in UD.spells():
                rs = ch["gacha"]["rarities"]
                note = DS.spell_note(ch["id"])
                check(f"page sp text {ch['id']}", all(DS.spell_text(ch["id"], rs.index(r)) in t for r in ch["special_powers"]["levels"])
                      and (not note or t.count(note) == 1) and "回合" in t)
            max_count = max(max_count, count(i3.view))
    check(f"component count {max_count}", max_count <= 40)
    await view.on_category(Interaction(data={"values": ["Main"]}))
    check("category owned", "`1 / 2`" in texts(view) and "✅ ☯️" in texts(view))
    await view.on_character(Interaction(data={"values": ["reimu"]}))
    check("char owned", "✅ ×3" in texts(view) and "▫️ 未擁有" in texts(view))
    i4 = Interaction(data={"values": ["nope"]}); await view.on_character(i4)
    check("bad char notice", "找不到該角色" in texts(i4.view))

    # 縮圖：有專屬圖用專屬圖、沒有 Thumbnails.json 只顯示文字
    v2 = mod.CharacterBrowserView(cats, {"reimu": "https://x/reimu.png", "fill": fill})
    v2.category_key, v2.char_id = "Main", "reimu"; v2.build()
    check("own thumbnail", thumbs(v2) == ["https://x/reimu.png"])
    v3 = mod.CharacterBrowserView(cats, {}); v3.category_key, v3.char_id = "Main", "reimu"; v3.build()
    check("no thumbnail", thumbs(v3) == [] and "博麗靈夢" in texts(v3))

    # 依階級的卡面：圖庫並排全部階級 (SR ➔ SSR ➔ UR)，沒圖的階級退回角色圖 / fill，說明寫稱號與擁有數
    by_rarity = {"reimu_SR": "https://x/reimu_SR.png", "reimu_UR": "https://x/reimu_UR.png", "fill": fill}
    v4 = mod.CharacterBrowserView(cats, by_rarity, {"reimu": {"SR": 2, "UR": 1}}); v4.category_key, v4.char_id = "Main", "reimu"; v4.build()
    rows = rarity_rows(v4)
    check(f"rarity rows {rows}", [u for _, u in rows] == ["https://x/reimu_SR.png", fill, "https://x/reimu_UR.png"]
          and rows[0][0].startswith("`[SR]`") and "✅ ×2" in rows[0][0] and "▫️ 未擁有" in rows[1][0] and "✅ ×1" in rows[2][0]
          and thumbs(v4) == [u for _, u in rows])                     # 標題右側不再放縮圖
    v5 = mod.CharacterBrowserView(cats, by_rarity, {}); v5.category_key, v5.char_id = "Main", "reimu"; v5.build()
    check("rarity rows without cards", [u for _, u in rarity_rows(v5)] == [u for _, u in rows]
          and all("未擁有" in t for t, _ in rarity_rows(v5)))
    v6 = mod.CharacterBrowserView(cats, {"fill": fill}, {}); v6.category_key, v6.char_id = "Main", "reimu"; v6.build()
    check("no art ➔ single fill thumbnail", thumbs(v6) == [fill] and rarity_rows(v6) == [])

    # 🎴 卡牌階級下面那行 (2026-11-24)：一般卡池照舊；event_only 卡池看現在有沒有活動開著
    cc = importlib.import_module("Cogs.load-character.Components.character_components")
    evm = importlib.import_module("Database.events")
    scarlet, quiet = evm.game_rules([evm.load_events()["th06_scarlet_mist"]]), evm.game_rules([])
    by_id = {c["id"]: (c, f) for f, cat in cats.items() for c in cat["characters"]}
    how = "`/card gacha` 選「🎪 活動限定卡池」"
    check("pool state classic", cc.pool_state_text(*by_id["reimu"], scarlet) == "🎴 可在 `/card gacha` 祈願中獲得")
    check("pool state th06 open", cc.pool_state_text(*by_id["cirno"], scarlet) == f"🎪 紅霧異變期間開放：{how}")
    check("pool state th06 closed", cc.pool_state_text(*by_id["cirno"], quiet) == "🎪 只在活動期間開放 (目前沒有開)")
    check("pool state th07 closed", cc.pool_state_text(*by_id["yuyuko"], scarlet) == "🎪 只在活動期間開放 (目前沒有開)")
    check("pool state rules unknown", cc.pool_state_text(*by_id["yuyuko"], None) == f"🎪 只在活動期間開放：{how}")
    check("pool state disabled", cc.pool_state_text({"gacha": {"enabled": False}}, "TH06", scarlet) == "🚫 目前不在卡池中"
          and cc.pool_state_text({"gacha": {"enabled": True}}, "TH99", scarlet) == "🚫 目前不在卡池中")
    it = Interaction(); await cmd.callback(cog, it); pv = it.view   # 開圖鑑時讀進行中的活動 (沙盒：紅霧異變 auto_start)
    pv.category_key, pv.char_id = "TH07", "yuyuko"; pv.build()
    check("/character th07 closed", "目前沒有開" in texts(pv) and "可在 `/card gacha` 祈願中獲得" not in texts(pv))
    pv.category_key, pv.char_id = "TH06", "cirno"; pv.build()
    check("/character th06 open", "紅霧異變期間開放" in texts(pv))
    pv.category_key, pv.char_id = "Main", "reimu"; pv.build()
    check("/character classic", "可在 `/card gacha` 祈願中獲得" in texts(pv))

    gc = importlib.import_module("Cogs.load-gacha.Components.gacha_components")
    check("card thumbnail by rarity", gc.get_thumbnail_url("reimu", by_rarity, "UR") == "https://x/reimu_UR.png")
    check("card thumbnail fallback", gc.get_thumbnail_url("reimu", by_rarity, "SSR") == fill
          and gc.get_thumbnail_url("reimu", {"reimu": "https://x/r.png", "fill": fill}, "UR") == "https://x/r.png"
          and gc.get_thumbnail_url("reimu", None, "UR") is None)
    card = dict(instance_id="c_x_9", character_key="reimu", name="博麗靈夢", emoji="☯️", rarity="UR", title="t", completeness=0.5, obtained_at="x")
    check("card detail uses rarity art", [i.media.url for i in gc.build_card_detail_container(card, "t", by_rarity).walk_children()
                                          if isinstance(i, discord.ui.Thumbnail)] == ["https://x/reimu_UR.png"])

    # 壞檔略過
    tmp = tempfile.mkdtemp()
    shutil.copytree("Characters", os.path.join(tmp, "Characters"))
    open(os.path.join(tmp, "Characters", "TH06", "broken.json"), "w", encoding="utf-8").write("{")
    d = json.load(open("Characters/TH06/cirno.json", encoding="utf-8")); d["id"] = "other"
    json.dump(d, open(os.path.join(tmp, "Characters", "TH06", "cirno.json"), "w", encoding="utf-8"), ensure_ascii=False)
    os.makedirs(os.path.join(tmp, "Characters", "TH99"))
    old = cd.CHARACTERS_DIR; cd.CHARACTERS_DIR = os.path.join(tmp, "Characters")
    c2 = cd.load_categories(); cd.CHARACTERS_DIR = old
    check("bad files skipped", len(c2["TH06"]["characters"]) == 8 and "TH99" not in c2)
    shutil.rmtree(tmp, ignore_errors=True)

asyncio.run(main())
print(f"passed {ok}, failed {fail}")

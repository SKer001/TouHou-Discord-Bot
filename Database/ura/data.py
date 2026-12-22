"""🌀 裏世界的資料檔 (Database/ura/data/*.json)；讀一次快取，reload() 重讀

🎪 活動的裏世界內容寫在各活動檔 (Events/<id>.json) 的 "ura" 區塊 (格式見 Events/README.md)：
狀態 / 敵人 / 法具 / 事件 / 寶物**不管活動有沒有在進行都會併進來** (活動寶物活動結束也要賣得掉、
進行中的那一局要能打完)；活動有沒有在進行只決定會不會出 🎪 門 (run["live_fests"]，資料層每一步更新)。
併進來的法具 / 事件帶 "fest": 活動 id，一般的掉落池、事件池都會排除它們。

📂 每一代自己的檔案 (2026-12-10，TH10.5～TH20 平行建檔用)：符卡、狀態除了 spells.json / statuses.json，
也讀 data/spells/*.json、data/statuses/*.json (例 spells/th11.json；格式跟主檔一樣，"_" 開頭的 key 是說明)。
順序固定 = 主檔 ➔ 資料夾裡照檔名排；同一個 id 出現兩次 ➔ ValueError (寫出是哪兩個檔)。
"""
import glob
import json
import os

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_cache: dict = {}


def _load(name: str) -> dict:
    if name not in _cache:
        with open(os.path.join(DATA_DIR, f"{name}.json"), encoding="utf-8") as f:
            _cache[name] = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    return _cache[name]


def reload():
    _cache.clear()


def split_files(name: str) -> list[str]:
    """{name}.json + data/{name}/*.json (照檔名排) 的路徑，讀的順序"""
    return ([os.path.join(DATA_DIR, f"{name}.json")]
            + sorted(glob.glob(os.path.join(DATA_DIR, name, "*.json")), key=lambda p: os.path.basename(p)))


def _load_split(name: str) -> dict:
    """主檔 + 每一代自己的檔案 (split_files) 合在一起；id 重複 ➔ ValueError"""
    key = f"split:{name}"
    if key not in _cache:
        out, where = {}, {}
        for path in split_files(name):
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            rel = os.path.relpath(path, DATA_DIR).replace(os.sep, "/")
            if not isinstance(raw, dict):
                raise ValueError(f"🌀 裏世界資料 {rel} 要是 {{id: 資料}} 的物件")
            for k, v in raw.items():
                if k.startswith("_"):
                    continue
                if k in out:
                    raise ValueError(f"🌀 裏世界資料 id 重複：{name}「{k}」同時在 {where[k]} 和 {rel}")
                out[k], where[k] = v, rel
        _cache[key] = out
    return _cache[key]


# =========================================================
# 🎪 活動 (Events/*.json 的 "ura")
# =========================================================
def fests() -> dict:
    """{活動 id: ura 區塊 + id / name / emoji}"""
    if "fests" not in _cache:
        from Database.events import load_events
        out = {}
        for eid, ev in load_events().items():
            u = ev.get("ura")
            if isinstance(u, dict):
                out[eid] = {**u, "id": eid, "name": ev.get("name", eid), "emoji": ev.get("emoji", "🎪")}
        _cache["fests"] = out
    return _cache["fests"]


def _merged(key: str, base: dict) -> dict:
    """一般資料 + 每個活動的同名區塊 (帶 "fest" 標記)"""
    ck = f"merged:{key}"
    if ck not in _cache:
        out = dict(base)
        for eid, f in fests().items():
            for k, v in (f.get(key) or {}).items():
                out[k] = {**v, "fest": eid}
        _cache[ck] = out
    return _cache[ck]


def statuses() -> dict:
    """statuses.json + statuses/*.json + 活動的狀態 (帶 "fest")"""
    return _merged("statuses", _load_split("statuses"))


def spells() -> dict:
    """spells.json + spells/*.json (每一代自己的檔案)"""
    return _load_split("spells")


def enemies() -> dict:
    return _merged("enemies", _load("enemies"))


def items() -> dict:
    return _load("items")["items"]


def category_max() -> dict:
    return _load("items")["category_max"]


def bags() -> dict:
    return {k: v for k, v in _load("items")["bags"].items() if not k.startswith("_")}


def relics() -> dict:
    """全部法具 (含活動法具，帶 "fest")；一般掉落用 base_relics()"""
    return _merged("relics", _load("relics")["relics"])


def base_relics() -> dict:
    return {k: v for k, v in relics().items() if not v.get("fest")}


def events() -> dict:
    """全部事件 (含活動事件，帶 "fest")；一般的 ❓ 事件門只抽沒有 "fest" 的"""
    return _merged("events", _load("events")["events"])


def event_weights() -> dict:
    return _load("events")["weights"]


def treasure_prices() -> dict:
    return _load("treasures")["sell_price"]


def zones() -> list[dict]:
    """5 個區域；copy_of 的區域 (名單還沒定) 借那一區的敵人 / 素材 / 寶物"""
    raw = _load("zones")["zones"]
    by_id = {z["id"]: z for z in raw}
    out = []
    for z in raw:
        src = by_id.get(z.get("copy_of"), z)
        out.append({**src, **{k: z[k] for k in ("id", "name", "emoji")}, "treasure_zone": src["id"],
                    "borrowed": bool(z.get("copy_of"))})
    return out


def zone_info(zone: int) -> dict:
    """第 zone 區照順序輪的主題 (沒有進度時的預設；一局裡的主題是隨機的，用 run.zone_theme(run, zone))"""
    zs = zones()
    return zs[(zone - 1) % len(zs)]


def zone_by_id(zid: str) -> dict:
    """主題 id ➔ 那個主題的資料 (zones() 的一筆)"""
    return next((z for z in zones() if z["id"] == zid), zones()[0])


def theme_treasures(theme: dict) -> dict:
    """那個主題的寶物 {階級: [(id, 名稱, emoji), ...]}"""
    t = _load("treasures")
    return {r: [tuple(x) for x in lst] for r, lst in t[theme["treasure_zone"]].items()}


def treasures(zone: int) -> dict:
    """{階級: [(id, 名稱, emoji), ...]}"""
    t = _load("treasures")
    return {r: [tuple(x) for x in lst] for r, lst in t[zone_info(zone)["treasure_zone"]].items()}


def fest_treasures(fid: str) -> dict:
    """活動寶物 {階級: [(id, 名稱, emoji), ...]} (只有 SSR / UR / LR)"""
    return {r: [tuple(x) for x in lst] for r, lst in (fests().get(fid, {}).get("treasures") or {}).items()}


def treasure_info(tid: str) -> dict | None:
    """寶物 id ➔ {id, name, emoji, rarity, zone_key, desc}；活動寶物的 zone_key = "fest:<活動 id>"；desc = 第 4 欄的說明 (沒寫 = 空字串)"""
    for zkey, by_r in _load("treasures").items():
        if zkey == "sell_price":
            continue
        for r, lst in by_r.items():
            for x in lst:
                if x[0] == tid:
                    return {"id": x[0], "name": x[1], "emoji": x[2], "rarity": r, "zone_key": zkey, "desc": x[3] if len(x) > 3 else ""}
    for fid in fests():
        for r, lst in fest_treasures(fid).items():
            for x in lst:
                if x[0] == tid:
                    return {"id": x[0], "name": x[1], "emoji": x[2], "rarity": r, "zone_key": f"fest:{fid}", "desc": x[3] if len(x) > 3 else ""}
    return None


def characters() -> dict:
    """角色檔 (Characters/) ➔ {id: {name, emoji, rarities, class, base}}；沒有 ura_class 的角色不能出征"""
    if "characters" not in _cache:   # 2026-12-22：以前每次呼叫都重讀全部角色檔 (單卡詳情、選隊、每場戰鬥都會用到)；回傳的不要改
        from Utils.character_data import load_characters
        out = {}
        for cid, c in load_characters().items():
            if not c.get("ura_class"):
                continue
            out[cid] = {"name": c["name"], "emoji": c.get("emoji", "🎴"), "rarities": list(c["gacha"]["rarities"]),
                        "class": c["ura_class"], "base": dict(c["base_stats"]), "spell_name": c["special_powers"]["name"]}
        _cache["characters"] = out
    return _cache["characters"]

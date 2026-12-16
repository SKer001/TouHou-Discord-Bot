"""
🎰 卡池定義與卡池成員 (抽卡 Cog 與稱號 (卡池收集) 共用，所以放在 Utils 不放在 Cog 裡)
"""
import time

from Utils.character_data import load_categories
from Utils.config import SHOW_UNRELEASED

# 🎰 卡池依代數劃分：每個卡池包含哪些 Characters/ 分類資料夾
#    新增卡池 ➔ 在這裡加一筆，並把角色檔放進對應資料夾即可
#    (卡池收集稱號是一個卡池兩個，新卡池要在 Database/title_data.py 補稱號)
#    event_only = 平常不能抽，只有活動檔寫了 gacha.pool {"from": 這個卡池} 的活動進行中才能從「🎪 活動限定卡池」抽
#      (2026-11-22 使用者定案：一般池只給舊作；卡池分類、保底、收集稱號、卡冊篩選都照這個卡池，不變)
#    released = False ➔ 🙈 未公開：.env 沒開 SHOW_UNRELEASED (Utils/config.py) 時整個當作不存在
#      (GACHA_POOLS 不含它；它的資料夾的角色不會出現在圖鑑、卡池、稱號、名片選單、裏世界)。
#      要公開 ➔ 把那一筆的 "released": False 刪掉 (或改成 True)。沒寫 = 已公開
ALL_GACHA_POOLS = {
    "classic": {"name": "📜 舊作卡池", "desc": "主要主角 + TH01 ~ TH05", "folders": ["Main", "TH01", "TH02", "TH03", "TH04", "TH05"]},
    "th06":    {"name": "🔴 紅魔鄉卡池", "desc": "TH06 東方紅魔鄉", "folders": ["TH06"], "event_only": True},   # 紅霧異變期間開放
    "th07":    {"name": "🌸 妖妖夢卡池", "desc": "TH07 東方妖妖夢 (+ TH07.5 萃香)", "folders": ["TH07"], "event_only": True, "released": False},   # 春雪異變期間開放 (活動之後再設計)
    "th08":    {"name": "🌕 永夜抄卡池", "desc": "TH08 東方永夜抄", "folders": ["TH08"], "event_only": True, "released": False},   # 🌙 永夜異變期間開放 (Events/th08_endless_night.json)
    "th09":    {"name": "🌻 花映塚卡池", "desc": "TH09 東方花映塚", "folders": ["TH09"], "event_only": True, "released": False},   # 花映塚的活動期間開放 (活動之後再設計)
    "th10":    {"name": "🍁 風神錄卡池", "desc": "TH10 東方風神錄 (+ TH10.5 衣玖、天子)", "folders": ["TH10"], "event_only": True, "released": False},   # 風神錄的活動期間開放 (活動之後再設計)
    # TH11～TH19 (2026-12-10 統整設計、使用者授權；照代數排 = 每週輪換的順序)：各代的活動期間開放 (活動之後再設計)
    "th11":    {"name": "🌋 地靈殿卡池", "desc": "TH11 東方地靈殿", "folders": ["TH11"], "event_only": True, "released": False},
    "th12":    {"name": "🛸 星蓮船卡池", "desc": "TH12 東方星蓮船 (+ TH12.5 姬海棠果、TH12.8 光之三妖精)", "folders": ["TH12"], "event_only": True, "released": False},
    "th13":    {"name": "🏛️ 神靈廟卡池", "desc": "TH13 東方神靈廟 (+ TH13.5 秦心)", "folders": ["TH13"], "event_only": True, "released": False},
    "th14":    {"name": "🏯 輝針城卡池", "desc": "TH14 東方輝針城 + TH14.5 東方深秘錄", "folders": ["TH14"], "event_only": True, "released": False},
    "th15":    {"name": "🌏 紺珠傳卡池", "desc": "TH15 東方紺珠傳 (+ TH15.5 依神女苑、依神紫苑)", "folders": ["TH15"], "event_only": True, "released": False},
    "th16":    {"name": "⭐ 天空璋卡池", "desc": "TH16 東方天空璋", "folders": ["TH16"], "event_only": True, "released": False},
    "th17":    {"name": "🌪️ 鬼形獸卡池", "desc": "TH17 東方鬼形獸 (+ TH17.5 饕餮尤魔)", "folders": ["TH17"], "event_only": True, "released": False},
    "th18":    {"name": "🐲 虹龍洞卡池", "desc": "TH18 東方虹龍洞", "folders": ["TH18"], "event_only": True, "released": False},
    "th19":    {"name": "🐗 獸王園卡池", "desc": "TH19 東方獸王園", "folders": ["TH19"], "event_only": True, "released": False},
}

# 對外一律用這個：公開的卡池 (開了 SHOW_UNRELEASED 就是全部)。完整定義只有判斷「哪些資料夾要藏」時才看 ALL_GACHA_POOLS
GACHA_POOLS = {key: pool for key, pool in ALL_GACHA_POOLS.items() if SHOW_UNRELEASED or pool.get("released", True)}


def hidden_folders() -> frozenset:
    """🙈 未公開卡池的角色資料夾 (Utils.character_data.load_categories 會跳過)；也屬於公開卡池的資料夾不藏"""
    shown = {folder for pool in GACHA_POOLS.values() for folder in pool["folders"]}
    return frozenset(folder for key, pool in ALL_GACHA_POOLS.items() if key not in GACHA_POOLS
                     for folder in pool["folders"] if folder not in shown)


def load_gacha_pool() -> dict:
    """
    從 Characters/ 讀取 gacha.enabled 的角色：
    {"角色id": {"name", "emoji", "uuid", "rarities", "titles", "pool"}, ...}
    """
    folder_to_pool = {folder: key for key, pool in GACHA_POOLS.items() for folder in pool["folders"]}
    result = {}
    for folder, category in load_categories().items():
        pool_key = folder_to_pool.get(folder)
        for char in category["characters"]:
            gacha = char["gacha"]
            if pool_key is None or not gacha.get("enabled"):
                continue
            result[char["id"]] = {
                "name": char["name"],
                "emoji": char["emoji"],
                "uuid": gacha["uuid"],
                "rarities": gacha["rarities"],
                "titles": gacha["titles"],
                "pool": pool_key,
                "profile_title": char.get("profile", {}).get("title", ""),   # 角色稱號 (推角稱號的說明用)
            }
    return result


_MEMBERS_TTL = 60   # 秒 (稱號每次看資料卡、每 10 分鐘的通知都會用到，不要每次都讀角色檔)
_members, _members_at = None, 0.0


def pool_members() -> dict:
    """{卡池: {角色id: [階級, ...]}} (60 秒快取)"""
    global _members, _members_at
    if _members is None or time.monotonic() - _members_at > _MEMBERS_TTL:
        members = {key: {} for key in GACHA_POOLS}
        for cid, info in load_gacha_pool().items():
            members[info["pool"]][cid] = list(info["rarities"])
        _members, _members_at = members, time.monotonic()
    return _members


def collection_stats(owned: set) -> dict:
    """
    卡池收集稱號用的統計 (owned = 卡冊現在有的 {(角色id, 階級)})：
    pool_chars:<卡池> / pool_cards:<卡池> = 1 (角色到齊 / 全卡收集) 或 0；all_cards = 所有卡池都全卡收集
    """
    chars = {c for c, _ in owned}
    stats = {}
    for key, members in pool_members().items():
        stats[f"pool_chars:{key}"] = int(bool(members) and all(c in chars for c in members))
        stats[f"pool_cards:{key}"] = int(bool(members) and all((c, r) in owned for c, rs in members.items() for r in rs))
    stats["all_cards"] = int(all(stats[f"pool_cards:{key}"] for key in GACHA_POOLS))
    return stats


def oshi_stats(counts: dict) -> dict:
    """推角稱號用的統計 (counts = 收藏冊現在每位角色有幾個階級有完美卡 {角色id: 階級數})：oshi:<卡池>:<角色id> = 階級數"""
    return {f"oshi:{pool}:{cid}": counts.get(cid, 0) for pool, members in pool_members().items() for cid in members}

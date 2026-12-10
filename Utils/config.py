"""
⚙️ 共用設定 (從 .env 讀取)

.env 需要：
  ADMIN_IDS=403895664666214400            # 管理員的 Discord 使用者 ID，多位用逗號分隔
  SHOW_UNRELEASED=1                       # (選填) 開發用：看得到還沒公開的卡池 (Utils/gacha_pools.py 裡 "released": False 的)；正式機器人不要設
  EVENT_ROTATION_START=off                # (選填) 蓋過下面的 EVENT_ROTATION_START_DEFAULT (週一的日期 YYYY-MM-DD 或 off；不是週一當作沒填)
"""
import os
from dotenv import load_dotenv

load_dotenv()


def _parse_ids(raw: str | None) -> frozenset[int]:
    ids = set()
    for part in (raw or "").split(","):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return frozenset(ids)


ADMIN_IDS = _parse_ids(os.getenv("ADMIN_IDS"))
if not ADMIN_IDS:
    print("⚠️ [Config] .env 沒有設定 ADMIN_IDS，所有管理員指令都將無法使用")


def _parse_flag(raw: str | None) -> bool:
    return (raw or "").strip().lower() in ("1", "true", "yes", "on")


# 🙈 未公開卡池開關：沒開 (預設) 時，Utils/gacha_pools.py 裡 "released": False 的卡池整個當作不存在
#    (圖鑑、卡池、稱號、名片選單、裏世界都看不到它的角色)；開發時在 .env 寫 SHOW_UNRELEASED=1
#    測試 (tests/) 與 tools/botcli.py 自己會預設打開
SHOW_UNRELEASED = _parse_flag(os.getenv("SHOW_UNRELEASED"))


# 🗓️ 活動每週輪換從哪一週開始 (2026-12-10 使用者定案，規則見 Database/event_rotation.py)
#    台灣時間日期 YYYY-MM-DD，會對齊到那週的週一 00:00；None = 還沒開始輪換 (照舊：auto_start 的活動沒有紀錄就一直進行)
#    ⚠️ 要等妖妖夢 + 春雪一起上線時才填 (填下一個週一，一定要週一、不是週一當作沒填 ➔ 上線那週紅霧照舊、週一換成春雪)；.env 的 EVENT_ROTATION_START 可以蓋過 (off = 不輪換)
EVENT_ROTATION_START_DEFAULT = None


def _parse_rotation_start(raw: str | None, default: str | None) -> str | None:
    from datetime import datetime
    value = default if raw is None else raw.strip()
    if not value or value.lower() in ("off", "none", "0", "false"):
        return None
    try:
        day = datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        print(f"⚠️ [Config] EVENT_ROTATION_START 看不懂「{value}」(要寫 YYYY-MM-DD)，先不輪換")
        return None
    if day.weekday() != 0:   # 2026-12-10 使用者定案：不是週一當作沒填 (往前對齊會讓輪換一推上去就開始、馬上清道具)
        print(f"⚠️ [Config] EVENT_ROTATION_START「{value}」不是週一，先不輪換 (要填輪換開始那天的週一)")
        return None
    return value


EVENT_ROTATION_START = _parse_rotation_start(os.getenv("EVENT_ROTATION_START"), EVENT_ROTATION_START_DEFAULT)


def is_admin(user) -> bool:
    """user 可以是 discord.User / Member 或使用者 ID"""
    return getattr(user, "id", user) in ADMIN_IDS

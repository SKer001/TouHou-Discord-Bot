"""
🧪 執行全部測試：python tests/run_all.py [同時跑幾支，預設 8；1 = 一支一支跑]

- 每個 test_*.py 都在獨立的子行程中執行，資料庫一律使用暫存資料夾 (絕不碰真實的 Users.db / Item.db)
- 測試用真實的 discord.py 物件 + 假的 Interaction，不會連上 Discord
- 執行前後會比對 Database/*.db 的 sha256，確認真實資料庫沒有被改動
"""
import glob
import hashlib
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS_DIR)


def db_hashes() -> dict:
    return {
        path: hashlib.sha256(open(path, "rb").read()).hexdigest()
        for path in glob.glob(os.path.join(ROOT, "Database", "*.db"))
    }


def main() -> int:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    env.setdefault("SHOW_UNRELEASED", "1")   # 🙈 測試預設看得到未公開卡池 (沒開的樣子由 test_unreleased.py 另開子行程檢查)
    env.setdefault("EVENT_ROTATION_START", "off")   # 🗓️ 一般測試照「輪換前」的規則 (紅霧 auto_start 一直進行)；輪換由 test_event_rotation.py 自己開
    before = db_hashes()
    total_pass = total_fail = 0
    broken = []

    def run(path: str):
        return subprocess.run([sys.executable, path], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")

    jobs = int(sys.argv[1]) if len(sys.argv) > 1 else min(8, os.cpu_count() or 1)
    paths = sorted(glob.glob(os.path.join(TESTS_DIR, "test_*.py")))
    with ThreadPoolExecutor(max(1, jobs)) as pool:   # 每支都是獨立子行程 + 暫存資料庫，可以同時跑 (2026-12-22：10 分鐘以上 ➔ 約 4 分鐘)
        futures = {p: pool.submit(run, p) for p in sorted(paths, key=os.path.getsize, reverse=True)}   # 大的先跑；結果照檔名印

    for path in paths:
        name = os.path.basename(path)
        proc = futures[path].result()
        output = proc.stdout + proc.stderr
        match = re.search(r"passed (\d+), failed (\d+)", output)
        if proc.returncode != 0 or not match:
            broken.append(name)
            print(f"💥 {name} 執行失敗\n{output[-2000:]}")
            continue
        passed, failed = int(match.group(1)), int(match.group(2))
        total_pass += passed
        total_fail += failed
        mark = "✅" if failed == 0 else "❌"
        print(f"{mark} {name}: passed {passed}, failed {failed}")
        for line in output.splitlines():
            if line.startswith("FAIL:"):
                print(f"    {line}")

    if db_hashes() != before:
        print("🚨 真實資料庫在測試期間被改動了！請檢查測試是否有把 DB_PATH 指到暫存資料夾。")
        broken.append("database-guard")

    print(f"\n總計 passed {total_pass}, failed {total_fail}" + (f"，執行失敗：{broken}" if broken else ""))
    return 0 if total_fail == 0 and not broken else 1


if __name__ == "__main__":
    sys.exit(main())

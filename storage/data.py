"""
数据存储管理
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger("qq-bot.storage")

DEFAULT_DATA = {
    "warns": {},
    "stats": {
        "messages": {},
        "members": {"join": [], "leave": []},
    },
    "settings": {},
}


class DataStore:
    def __init__(self, data_path: str):
        self.path = Path(data_path)
        self.data: dict = DEFAULT_DATA.copy()
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                logger.info(f"数据已加载: {self.path}")
            except Exception as e:
                logger.error(f"加载数据失败: {e}")
                self.data = DEFAULT_DATA.copy()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存数据失败: {e}")

    def get_warn(self, user_id: str, group_id: str) -> dict:
        key = f"{group_id}:{user_id}"
        return self.data.get("warns", {}).get(key, {"count": 0, "reasons": []})

    def add_warn(self, user_id: str, group_id: str, reason: str):
        key = f"{group_id}:{user_id}"
        if "warns" not in self.data:
            self.data["warns"] = {}
        if key not in self.data["warns"]:
            self.data["warns"][key] = {"count": 0, "reasons": [], "group_id": group_id}
        self.data["warns"][key]["count"] += 1
        self.data["warns"][key]["reasons"].append({
            "reason": reason,
            "time": datetime.now().isoformat(),
        })
        self.save()
        return self.data["warns"][key]["count"]

    def clear_warns(self, user_id: str, group_id: str):
        key = f"{group_id}:{user_id}"
        if key in self.data.get("warns", {}):
            del self.data["warns"][key]
            self.save()

    def record_message(self, group_id: str):
        today = datetime.now().strftime("%Y-%m-%d")
        if "stats" not in self.data:
            self.data["stats"] = {"messages": {}, "members": {}}
        if today not in self.data["stats"]["messages"]:
            self.data["stats"]["messages"][today] = {}
        self.data["stats"]["messages"][today][group_id] = \
            self.data["stats"]["messages"][today].get(group_id, 0) + 1
        self.save()

    def get_daily_stats(self, group_id: Optional[str] = None) -> dict:
        today = datetime.now().strftime("%Y-%m-%d")
        msg_data = self.data.get("stats", {}).get("messages", {}).get(today, {})
        if group_id:
            msg_data = {k: v for k, v in msg_data.items() if k == str(group_id)}
        return {"date": today, "messages": msg_data}

    def get_warn_list(self, group_id: str = None) -> dict:
        warns = self.data.get("warns", {})
        if group_id:
            warns = {k: v for k, v in warns.items() if v.get("group_id") == str(group_id)}
        return warns

"""
消息统计处理器
"""
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger("qq-bot.handler.stats")


class StatsHandler:
    def __init__(self, config: dict, data: dict, client):
        self.config = config
        self.data = data
        self.client = client

    async def can_handle(self, event: dict) -> bool:
        post_type = event.get("post_type")
        if post_type != "message":
            return False
        message_type = event.get("message_type")
        return message_type == "group"

    async def handle(self, event: dict):
        stats_cfg = self.config.get("stats", {})
        if not stats_cfg.get("track_messages", True):
            return
        
        group_id = str(event.get("group_id", ""))
        today = datetime.now().strftime("%Y-%m-%d")
        
        if today not in self.data["stats"]["messages"]:
            self.data["stats"]["messages"][today] = {}
        self.data["stats"]["messages"][today][group_id] = self.data["stats"]["messages"][today].get(group_id, 0) + 1
        self.save()

    def get_daily_stats(self, group_id: str = None) -> dict:
        today = datetime.now().strftime("%Y-%m-%d")
        msg_data = self.data["stats"]["messages"].get(today, {})
        if group_id:
            msg_data = {k: v for k, v in msg_data.items() if k == group_id}
        return {"date": today, "messages": msg_data}

    def save(self):
        import json
        from pathlib import Path
        from bot import DATA_PATH
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        logger.info(f"[Stats] 数据已保存: messages={len(self.data.get('stats', {}).get('messages', {}))}")

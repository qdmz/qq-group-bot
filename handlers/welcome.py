"""
入群欢迎处理器
"""
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger("qq-bot.handler.welcome")


class WelcomeHandler:
    def __init__(self, config: dict, data: dict, client):
        self.config = config
        self.data = data
        self.client = client

    async def can_handle(self, event: dict) -> bool:
        post_type = event.get("post_type")
        if post_type != "notice":
            return False
        return event.get("notice_type") in ("group_increase", "group_decrease")

    async def handle(self, event: dict):
        group_id = str(event.get("group_id", ""))
        notice_type = event.get("notice_type")
        
        if not self._is_group_enabled(group_id):
            return

        if notice_type == "group_increase":
            await self._handle_welcome(event)
        elif notice_type == "group_decrease":
            await self._handle_leave(event)

    async def _handle_welcome(self, event: dict):
        group_id = str(event.get("group_id"))
        user_id = str(event.get("user_id"))
        
        welcome_cfg = self.config.get("welcome", {})
        message_template = welcome_cfg.get("default_message", "欢迎 {nickname} 加入群聊！")
        
        user_info = await self.client.get_group_member_info(group_id, user_id)
        nickname = (user_info.get("data") or {}).get("card") or (user_info.get("data") or {}).get("nickname", "新朋友")
        
        message = message_template.format(nickname=nickname)
        
        if welcome_cfg.get("enable_at", True):
            message = f"[CQ:at,qq={user_id}] {message}"
        
        result = await self.client.send_group_msg(group_id, message)
        logger.info(f"发送欢迎消息到群 {group_id}: {result}")

    async def _handle_leave(self, event: dict):
        group_id = str(event.get("group_id"))
        user_id = str(event.get("user_id"))
        
        today = datetime.now().strftime("%Y-%m-%d")
        if today not in self.data["stats"]["members"]:
            self.data["stats"]["members"][today] = {"join": [], "leave": []}
        self.data["stats"]["members"][today]["leave"].append(user_id)
        self.save()

    def _is_group_enabled(self, group_id: str) -> bool:
        for g in self.config.get("groups", []):
            if str(g.get("group_id", "")) == group_id:
                return g.get("welcome_enabled", True)
        return False

    def save(self):
        import json
        from pathlib import Path
        from bot import DATA_PATH
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

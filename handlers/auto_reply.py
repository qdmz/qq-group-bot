"""
自动回复处理器
"""
import logging
import re
from datetime import datetime
from typing import Optional

logger = logging.getLogger("qq-bot.handler.auto_reply")


class AutoReplyHandler:
    def __init__(self, config: dict, data: dict, client):
        self.config = config
        self.data = data
        self.client = client
        self.rules = config.get("auto_reply", {}).get("rules", [])

    async def can_handle(self, event: dict) -> bool:
        post_type = event.get("post_type")
        if post_type != "message":
            return False
        message_type = event.get("message_type")
        return message_type == "group"

    async def handle(self, event: dict):
        group_id = str(event.get("group_id", ""))
        if not self._is_group_enabled(group_id):
            return

        message = event.get("raw_message", "").strip()
        if not message:
            return

        # 如果消息以 "/" 开头，尝试匹配命令
        reply = self._match_reply(message)
        if reply:
            await self.client.send_group_msg(group_id, reply)
            logger.debug(f"自动回复: {message} -> {reply}")

    def _match_reply(self, message: str) -> Optional[str]:
        message_lower = message.lower()
        
        for rule in self.rules:
            keywords = [kw.lower() for kw in rule.get("keywords", [])]
            for kw in keywords:
                if kw in message_lower:
                    reply = rule.get("reply", "")
                    # 替换变量
                    reply = reply.replace("{time}", datetime.now().strftime("%Y-%m-%d %H:%M"))
                    reply = reply.replace("{date}", datetime.now().strftime("%Y-%m-%d"))
                    reply = reply.replace("{nickname}", "朋友")
                    return reply
        
        # 回退回复
        fallback = self.config.get("auto_reply", {}).get("fallback_reply")
        if fallback:
            return fallback
        return None

    def _is_group_enabled(self, group_id: str) -> bool:
        for g in self.config.get("groups", []):
            if str(g.get("group_id", "")) == group_id:
                return g.get("auto_reply_enabled", True)
        return False

"""
违规管理处理器（手动触发 / 辅助功能）
"""
import logging
from typing import Optional

logger = logging.getLogger("qq-bot.handler.moderation")


class ModerationHandler:
    def __init__(self, config: dict, data: dict, client):
        self.config = config
        self.data = data
        self.client = client

    async def can_handle(self, event: dict) -> bool:
        # moderation 主要作为工具类，由其他handler或主动调用
        return False

    async def handle(self, event: dict):
        pass

    async def warn_user(self, group_id: str, user_id: str, reason: str, notify: bool = True):
        """手动警告用户"""
        from handlers.keyword_filter import KeywordFilterHandler
        handler = KeywordFilterHandler(self.config, self.data, self.client)
        handler._add_warn(user_id, group_id, f"管理员警告: {reason}")
        count = handler._get_warn_count(user_id, group_id)
        
        if notify:
            await self.client.send_group_msg(
                group_id,
                f"⚠️ 用户 {user_id} 已被警告（第 {count} 次），原因：{reason}"
            )
        return count

    async def mute_user(self, group_id: str, user_id: str, duration: int = 600, notify: bool = True):
        """禁言用户"""
        await self.client.set_group_ban(group_id, user_id, duration)
        if notify:
            await self.client.send_group_msg(
                group_id,
                f"🔇 用户 {user_id} 已被禁言 {duration//60} 分钟"
            )

    async def kick_user(self, group_id: str, user_id: str, notify: bool = True):
        """踢出用户"""
        await self.client.set_group_kick(group_id, user_id)
        if notify:
            await self.client.send_group_msg(
                group_id,
                f"🚫 用户 {user_id} 已被踢出群聊"
            )

"""
关键词过滤处理器
"""
import logging
import re
from datetime import datetime
from typing import List, Optional

logger = logging.getLogger("qq-bot.handler.keyword_filter")


class KeywordFilterHandler:
    def __init__(self, config: dict, data: dict, client):
        self.config = config
        self.data = data
        self.client = client
        self.keywords: List[str] = [k.lower() for k in config.get("keywords", [])]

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

        raw_message = event.get("raw_message", "")
        message = raw_message.lower()
        user_id = str(event.get("user_id", ""))
        sender = event.get("sender", {})
        is_admin = sender.get("role") in ("owner", "admin")
        
        if is_admin:
            return  # 管理员不受限制

        matched_keywords = [kw for kw in self.keywords if kw in message]
        if not matched_keywords:
            return

        # 命中关键词，执行违规处理
        logger.info(f"群 {group_id} 用户 {user_id} 命中关键词: {matched_keywords}")
        await self._handle_violation(event, matched_keywords)

    async def _handle_violation(self, event: dict, keywords: List[str]):
        group_id = str(event.get("group_id"))
        user_id = str(event.get("user_id"))
        
        mod_cfg = self.config.get("moderation", {})
        
        # 记录警告
        self._add_warn(user_id, group_id, f"命中关键词: {', '.join(keywords)}")
        warn_count = self._get_warn_count(user_id, group_id)
        
        notify = mod_cfg.get("notify_group", True)
        mute_duration = mod_cfg.get("mute_duration", 600)
        auto_kick = mod_cfg.get("auto_kick_after_warns", 3)
        
        # 禁言
        await self.client.set_group_ban(group_id, user_id, mute_duration)
        
        if notify:
            msg = f"⚠️ 警告：用户 {user_id} 因发送违规内容被禁言 {mute_duration//60} 分钟（第 {warn_count} 次违规）"
            if auto_kick > 0 and warn_count >= auto_kick:
                msg += f"，已达到 {auto_kick} 次警告，即将踢出群聊！"
            await self.client.send_group_msg(group_id, msg)
        
        # 踢出检查
        if auto_kick > 0 and warn_count >= auto_kick:
            await self.client.set_group_kick(group_id, user_id)
            if notify:
                await self.client.send_group_msg(group_id, f"🚫 用户 {user_id} 因累计 {auto_kick} 次违规已被踢出群聊。")
            # 清除警告记录
            self._clear_warns(user_id, group_id)

    def _add_warn(self, user_id: str, group_id: str, reason: str):
        key = f"{group_id}:{user_id}"
        if key not in self.data["warns"]:
            self.data["warns"][key] = {"count": 0, "reasons": [], "group_id": group_id}
        self.data["warns"][key]["count"] += 1
        self.data["warns"][key]["reasons"].append({
            "reason": reason,
            "time": datetime.now().isoformat(),
        })
        logger.info(f"记录警告: 用户={user_id} 群={group_id} 原因={reason} 总次数={self.data['warns'][key]['count']}")
        self.save()

    def _get_warn_count(self, user_id: str, group_id: str) -> int:
        key = f"{group_id}:{user_id}"
        return self.data["warns"].get(key, {}).get("count", 0)

    def _clear_warns(self, user_id: str, group_id: str):
        key = f"{group_id}:{user_id}"
        if key in self.data["warns"]:
            del self.data["warns"][key]
        self.save()

    def _is_group_enabled(self, group_id: str) -> bool:
        for g in self.config.get("groups", []):
            if str(g.get("group_id", "")) == group_id:
                return g.get("keyword_filter_enabled", True)
        return False

    def save(self):
        import json
        from pathlib import Path
        from bot import DATA_PATH
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        logger.info(f"数据已保存: warns={len(self.data.get('warns', {}))} 条")

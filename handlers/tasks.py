"""
定时任务处理器
"""
import asyncio
import logging
from datetime import datetime, time as dtime
from typing import Optional

logger = logging.getLogger("qq-bot.handler.tasks")


class TaskHandler:
    def __init__(self, config: dict, data: dict, client):
        self.config = config
        self.data = data
        self.client = client
        self.running = False
        self.task: Optional[asyncio.Task] = None

    async def can_handle(self, event: dict) -> bool:
        return False

    async def handle(self, event: dict):
        pass

    async def start(self):
        """启动后台异步定时任务"""
        if self.running:
            return
        self.running = True
        self.task = asyncio.create_task(self._run_loop())
        logger.info("定时任务后台循环已启动")

    async def stop(self):
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

    async def _run_loop(self):
        """每分钟检查一次是否有需要执行的任务"""
        sent_today = set()  # 防止一天内重复发送
        
        while self.running:
            try:
                now = datetime.now()
                current_time = now.strftime("%H:%M")
                current_date = now.strftime("%Y-%m-%d")
                
                tasks = self.config.get("tasks", [])
                for task in tasks:
                    if not task.get("enabled", True):
                        continue
                    
                    name = task.get("name", "未命名任务")
                    cron_expr = task.get("cron", "")
                    message = task.get("message", "")
                    groups = task.get("groups", [])
                    
                    if not cron_expr or not message:
                        continue
                    
                    # 检查是否匹配当前时间
                    task_time = self._parse_time(cron_expr)
                    if task_time != current_time:
                        continue
                    
                    # 检查今天是否已发送
                    task_key = f"{current_date}:{name}"
                    if task_key in sent_today:
                        continue
                    sent_today.add(task_key)
                    
                    # 发送消息
                    await self._send_messages(groups, message, name)
                
                # 清理过期的发送记录
                if len(sent_today) > 100:
                    sent_today.clear()
                
                await asyncio.sleep(60)  # 每分钟检查一次
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.error(f"定时任务循环出错: {e}")
                await asyncio.sleep(60)

    def _parse_time(self, cron_expr: str) -> str:
        """简易cron解析，返回 HH:MM"""
        parts = cron_expr.strip().split()
        if len(parts) >= 2:
            minute = parts[0].zfill(2)
            hour = parts[1].zfill(2)
            return f"{hour}:{minute}"
        return "08:00"

    async def _send_messages(self, groups: list, message: str, task_name: str):
        if not groups:
            groups = [g.get("group_id") for g in self.config.get("groups", [])]
        
        for group_id in groups:
            try:
                await self.client.send_group_msg(str(group_id), f"[定时任务: {task_name}]\n{message}")
                logger.info(f"定时任务 [{task_name}] 已发送到群 {group_id}")
            except Exception as e:
                logger.error(f"定时任务 [{task_name}] 发送到群 {group_id} 失败: {e}")

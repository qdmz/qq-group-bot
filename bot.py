"""
QQ Group Management Bot - 主程序
基于 go-cqhttp HTTP API + Webhook
"""
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx
import yaml
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

# 初始化日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("qq-bot")

app = FastAPI(title="QQ Group Bot")

# 全局配置
CONFIG_PATH = Path(__file__).parent / "config.yaml"
DATA_PATH = Path(__file__).parent / "storage" / "data.json"

config: dict = {}
data_store: dict = {
    "warns": {},        # {user_id: {"count": int, "reasons": []}}
    "stats": {
        "messages": {},  # {date: {group_id: count}}
        "members": {},   # {date: {join: [], leave: []}}
    },
    "settings": {},
}


def load_config():
    global config
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    logger.info(f"配置加载完成，包含 {len(config.get('groups', []))} 个群")


def save_data():
    """保存数据到文件"""
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data_store, f, ensure_ascii=False, indent=2)


def load_data():
    global data_store
    if DATA_PATH.exists():
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            data_store = json.load(f)
    else:
        save_data()


# ============== OneBot API 客户端 ==============
class OneBotClient:
    def __init__(self, base_url: str, access_token: str = ""):
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token
        self.headers = {}
        if access_token:
            self.headers["Authorization"] = f"Bearer {access_token}"

    async def call(self, endpoint: str, payload: dict = None) -> dict:
        url = f"{self.base_url}/{endpoint}"
        async with httpx.AsyncClient() as client:
            try:
                if payload:
                    resp = await client.post(url, json=payload, headers=self.headers, timeout=10.0)
                else:
                    resp = await client.get(url, headers=self.headers, timeout=10.0)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                logger.error(f"API 调用失败 {url}: {e}")
                return {"status": "failed", "message": str(e)}

    async def send_group_msg(self, group_id: str, message: str, auto_escape: bool = False):
        """发送群消息"""
        return await self.call("send_group_msg", {
            "group_id": int(group_id),
            "message": message,
            "auto_escape": auto_escape,
        })

    async def send_private_msg(self, user_id: str, message: str):
        """发送私聊消息"""
        return await self.call("send_private_msg", {
            "user_id": int(user_id),
            "message": message,
        })

    async def set_group_ban(self, group_id: str, user_id: str, duration: int):
        """禁言用户（duration单位：秒，0=解除禁言）"""
        return await self.call("set_group_ban", {
            "group_id": int(group_id),
            "user_id": int(user_id),
            "duration": duration,
        })

    async def set_group_kick(self, group_id: str, user_id: str):
        """踢出用户"""
        return await self.call("set_group_kick", {
            "group_id": int(group_id),
            "user_id": int(user_id),
            "reject_add_request": True,
        })

    async def get_group_member_info(self, group_id: str, user_id: str):
        """获取群成员信息"""
        return await self.call("get_group_member_info", {
            "group_id": int(group_id),
            "user_id": int(user_id),
        })


bot_client: Optional[OneBotClient] = None


def get_client() -> OneBotClient:
    global bot_client
    if bot_client is None:
        cfg = config.get("go_cqhttp", {})
        bot_client = OneBotClient(
            base_url=cfg.get("base_url", "http://127.0.0.1:5700"),
            access_token=cfg.get("access_token", ""),
        )
    return bot_client


# ============== Handler 模块 ==============
from handlers import auto_reply, keyword_filter, welcome, moderation, tasks, stats

# 注册处理器
handlers_registry = []


def register_handlers():
    """注册所有消息处理器"""
    global handlers_registry
    handlers_registry = [
        welcome.WelcomeHandler,
        keyword_filter.KeywordFilterHandler,
        auto_reply.AutoReplyHandler,
        moderation.ModerationHandler,
        stats.StatsHandler,
    ]
    logger.info(f"已注册 {len(handlers_registry)} 个消息处理器")


async def dispatch(event: dict):
    """分发事件到所有处理器"""
    if not handlers_registry:
        register_handlers()
    
    for handler_cls in handlers_registry:
        handler = handler_cls(config, data_store, get_client())
        if await handler.can_handle(event):
            await handler.handle(event)


# ============== Webhook 路由 ==============
@app.post("/")
async def webhook(request: Request):
    """go-cqhttp Webhook 入口"""
    try:
        event = await request.json()
        logger.info(f"收到事件: {event.get('post_type', 'unknown')} - {event.get('sub_type', '')}")
        
        post_type = event.get("post_type")
        if post_type == "message":
            await dispatch(event)
        elif post_type == "notice":
            await dispatch(event)
        elif post_type == "request":
            await dispatch(event)
        
        return JSONResponse({"status": "ok"})
    except Exception as e:
        logger.error(f"处理事件出错: {e}", exc_info=True)
        return JSONResponse({"status": "error", "message": str(e)})


@app.get("/")
async def health():
    return {"status": "running", "service": "qq-group-bot"}


# ============== 启动入口 ==============
@app.on_event("startup")
async def startup():
    load_config()
    load_data()
    register_handlers()
    
    # 启动定时任务
    task_handler = tasks.TaskHandler(config, data_store, get_client())
    await task_handler.start()
    
    logger.info("QQ Group Bot 启动完成！")


@app.on_event("shutdown")
async def shutdown():
    save_data()
    logger.info("QQ Group Bot 已关闭，数据已保存。")


if __name__ == "__main__":
    import uvicorn
    load_config()
    load_data()
    register_handlers()
    port = config.get("server", {}).get("port", 8080)
    logger.info(f"启动服务器，监听端口: {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)

"""
模拟 Webhook 事件测试脚本
在 bot.py 服务器运行后执行，验证各 Handler 逻辑
"""
import asyncio
import json
import time
import httpx

BASE_URL = "http://127.0.0.1:8083"

# 模拟事件
test_events = [
    # 1. 入群欢迎
    {
        "post_type": "notice",
        "notice_type": "group_increase",
        "group_id": 123456789,
        "user_id": 111111111,
        "operator_id": 111111111,
        "time": int(time.time()),
    },
    # 2. 自动回复 - 你好
    {
        "post_type": "message",
        "message_type": "group",
        "group_id": 123456789,
        "user_id": 222222222,
        "raw_message": "你好",
        "sender": {"nickname": "测试用户", "role": "member"},
        "time": int(time.time()),
    },
    # 3. 自动回复 - 时间
    {
        "post_type": "message",
        "message_type": "group",
        "group_id": 123456789,
        "user_id": 222222222,
        "raw_message": "现在几点了",
        "sender": {"nickname": "测试用户", "role": "member"},
        "time": int(time.time()),
    },
    # 4. 关键词过滤 - 违规词
    {
        "post_type": "message",
        "message_type": "group",
        "group_id": 123456789,
        "user_id": 333333333,
        "raw_message": "点击这里刷单赚钱",
        "sender": {"nickname": "坏蛋", "role": "member"},
        "time": int(time.time()),
    },
    # 5. 关键词过滤 - 广告
    {
        "post_type": "message",
        "message_type": "group",
        "group_id": 123456789,
        "user_id": 333333333,
        "raw_message": "加我微信，免费领礼品",
        "sender": {"nickname": "坏蛋", "role": "member"},
        "time": int(time.time()),
    },
    # 6. 管理员发言不受过滤
    {
        "post_type": "message",
        "message_type": "group",
        "group_id": 123456789,
        "user_id": 444444444,
        "raw_message": "刷单赚钱",
        "sender": {"nickname": "群主", "role": "owner"},
        "time": int(time.time()),
    },
    # 7. 离群欢迎
    {
        "post_type": "notice",
        "notice_type": "group_decrease",
        "group_id": 123456789,
        "user_id": 222222222,
        "operator_id": 222222222,
        "time": int(time.time()),
    },
]


async def run_tests():
    print("=" * 60)
    print("QQ Group Bot - Webhook 模拟测试")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=5) as client:
        # 检查服务器是否运行
        try:
            resp = await client.get(f"{BASE_URL}/")
            if resp.status_code != 200:
                print("❌ 服务器未正常启动")
                return
            print("✅ 服务器已启动")
        except Exception as e:
            print(f"❌ 无法连接到服务器: {e}")
            print("   请先启动: python3 bot.py")
            return

    print()

    async with httpx.AsyncClient(timeout=5) as client:
        for i, event in enumerate(test_events, 1):
            desc = ""
            if event["post_type"] == "notice":
                desc = f"[{event['notice_type']}]"
            elif event["post_type"] == "message":
                desc = f"[{event['raw_message']}]"

            try:
                resp = await client.post(f"{BASE_URL}/", json=event)
                status = "✅" if resp.json().get("status") == "ok" else "❌"
                print(f"  {i}. {status} Webhook {desc} -> {resp.json()}")
            except Exception as e:
                print(f"  {i}. ❌ Webhook {desc} -> 错误: {e}")

    print()
    print("=" * 60)
    print("测试完成！查看 bot.py 日志以获取详细的处理日志。")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_tests())

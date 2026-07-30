# QQ Group Bot 兴趣群管理机器人

基于 **go-cqhttp + FastAPI** 的 QQ 群管机器人，从零搭建，支持自动回复、关键词过滤、入群欢迎、定时任务、违规禁用/踢人等功能。

## 目录结构

```
qq-group-bot/
├── bot.py                    # 主程序入口
├── config.example.yaml       # 配置示例（复制为 config.yaml）
├── requirements.txt          # Python 依赖
├── handlers/                 # 功能处理器（可扩展）
│   ├── __init__.py
│   ├── welcome.py           # 入群欢迎/离开
│   ├── keyword_filter.py    # 关键词过滤 + 自动禁言/踢人
│   ├── auto_reply.py        # 关键词自动回复
│   ├── moderation.py        # 违规管理（警告/禁言/踢出 命令接口）
│   └── tasks.py             # 定时任务（早安/晚安）
├── storage/
│   ├── __init__.py
│   └── data.py              # 数据存储管理
└── README.md

## 功能特性

1. **入群欢迎**：新人入群自动发送欢迎消息，支持 @mention
2. **关键词过滤**：命中违规词自动禁言并累计警告，达到阈值自动踢出
3. **自动回复**：配置关键词触发自动回复，支持变量替换
4. **定时任务**：基于 cron 表达式发送群公告
5. **消息统计**：每日群消息数统计，成员进退记录
6. **违规管理**：警告、禁言、踢出一体化处理

## 快速开始

### 环境要求
- Python 3.10+
- go-cqhttp（已配置为 HTTP Webhook 模式）

### 第一步：安装 go-cqhttp

访问 https://github.com/Mrs4s/go-cqhttp/releases 下载对应平台版本。

配置 `config.yaml`（go-cqhttp 目录下）：

```yaml
account:
  uin: 你的QQ号
  password: "你的密码"   # 建议使用扫码登录

servers:
  - http:
      host: 0.0.0.0
      port: 5700
      post:
        - - url: "http://127.0.0.1:8080/"  # 指向本程序
          secret: ""
          max_retries: 3
```

启动 go-cqhttp：
```bash
./go-cqhttp -faststart
```

扫码登录后，将 bot 账号拉入你的兴趣群，并在 QQ 群设置中给 bot 设为**管理员**。

### 第二步：部署本机器人

```bash
cd qq-group-bot

# 安装依赖
pip install -r requirements.txt

# 复制配置
cp config.example.yaml config.yaml

# 编辑配置（填入你的群号、关键词、定时任务等）
vim config.yaml

# 启动机器人
python3 bot.py
```

或使用 uvicorn 启动（生产环境推荐）：
```bash
uvicorn bot:app --host 0.0.0.0 --port 8080 --reload
```

### 第三步：测试功能

1. 用一个测试 QQ 号拉 bot 进群
2. 发送测试消息：
   - 发送"你好"看自动回复
   - 发送配置中的违规词看过滤效果
3. 观察日志确认功能正常

## 配置说明

详细配置请参考 `config.example.yaml`，主要配置项：

| 配置项 | 说明 |
|--------|------|
| `go_cqhttp.base_url` | go-cqhttp HTTP API 地址 |
| `groups[].group_id` | QQ群号 |
| `keywords` | 违规关键词列表 |
| `moderation.warn_threshold` | 警告多少次后执行操作 |
| `moderation.mute_duration` | 禁言时长（秒） |
| `moderation.auto_kick_after_warns` | 累计警告多少次后踢出（0=不踢出） |
| `tasks` | 定时任务列表，cron 格式为 `分 时 * *` |
| `auto_reply.rules` | 自动回复规则列表 |

## 扩展开发

Handler 开发标准：
```python
class MyHandler:
    def __init__(self, config, data, client):
        self.config = config
        self.data = data
        self.client = client

    async def can_handle(self, event: dict) -> bool:
        # 返回 True 表示本 handler 处理该事件
        return event.get("post_type") == "message"

    async def handle(self, event: dict):
        # 处理逻辑
        group_id = str(event.get("group_id"))
        await self.client.send_group_msg(group_id, "Hello!")
```

在 `bot.py` 的 `register_handlers()` 中注册你的 handler。

## 数据说明

- 所有数据存储在 `storage/data.json`
- 包含：警告记录、每日消息统计、成员进退记录
- 定时自动备份

## 常见问题

### go-cqhttp 登录失败
- 确保账号开启了设备锁
- 使用 `-faststart` 参数启动
- 首次登录需要扫码，之后会记录 cookies

### Bot 没反应
- 检查 go-cqhttp 是否正常启动并登录
- 检查本程序日志是否有报错
- 确认 bot 在群内且有管理员权限
- 检查 `config.yaml` 中的群号是否正确

### 关键词过滤没生效
- 确认群配置中 `keyword_filter_enabled` 为 true
- 关键词区分大小写，建议先用 test 消息测试
- 管理员不会被过滤

## 进阶功能 TODO

- [ ] 接入 Telegram 管理后台，远程查看统计/修改规则
- [ ] 接入 LLM 实现智能问答/总结
- [ ] 头像/签名违规检测
- [ ] 多群统一管理面板
- [ ] 敏感图片检测（OCR + 内容审核）

## 安全提示

- 妥善保管 go-cqhttp 的 cookies 和 session
- 不要将包含真实账号信息的配置提交到公开仓库
- bot 需要有群管理员权限才能执行禁言/踢人操作

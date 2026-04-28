# Research Agent 使用说明

这是一个基于 OpenClaw 的智能文献检索 Agent 的 MVP 实现。

当前实现重点放在两个部分：

- 一个尽量模块化、便于维护的 FastAPI 后端。
- 一个较薄的 OpenClaw 插件层，用于把后端能力暴露成 `literature_*` 工具。

当前能力包括：

- FastAPI 后端：检索、去重、排序、摘要、综述、导出。
- 模块化文献源客户端：OpenAlex、Semantic Scholar、arXiv。
- MVP 阶段的内存仓库。
- OpenClaw 插件骨架。
- 使用 `uv` 进行 Python 环境与依赖管理。

## 一、单独启动后端

### 1. 创建虚拟环境并安装依赖

```powershell
$env:UV_CACHE_DIR='.uv-cache'
uv venv
uv sync
```

如果 Windows 权限阻止写入 `.uv-cache`，可以改用另一个位于项目目录内的缓存路径：

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv sync
```

### 2. 启动后端

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --port 8000
```

启动成功后，后端默认地址为：

```text
http://127.0.0.1:8000
```

### 3. 验证后端是否可用

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

你应该看到类似结果：

```json
{"status":"ok"}
```

### 4. 直接调用一次检索接口

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/v1/search `
  -ContentType 'application/json; charset=utf-8' `
  -Body '{"query":"multi-agent RAG for medical question answering","year_from":2021,"year_to":2026,"sources":["openalex","semantic_scholar","arxiv"],"limit":20}'
```

### 5. 离线 smoke test

如果你当前不想直接访问真实学术 API，可以启用项目内置的 demo source：

```powershell
$env:APP_ENABLE_DEMO_SOURCE='true'
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --port 8000
```

然后把搜索请求中的 `sources` 改成：

```json
["demo"]
```

## 二、如果你现在还没有任何 OpenClaw 实例，应该怎么做

如果你当前没有正在运行中的 OpenClaw，推荐按下面的顺序来：

```text
先启动本项目后端
再安装 OpenClaw
再启动本地 Gateway
再安装本仓库的本地插件
最后打开 Dashboard 验证工具调用
```

## 三、安装 OpenClaw

根据当前 OpenClaw 官方文档，可以使用官方安装脚本，也可以在你已安装 Node 的情况下直接使用 npm 全局安装。

如果你已经自己管理 Node：

```powershell
npm install -g openclaw@latest
openclaw --version
```

如果你想使用官方 Windows PowerShell 安装方式：

```powershell
iwr -useb https://openclaw.ai/install.ps1 | iex
```

官方文档：

- 安装说明：https://docs.openclaw.ai/install
- 首页快速开始：https://docs.openclaw.ai/

## 四、初始化本地 OpenClaw Gateway

最简单的是先跑一个本地 Gateway：

```powershell
openclaw onboard --mode local
```

如果你想让 OpenClaw 安装并管理后台服务：

```powershell
openclaw onboard --install-daemon
```

一些常用检查命令：

```powershell
openclaw doctor
openclaw gateway status
```

根据当前 OpenClaw 文档，本地 dashboard 默认地址通常是：

```text
http://127.0.0.1:18789/
```

## 五、把本仓库的插件安装到 OpenClaw

在本仓库根目录运行：

```powershell
openclaw plugins install .\openclaw-literature-plugin
```

安装后重启 Gateway：

```powershell
openclaw gateway restart
```

如果你不是以后台服务方式运行 Gateway，而是在前台直接运行，可以直接重新启动：

```powershell
openclaw gateway
```

官方文档：

- 插件系统：https://docs.openclaw.ai/plugins

## 六、配置 OpenClaw 连接本项目后端

OpenClaw 默认读取配置文件：

```text
~/.openclaw/openclaw.json
```

本仓库已经提供了一个可参考的配置模板：

```text
openclaw.config.example.json
```

至少要保证配置中启用了 `literature` 插件，并把它指向本地后端：

```json
{
  "plugins": {
    "entries": {
      "literature": {
        "enabled": true,
        "config": {
          "backendUrl": "http://127.0.0.1:8000"
        }
      }
    }
  }
}
```

插件也支持通过环境变量指定后端地址：

```powershell
$env:LITERATURE_BACKEND_URL='http://127.0.0.1:8000'
```

如果 OpenClaw 和后端都运行在同一台机器上，通常默认的 `http://127.0.0.1:8000` 就够用了。

## 七、同时启动后端和 OpenClaw

### 终端 1：启动后端

```powershell
$env:UV_CACHE_DIR='.uv-cache2'
uv run uvicorn literature_backend.main:app --reload --port 8000
```

### 终端 2：启动 OpenClaw Gateway

```powershell
openclaw gateway
```

### 终端 3：打开 Dashboard

```powershell
openclaw dashboard
```

## 八、如何确认 OpenClaw 已经成功连到后端

先确认后端健康检查可用：

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/health
```

然后在 OpenClaw Dashboard 里发送一条测试消息，例如：

```text
Find papers from 2021 to 2026 about multi-agent RAG for medical question answering, then export the results as Markdown.
```

如果连接正常，OpenClaw 应该会调用这些工具：

- `literature_search`
- `literature_export`

当前插件中已实现的工具有：

- `literature_search`
- `literature_summarize`
- `literature_synthesize`
- `literature_export`

## 九、本地开发时最简单的连接方式

推荐直接采用下面这组本地地址：

```text
本项目后端         -> http://127.0.0.1:8000
OpenClaw Gateway  -> http://127.0.0.1:18789
OpenClaw Dashboard -> http://127.0.0.1:18789/
```

这也是当前最容易排查问题的方式。

## 十、相关项目文档

- `PROJECT.md`：项目完整方案。
- `PROCESS.md`：当前实现进度、已完成和未完成功能。
- `README.md`：英文说明。

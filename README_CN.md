# Nero Translate

Windows 轻量级划词翻译工具。选中文本，按下全局快捷键，翻译结果在鼠标旁弹出。

[特性](#特性) · [快速开始](#快速开始) · [配置](#配置) · [更换模型](#更换翻译模型) · [项目结构](#项目结构) · [English](README.md)

## 特性

- 全局快捷键触发，任意软件中可用
- 无边框悬浮弹窗，不抢焦点，自动关闭
- 系统托盘常驻，低资源占用
- AI 翻译基于本地 llama.cpp，完全离线，启动即用

## 技术栈

| 领域 | 方案 |
|------|------|
| 语言 | Python 3.11+ |
| GUI | PySide6 |
| 系统交互 | pywin32 |
| 本地词典 | ECDICT-SQLITE |
| AI 推理 | llama.cpp (OpenAI 兼容 Server) |
| 包管理 | uv |

## 快速开始

### 1. 放置 llama.cpp 和模型

将 llama.cpp 的全部文件放入 `llama/` 目录，模型文件（`.gguf`）放入 `models/` 目录：

```
NeroTranslate/
├── llama/
│   └── llama-server.exe      # llama.cpp 服务端
├── models/
│   └── xxx.gguf              # 你的翻译模型
```

项目默认配置指向 `llama/llama-server.exe` 和 `models/Hy-MT2-1.8B-Q4_K_M.gguf`，可通过配置文件修改。

### 2. 安装依赖

```bash
uv sync
```

### 3. 运行

```bash
uv run python app.py
```

程序启动后会自动拉起 llama-server，无需手动操作。

### 4. 使用

1. 在任意软件中选中文本
2. 按下 `` Ctrl + ` ``
3. 翻译结果在鼠标附近弹出，5 秒后自动关闭

> 托盘菜单可暂停翻译、关闭软件。

## 配置

配置文件位于 `%APPDATA%/NeroTranslate/config.json`，首次运行自动生成。

```json
{
  "hotkey": "Ctrl+`",
  "auto_close_ms": 5000,
  "translation_enabled": true,
  "ai_endpoint": "http://127.0.0.1:8080/v1",
  "ai_model": "Hy-MT2-1.8B",
  "ai_stream": true,
  "ai_temperature": 0.3,
  "ai_max_tokens": 2048,
  "llama_server_path": "llama/llama-server.exe",
  "llama_model_path": "models/Hy-MT2-1.8B-Q4_K_M.gguf",
  "llama_port": 8080,
  "llama_host": "127.0.0.1",
  "llama_ngl": 99,
  "llama_context_size": 4096
}
```

### 配置项说明

| 配置项 | 说明 |
|--------|------|
| `hotkey` | 全局快捷键，格式 `Ctrl+修饰键+按键` |
| `auto_close_ms` | 弹窗自动关闭时间 (毫秒) |
| `translation_enabled` | 是否启用翻译 |
| `ai_endpoint` | AI API 地址，默认指向本地 llama.cpp |
| `ai_model` | 传给 API 的模型名 |
| `ai_temperature` | 生成温度，翻译建议 0.1~0.3 |
| `ai_stream` | 是否启用流式输出 |

### 更换 llama.cpp 版本

编辑 `config.json`，修改 `llama_server_path`：
```json
"llama_server_path": "llama/llama-server.exe"
```
支持相对路径（相对于项目根目录）和绝对路径。

### 更换翻译模型

将新模型的 `.gguf` 文件放入 `models/` 目录，然后修改 `config.json`：

```json
"llama_model_path": "models/你的模型文件名.gguf"
```
同时更新 `ai_model` 为模型内部名称（可通过日志 `model=xxx` 查看）：
```json
"ai_model": "模型内部名称"
```

> 配置改完后重启程序生效。

## 项目结构

```
NeroTranslate/
├── app.py                     # 程序入口
├── pyproject.toml             # 项目配置
├── llama/                     # llama.cpp 可执行文件 (不入库)
├── models/                    # GGUF 模型文件 (不入库)
├── config/
│   └── settings.py            # 配置定义与持久化
├── core/
│   ├── hotkey.py              # 全局快捷键
│   ├── clipboard.py           # 剪贴板获取
│   ├── router.py              # 文本路由
│   ├── state_manager.py       # 状态机
│   ├── debounce.py            # 防重复触发
│   ├── focus_guard.py         # 前台窗口
│   ├── llama_server.py        # llama.cpp 进程管理
│   └── translation_worker.py  # 翻译后台线程
├── ui/
│   ├── popup_window.py        # 悬浮弹窗
│   └── system_tray.py         # 系统托盘
├── engines/
│   ├── local_dict.py          # 本地词典
│   └── ai_client.py           # AI 翻译客户端
└── utils/
    ├── text_utils.py          # 文本处理
    └── logger.py              # 日志
```

## License

MIT

---

<sub>其他语言: [English](README.md)</sub>

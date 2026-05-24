# Nero Translate

Windows 轻量级划词翻译工具。选中文本，按下全局快捷键，翻译结果在鼠标旁弹出。

## 特性

- 全局快捷键触发，任意软件中可用
- 自动路由：单英文单词 → 本地词典，中文/句子 → AI 翻译
- 无边框悬浮弹窗，不抢焦点，自动关闭
- 系统托盘常驻，低资源占用
- AI 翻译基于本地 llama.cpp，完全离线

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

### 1. 安装依赖

```bash
uv sync
```

### 2. 启动 llama.cpp Server

```bash
cd "D:\Program Files\llama-bin-win-cuda-13.1-x64"
.\llama-server.exe -m models\Hy-MT2-1.8B-Q4_K_M.gguf --host 127.0.0.1 --port 8080 -ngl 99 -c 4096
```

### 3. 运行程序

```bash
uv run python app.py
```

### 4. 使用

1. 在任意软件中选中文本
2. 按下 `Ctrl + Tab + 1`
3. 翻译结果在鼠标附近弹出，5 秒后自动关闭

## 配置

配置文件位于 `%APPDATA%/NeroTranslate/config.json`，首次运行自动生成。

```json
{
  "hotkey": "Ctrl+Tab+1",
  "auto_close_ms": 5000,
  "translation_enabled": true,
  "ai_endpoint": "http://127.0.0.1:8080/v1",
  "ai_model": "Hy-MT2-1.8B",
  "ai_stream": true,
  "ai_temperature": 0.3,
  "ai_max_tokens": 2048
}
```

| 配置项 | 说明 |
|--------|------|
| `hotkey` | 全局快捷键，格式 `Ctrl+Shift+T` |
| `auto_close_ms` | 弹窗自动关闭时间 (毫秒) |
| `translation_enabled` | 是否启用翻译 |
| `ai_endpoint` | AI API 地址 (llama.cpp 默认 `http://127.0.0.1:8080/v1`) |
| `ai_model` | 模型名称 |
| `ai_temperature` | 生成温度，翻译建议 0.1~0.3 |
| `ai_stream` | 是否启用流式输出 |

## 项目结构

```
NeroTranslate/
├── app.py                  # 程序入口
├── pyproject.toml          # 项目配置
├── config/
│   └── settings.py         # 配置定义与持久化
├── core/
│   ├── hotkey.py           # 全局快捷键
│   ├── clipboard.py        # 剪贴板获取
│   ├── router.py           # 文本路由
│   ├── state_manager.py    # 状态机
│   ├── debounce.py         # 防重复触发
│   └── focus_guard.py      # 焦点保护
├── ui/
│   ├── popup_window.py     # 悬浮弹窗
│   └── system_tray.py      # 系统托盘
├── engines/
│   ├── local_dict.py       # 本地词典
│   └── ai_client.py        # AI 翻译客户端
└── utils/
    ├── text_utils.py       # 文本处理
    ├── language_detector.py # 语言检测
    └── logger.py           # 日志
```

## 路线图

- [x] 全局快捷键 + 剪贴板获取 + 弹窗展示
- [x] 文本路由 (词典/AI)
- [x] AI 翻译接口 (llama.cpp)
- [ ] 本地词典集成 (ECDICT-SQLITE)
- [ ] 流式翻译显示
- [ ] 配置界面
- [ ] 开机启动

## License

MIT

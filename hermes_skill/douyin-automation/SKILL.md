---
name: douyin-automation
description: 抖音全自动化操作 - 从手机相册自动选视频发布、批量发布、检查私信、自动回复、浏览养号。AI驱动点击策略，全自动运营抖音账号。
version: 3.0.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [douyin, automation, video-publish, social-media, adb, android]
    category: social-media
    requires_toolsets: [terminal]
    config:
      - key: douyin.project_path
        description: "douyinAutomation 项目在 Windows 上的绝对路径"
        default: "<PROJECT_ROOT>"
        prompt: "请输入 douyinAutomation 项目的 Windows 绝对路径"
      - key: douyin.video_dir
        description: "待发布视频存放目录（Windows 路径），可选"
        default: "./videos"
        prompt: "请输入待发布视频的存放目录（可选）"
---

# 抖音全自动化

通过 ADB 控制安卓设备（真机或模拟器），实现抖音账号的全自动化运营。AI 分析截图 + 控件树决定点击位置，所有交互通过 uiautomator2 选择器完成，跨设备分辨率兼容。

## 何时使用

- 用户要求**发布/上传视频到抖音**（可不指定视频文件，自动从手机相册选）
- 用户要求**批量发布**多个视频（从相册按顺序轮发，不重复）
- 用户要求**检查抖音私信**或**回复抖音消息**
- 用户要求**刷抖音养号**或**浏览抖音**
- 用户要求**生成视频标题/描述/文案**
- 用户提到**抖音**相关的自动化操作

## 操作步骤

### 前置条件

所有命令通过 `terminal` 工具执行。项目使用 Windows Python，需通过 `cmd.exe /c` 从 WSL 调用。

**命令模板：**
```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py <command> --device <DEVICE> [options]"
```

### 设备选择

所有命令都支持 `--device` / `-D` 参数选择目标设备：

| 参数值 | 说明 | 设备标识 |
|--------|------|----------|
| `phone` | 真机（USB 数据线连接） | `1576109474007QQ` |
| `emulator` | 雷电模拟器 | `127.0.0.1:5555` |
| 不指定 | 默认用 `emulator` | - |

### 命令列表

#### 1. 自动发布视频（推荐）

**不指定视频文件**（从手机相册自动选择，AI 生成文案）：
```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py auto-publish -D emulator"
```

**指定视频文件**（AI 生成文案 + 推送到手机发布）：
```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py auto-publish -v ./videos/sample.mp4 -D emulator"
```

| 参数 | 必填 | 说明 |
|------|------|------|
| `--video` / `-v` | 否 | 视频文件路径。不传则从手机相册自动选视频 |
| `--device` / `-D` | 否 | 目标设备：`phone` 或 `emulator`（默认 emulator） |
| `--keywords` / `-k` | 否 | 关键词（逗号分隔），用于生成文案 |
| `--style` / `-s` | 否 | 文案风格：`吸引人`（默认）、`专业`、`简洁`、`温情` |

**相册轮发机制**：不指定视频时，自动从上次发布位置继续，不会重复发同一个视频。用户说"继续发下一个"时，直接再执行一次 `auto-publish` 即可。

#### 2. 智能发布

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py smart-publish [-v VIDEO_PATH] -D emulator"
```

#### 3. 批量发布视频

**从手机相册按顺序轮发**（发 N 个不重复的视频）：
```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py batch-publish -n 3 -D emulator"
```

**从本地目录发**（指定视频目录）：
```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py batch-publish -v ./videos -n 5 -D emulator"
```

| 参数 | 必填 | 说明 |
|------|------|------|
| `--video` / `-v` | 否 | 视频文件或目录路径。不传则从手机相册轮发 |
| `--count` / `-n` | 否 | 发布数量，默认 1（相册模式）或全部（目录模式） |
| `--interval` / `-i` | 否 | 每条视频间隔秒数，默认 60 |
| `--keywords` / `-k` | 否 | 关键词（逗号分隔） |
| `--style` / `-s` | 否 | 文案风格 |
| `--device` / `-D` | 否 | 目标设备 |

#### 4. 检查抖音私信

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py check-messages -D phone"
```

#### 5. 自动回复私信

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py auto-reply -D phone"
```

#### 6. 浏览养号

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py browse --duration 60 -D phone"
```

#### 7. 生成视频标题（需要视频文件）

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py generate-title --video ./videos/sample.mp4"
```

#### 8. 生成视频描述（需要视频文件）

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py generate-description --video ./videos/sample.mp4 --style 吸引人"
```

#### 9. 查看设备状态

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py device-info -D <DEVICE>"
```

返回设备连接状态、屏幕尺寸、当前应用。**建议在执行发布前先运行此命令确认设备就绪。**

#### 10. 查看页面控件树

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py dump-ui -D <DEVICE>"
```

#### 11. 扫描本地视频文件

```bash
cmd.exe /c "cd /d <PROJECT_ROOT> && .venv\Scripts\python.exe main.py scan-videos -v ./videos"
```

### 推荐工作流

**自动发布（最简单）：**
1. 检查设备：`main.py device-info` → 确认连接正常
2. 一键发布：`main.py auto-publish` → 自动从相册选视频、AI 生成文案、发布
3. 用户说继续：再执行 `main.py auto-publish` → 自动发下一个

**指定视频发布：**
1. 检查设备：`main.py device-info`
2. 发布指定视频：`main.py auto-publish -v ./videos/sample.mp4`

**批量发布：**
1. 检查设备：`main.py device-info`
2. 从相册发5个：`main.py batch-publish -n 5`
3. 从目录发全部：`main.py batch-publish -v ./videos`

**处理私信：**
1. 检查消息：`main.py check-messages`
2. 自动回复：`main.py auto-reply`

## 技术原理

- **所有交互使用 uiautomator2 选择器**：`d(text="下一步").click()` 而非坐标点击，跨分辨率兼容
- **AI 驱动决策**：截图 + UI 控件树发给 GLM-4V 视觉模型，返回操作决策
- **确定性 + AI 混合**：拍摄按钮、相册按钮等用确定性选择器；复杂步骤交由 AI 决策
- **相册轮发不重复**：`state/last_video_index.json` 记录已发布位置

## 常见陷阱

- **设备未连接**：真机需要 USB 数据线 + 开启 USB 调试；模拟器需要 LDPlayer 已启动。先运行 `device-info` 确认。
- **抖音未登录**：发布操作需要抖音已登录。如脚本报告找不到抖音控件，可能需要用户手动登录。
- **不指定视频时**：从手机本地相册选视频，手机相册里需要有视频。
- **发布过程中弹窗**：智能发布模式使用 LLM 自动处理弹窗，但如果弹窗持续出现可能导致失败。
- **执行时间**：单个视频发布约 1-3 分钟；批量发布每条间隔默认 60 秒。期间**不要手动触碰手机**。
- **默认设备**：不指定 `-D` 时默认用模拟器（emulator）。如果要用真机加 `-D phone`。
- **相册视频顺序**：从相册第1个开始按顺序发，不会跳过也不会重复。

## 验证方式

- **设备连接**：运行 `device-info` 返回设备信息和截图 → 连接正常
- **相册发布**：`auto-publish`（不传 --video）输出 `成功: True`、`相册视频序号` → 发布完成
- **指定视频发布**：`auto-publish -v xxx.mp4` 输出 `成功: True`、`视频ID` → 发布完成
- **批量发布**：`batch-publish -n 3` 输出总计/成功/失败数量 → 查看每条的详细结果
- **消息检查**：`check-messages` 返回未读数量 → 功能正常

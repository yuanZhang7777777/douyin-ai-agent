# 项目架构参考

## 技术栈

- **设备控制**：ADB + uiautomator2 → 控制安卓模拟器
- **AI 视觉**：GLM-4V-Flash → 分析视频截图 + 识别页面控件
- **AI 文案**：GLM-4-Flash → 生成标题、描述、话题标签
- **LLM 点击策略**：截图 + UI dump → 发送给 LLM → 返回 JSON 操作指令 → uiautomator2 执行
- **模拟器**：LDPlayer 9，连接地址 127.0.0.1:5555

## 关键文件

| 文件 | 说明 |
|------|------|
| `main.py` | CLI 入口，所有命令的调度中心 |
| `config/settings.yaml` | 配置文件（ADB地址、AI密钥、抖音包名等） |
| `core/device.py` | 设备连接、截图、UI dump |
| `core/capabilities/publish_video.py` | LLM 驱动的智能发布核心逻辑 |
| `core/capabilities/generate_title.py` | AI 标题生成 |
| `core/capabilities/generate_description.py` | AI 描述生成 |
| `core/capabilities/check_messages.py` | 私信检查 |
| `core/capabilities/browse.py` | 浏览养号 |
| `skills/douyin_publish/handler.py` | 智能发布 Skill 封装 |

## 智能发布流程（smart-publish）

1. 连接设备，确认 ADB 正常
2. 用 GLM-4V 分析视频内容（抽取关键帧）
3. 用 GLM-4-Flash 生成标题、描述、话题标签
4. 启动抖音，LLM 逐步引导点击：
   - 处理弹窗 → 点击拍摄 → 选择相册 → 推送视频 → 选择视频 → 下一步 → 填写描述 → 发布
5. 每一步：截图 + UI dump → LLM 决策 → uiautomator2 执行

## 配置

所有配置在 `config/settings.yaml`，无需环境变量。API 密钥已内置。

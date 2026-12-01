import os
import sys
import json
import re
import time
import cv2
import base64

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

import yaml
import requests
from core.device import Device
from core.capabilities.publish_video import publish_video
from core.capabilities.generate_title import generate_title
from core.capabilities.generate_description import generate_description


class DouyinPublishSkill:
    name = "douyin_publish"
    description = "抖音智能发布 - 视频分析 + AI文案 + 自动发布"

    def __init__(self, target=None):
        self.target = target
        self.device = Device(target=target)
        self._load_ai_config()

    def _load_ai_config(self):
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "config", "settings.yaml"
        )
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        glm = config.get("glm", {})
        self.api_key = glm.get("api_key", "")
        self.base_url = glm.get("base_url", "https://open.bigmodel.cn/api/paas/v4")
        self.vision_model = glm.get("vision_model", "glm-4v-flash")
        self.text_model = glm.get("text_model", "glm-4-flash")

    def analyze_video_content(self, video_path: str) -> dict:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {"success": False, "error": "无法打开视频文件"}

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0

        frames = []
        interval = max(1, total_frames // 2)
        for i in range(0, total_frames, interval):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if ret:
                _, buf = cv2.imencode('.jpg', frame)
                frames.append(base64.b64encode(buf).decode('utf-8'))
        cap.release()

        if not frames:
            return {"success": False, "error": "无法提取视频帧"}

        content = [{"type": "text", "text": "请详细描述这个视频的内容，包括场景、人物、动作和氛围。用中文回答。"}]
        for frame_b64 in frames:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{frame_b64}"}
            })

        resp = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.vision_model, "messages": [{"role": "user", "content": content}]},
            timeout=60
        )
        result = resp.json()
        analysis = result["choices"][0]["message"]["content"]

        return {"success": True, "analysis": analysis, "duration": duration}

    def full_pipeline(self, video_path: str = None, keywords=None, style: str = "吸引人") -> dict:
        # 无视频路径时：从相册选视频，文案在 publish_video 内部截图生成
        if not video_path:
            print("[Skill] 相册模式：从手机相册自动选视频发布...")
            if not self.device.connect():
                return {"success": False, "error": "设备连接失败"}

            publish_result = publish_video(self.device, video_path=None)
            return {
                "success": publish_result.get("success", False),
                "title": publish_result.get("title"),
                "description": publish_result.get("description"),
                "video_id": publish_result.get("video_id"),
                "post_time": publish_result.get("post_time"),
                "video_index": publish_result.get("video_index"),
                "error": publish_result.get("error")
            }

        if not os.path.exists(video_path):
            return {"success": False, "error": f"视频文件不存在: {video_path}"}

        # Step 1: 分析视频
        print("[Skill] 步骤1: 分析视频内容...")
        analysis_result = self.analyze_video_content(video_path)
        if not analysis_result.get("success"):
            return {"success": False, "error": f"视频分析失败: {analysis_result.get('error')}"}
        analysis = analysis_result["analysis"]
        print(f"[Skill] 视频分析完成: {analysis[:100]}...")

        # Step 2: 生成标题
        print("[Skill] 步骤2: 生成标题...")
        title_result = generate_title(video_path, analysis)
        if not title_result.get("success"):
            return {"success": False, "error": f"标题生成失败: {title_result.get('error')}"}
        title = title_result["title"]
        print(f"[Skill] 标题: {title}")

        # Step 3: 生成描述
        print("[Skill] 步骤3: 生成描述...")
        desc_result = generate_description(video_path, keywords, style)
        if not desc_result.get("success"):
            return {"success": False, "error": f"描述生成失败: {desc_result.get('error')}"}
        description = desc_result["description"]
        hashtags = desc_result.get("hashtags", [])
        full_description = description
        if hashtags:
            full_description += "\n\n" + " ".join(hashtags)

        # Step 4: 连接设备并发布
        print(f"[Skill] 步骤4: 连接设备并发布 (target={self.target or 'default'})...")
        if not self.device.connect():
            return {"success": False, "error": "设备连接失败"}

        publish_result = publish_video(self.device, video_path, title, full_description)

        return {
            "success": publish_result.get("success", False),
            "analysis": analysis,
            "title": title,
            "title_alternatives": title_result.get("alternatives", []),
            "description": full_description,
            "hashtags": hashtags,
            "video_id": publish_result.get("video_id"),
            "post_time": publish_result.get("post_time"),
            "error": publish_result.get("error")
        }

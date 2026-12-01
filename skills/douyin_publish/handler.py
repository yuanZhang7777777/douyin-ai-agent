import sys
import os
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


class DouyinPublishSkill:
    name = "douyin_publish"
    description = "抖音智能发布 - 视频分析 + AI文案 + 自动发布"

    def __init__(self):
        self.device = Device()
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
        """用GLM-4V分析视频内容"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0

        # Extract 2 key frames (API limit)
        frames = []
        step = max(1, frame_count // 3)
        for i in [0, step * 2]:
            if i < frame_count:
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                if ret:
                    _, buf = cv2.imencode('.jpg', frame)
                    frames.append(base64.b64encode(buf).decode())
        cap.release()

        if not frames:
            return {"success": False, "error": "无法提取视频帧"}

        content = []
        for f in frames:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{f}"}
            })
        content.append({
            "type": "text",
            "text": "请仔细观察这些视频截图，描述视频中的场景、人物、动作和氛围。简洁描述。"
        })

        resp = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.vision_model,
                "messages": [{"role": "user", "content": content}],
                "max_tokens": 500
            },
            timeout=30
        )
        result = resp.json()
        if "choices" not in result:
            return {"success": False, "error": f"视觉模型调用失败: {result}"}

        analysis = result["choices"][0]["message"]["content"]
        return {"success": True, "analysis": analysis, "duration": duration}

    def generate_content(self, analysis: str, keywords: list = None,
                         style: str = "吸引人") -> dict:
        """用GLM-4生成标题和文案"""
        kw_str = "，".join(keywords) if keywords else ""
        prompt = f"""基于以下视频内容分析，为抖音短视频生成：

1. 一个吸引人的标题（20字以内，有冲击力）
2. 视频描述文案（50-100字，生动有趣，风格：{style}）
3. 5-8个话题标签（#开头）

视频分析：{analysis}
{"关键词提示：" + kw_str if kw_str else ""}

请用JSON格式返回：
{{"title": "标题", "description": "描述文案", "hashtags": ["#标签1", "#标签2"]}}"""

        resp = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.text_model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 500
            },
            timeout=30
        )
        result = resp.json()
        if "choices" not in result:
            return {"success": False, "error": f"文本模型调用失败: {result}"}

        text = result["choices"][0]["message"]["content"]
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if not json_match:
            return {"success": False, "error": "无法解析AI返回的JSON"}

        data = json.loads(json_match.group())
        return {
            "success": True,
            "title": data.get("title", ""),
            "description": data.get("description", ""),
            "hashtags": data.get("hashtags", [])
        }

    def full_pipeline(self, video_path: str, keywords: list = None,
                      style: str = "吸引人") -> dict:
        """完整流水线：分析 → 生成文案 → 发布"""
        # Step 1: Analyze
        print("[Skill] Step 1: 分析视频内容...")
        analysis_result = self.analyze_video_content(video_path)
        if not analysis_result.get("success"):
            return analysis_result

        analysis = analysis_result["analysis"]
        duration = analysis_result.get("duration", 0)
        print(f"[Skill] 视频分析: {analysis[:100]}...")

        # Step 2: Generate content
        print("[Skill] Step 2: 生成标题和文案...")
        content_result = self.generate_content(analysis, keywords, style)
        if not content_result.get("success"):
            return content_result

        title = content_result["title"]
        description = content_result["description"]
        hashtags = content_result["hashtags"]
        full_desc = description + "\n" + " ".join(hashtags)

        print(f"[Skill] 标题: {title}")
        print(f"[Skill] 描述: {description[:60]}...")
        print(f"[Skill] 标签: {' '.join(hashtags)}")

        # Step 3: Connect device
        print("[Skill] Step 3: 连接设备...")
        if not self.device.connect():
            return {"success": False, "error": "设备连接失败"}

        # Step 4: Publish
        print("[Skill] Step 4: 发布到抖音...")
        publish_result = publish_video(
            self.device, video_path, title, full_desc
        )

        return {
            **publish_result,
            "analysis": analysis,
            "duration": duration,
            "title": title,
            "description": description,
            "hashtags": hashtags,
            "style": style
        }

    def analyze_and_publish(self, video_path: str, keywords: list = None,
                            style: str = "吸引人") -> dict:
        """分析视频并发布（full_pipeline的别名）"""
        return self.full_pipeline(video_path, keywords, style)

    def generate_and_publish(self, video_path: str, keywords: list = None,
                             style: str = "吸引人") -> dict:
        """跳过分析，直接生成文案并发布"""
        content_result = self.generate_content("用户提供的视频", keywords, style)
        if not content_result.get("success"):
            return content_result

        title = content_result["title"]
        full_desc = content_result["description"] + "\n" + " ".join(content_result["hashtags"])

        if not self.device.connect():
            return {"success": False, "error": "设备连接失败"}

        return {
            **publish_video(self.device, video_path, title, full_desc),
            "title": title,
            "description": content_result["description"],
            "hashtags": content_result["hashtags"]
        }

    def publish_only(self, video_path: str, title: str, description: str) -> dict:
        """仅发布，使用手动指定的标题和描述"""
        if not self.device.connect():
            return {"success": False, "error": "设备连接失败"}

        return publish_video(self.device, video_path, title, description)

    def execute(self, action: str, **kwargs) -> dict:
        if action == "full_pipeline":
            return self.full_pipeline(
                kwargs.get("video_path", ""),
                kwargs.get("keywords"),
                kwargs.get("style", "吸引人")
            )
        elif action == "analyze_and_publish":
            return self.analyze_and_publish(
                kwargs.get("video_path", ""),
                kwargs.get("keywords"),
                kwargs.get("style", "吸引人")
            )
        elif action == "generate_and_publish":
            return self.generate_and_publish(
                kwargs.get("video_path", ""),
                kwargs.get("keywords"),
                kwargs.get("style", "吸引人")
            )
        elif action == "publish_only":
            return self.publish_only(
                kwargs.get("video_path", ""),
                kwargs.get("title", ""),
                kwargs.get("description", "")
            )
        else:
            return {"success": False, "error": f"未知动作: {action}"}


def get_skill():
    return DouyinPublishSkill()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="抖音智能发布技能")
    parser.add_argument("--video", "-v", required=True, help="视频文件路径")
    parser.add_argument("--keywords", "-k", help="关键词（逗号分隔）")
    parser.add_argument("--style", "-s", default="吸引人",
                        choices=["吸引人", "专业", "简洁", "温情"], help="文案风格")
    args = parser.parse_args()

    skill = get_skill()
    kw_list = args.keywords.split(",") if args.keywords else None
    result = skill.full_pipeline(args.video, kw_list, args.style)
    print(json.dumps(result, ensure_ascii=False, indent=2))

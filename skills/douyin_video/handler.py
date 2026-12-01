import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from core.capabilities.extract_local_video import extract_local_video
from core.capabilities.download_video import download_video
from core.capabilities.analyze_video import analyze_video
from core.capabilities.generate_title import generate_title
from core.capabilities.generate_description import generate_description
from core.services.video_service import VideoService
from core.device import Device


class DouyinVideoSkill:
    name = "douyin_video"
    description = "抖音视频提取与分析技能"

    def __init__(self):
        self.device = Device()
        self.video_service = VideoService(self.device)

    def extract_local_video(self, video_id: str = None) -> dict:
        return extract_local_video(self.device, video_id)

    def download_video(self, share_url: str) -> dict:
        return download_video(share_url)

    def analyze_video(self, video_path: str) -> dict:
        return analyze_video(video_path)

    def extract_and_analyze(self, source: str = "local", video_id: str = None, share_url: str = None) -> dict:
        if source == "local":
            extract_result = self.extract_local_video(video_id)
        else:
            extract_result = self.download_video(share_url)

        if not extract_result.get("success"):
            return extract_result

        analyze_result = self.analyze_video(extract_result.get("video_path"))

        return {
            **extract_result,
            "analysis": analyze_result
        }

    def full_pipeline(self, source: str = "local", video_id: str = None, share_url: str = None,
                      context: str = None, keywords: list = None, style: str = "吸引人") -> dict:
        # Step 1: Extract or download
        if source == "local":
            extract_result = self.extract_local_video(video_id)
        else:
            extract_result = self.download_video(share_url)

        if not extract_result.get("success"):
            return extract_result

        video_path = extract_result.get("video_path")

        # Step 2: Analyze
        analyze_result = self.analyze_video(video_path)

        # Step 3: Generate title
        title_result = generate_title(video_path, context)

        # Step 4: Generate description
        desc_result = generate_description(video_path, keywords, style)

        return {
            "success": True,
            "video_path": video_path,
            "duration": extract_result.get("duration", 0),
            "analysis": analyze_result,
            "title": title_result.get("title", ""),
            "title_alternatives": title_result.get("alternatives", []),
            "description": desc_result.get("description", ""),
            "hashtags": desc_result.get("hashtags", []),
            "tips": desc_result.get("tips", []),
            "style": style
        }

    def execute(self, action: str, **kwargs) -> dict:
        if action == "extract_local_video":
            return self.extract_local_video(kwargs.get("video_id"))
        elif action == "download_video":
            return self.download_video(kwargs.get("share_url", ""))
        elif action == "analyze_video":
            return self.analyze_video(kwargs.get("video_path", ""))
        elif action == "extract_and_analyze":
            return self.extract_and_analyze(
                kwargs.get("source", "local"),
                kwargs.get("video_id"),
                kwargs.get("share_url")
            )
        elif action == "full_pipeline":
            return self.full_pipeline(
                kwargs.get("source", "local"),
                kwargs.get("video_id"),
                kwargs.get("share_url"),
                kwargs.get("context"),
                kwargs.get("keywords"),
                kwargs.get("style", "吸引人")
            )
        else:
            return {"error": f"未知动作: {action}"}


def get_skill():
    return DouyinVideoSkill()


if __name__ == "__main__":
    skill = get_skill()
    result = skill.full_pipeline()
    print(result)

from typing import Dict, Optional
from core.capabilities.extract_local_video import extract_local_video
from core.capabilities.download_video import download_video
from core.capabilities.analyze_video import analyze_video
from core.capabilities.generate_title import generate_title
from core.capabilities.generate_description import generate_description


class VideoService:
    def __init__(self, device):
        self.device = device

    def extract_local_video(self, video_id: str = None) -> Dict:
        return extract_local_video(self.device, video_id)

    def download_video(self, share_url: str) -> Dict:
        return download_video(share_url)

    def analyze_video(self, video_path: str) -> Dict:
        return analyze_video(video_path)

    def extract_and_analyze(self, source: str = "local", video_id: str = None, share_url: str = None) -> Dict:
        if source == "local":
            extract_result = self.extract_local_video(video_id)
        else:
            extract_result = self.download_video(share_url)

        if not extract_result.get("success"):
            return extract_result

        video_path = extract_result.get("video_path")
        analyze_result = self.analyze_video(video_path)

        return {
            **extract_result,
            "analysis": analyze_result
        }

    def full_pipeline(self, source: str = "local", video_id: str = None, share_url: str = None,
                      context: str = None, keywords: list = None, style: str = "吸引人") -> Dict:
        # Step 1: Extract or download video
        if source == "local":
            extract_result = self.extract_local_video(video_id)
        else:
            extract_result = self.download_video(share_url)

        if not extract_result.get("success"):
            return extract_result

        video_path = extract_result.get("video_path")

        # Step 2: Analyze video content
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

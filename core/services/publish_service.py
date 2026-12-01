import os
from typing import Dict, List, Optional
from core.capabilities.publish_video import publish_video
from core.capabilities.generate_title import generate_title
from core.capabilities.generate_description import generate_description


class PublishService:
    def __init__(self, device=None):
        self.device = device

    def auto_publish(self, video_path: str = None, context: str = None,
                     keywords: List[str] = None, style: str = "吸引人",
                     video_index: int = None) -> Dict:
        """
        自动发布视频的完整流程

        流程：
        - 有视频路径：分析视频 → 生成标题 → 生成描述 → 推送+发布
        - 无视频路径：从手机相册选视频 → 截图生成文案 → 发布

        参数:
        - video_path: 视频文件路径（可选，不传则从手机相册选）
        - context: 额外上下文信息
        - keywords: 关键词列表
        - style: 文案风格（吸引人/专业/简洁/温情）
        - video_index: 相册视频索引（不传则自动从上次位置继续）

        返回: {
            "success": bool,
            "title": str,
            "description": str,
            "video_id": str,
            "post_time": str
        }
        """
        has_video = video_path and os.path.exists(video_path)

        if video_path and not has_video:
            return {
                "success": False,
                "error": f"视频文件不存在: {video_path}"
            }

        if has_video:
            # 有视频文件：AI 生成文案 + 推送发布
            title_result = generate_title(video_path, context)
            if not title_result.get("success"):
                return {
                    "success": False,
                    "error": f"标题生成失败: {title_result.get('error')}"
                }

            title = title_result.get("title", "")
            title_alternatives = title_result.get("alternatives", [])

            desc_result = generate_description(video_path, keywords, style)
            if not desc_result.get("success"):
                return {
                    "success": False,
                    "error": f"描述生成失败: {desc_result.get('error')}"
                }

            description = desc_result.get("description", "")
            hashtags = desc_result.get("hashtags", [])

            full_description = description
            if hashtags:
                full_description += "\n\n" + " ".join(hashtags)
        else:
            # 无视频文件：从相册选，文案在 publish_video 内部截图生成
            title = None
            title_alternatives = []
            full_description = None
            hashtags = []

        if self.device:
            publish_result = publish_video(
                self.device,
                video_path=video_path,
                title=title,
                description=full_description,
                video_index=video_index
            )

            return {
                "success": publish_result.get("success", False),
                "title": publish_result.get("title", title),
                "title_alternatives": title_alternatives,
                "description": publish_result.get("description", full_description),
                "hashtags": hashtags,
                "video_id": publish_result.get("video_id"),
                "post_time": publish_result.get("post_time"),
                "video_index": publish_result.get("video_index"),
                "error": publish_result.get("error")
            }
        else:
            if not has_video:
                return {
                    "success": False,
                    "error": "无设备连接，且未指定视频文件路径"
                }
            return {
                "success": True,
                "title": title,
                "title_alternatives": title_alternatives,
                "description": full_description,
                "hashtags": hashtags,
                "video_id": None,
                "post_time": None,
                "message": "仅生成标题和描述，未实际发布"
            }

    def generate_only(self, video_path: str, context: str = None,
                     keywords: List[str] = None, style: str = "吸引人") -> Dict:
        """仅生成标题和描述，不发布"""
        title_result = generate_title(video_path, context)
        if not title_result.get("success"):
            return {
                "success": False,
                "error": title_result.get("error")
            }

        desc_result = generate_description(video_path, keywords, style)
        if not desc_result.get("success"):
            return {
                "success": False,
                "error": desc_result.get("error")
            }

        return {
            "success": True,
            "title": title_result.get("title"),
            "title_alternatives": title_result.get("alternatives", []),
            "description": desc_result.get("description"),
            "hashtags": desc_result.get("hashtags", [])
        }

    def preview(self, video_path: str, title: str, description: str) -> Dict:
        """预览发布内容（用于审核）"""
        if not os.path.exists(video_path):
            return {"success": False, "error": "视频文件不存在"}

        return {
            "success": True,
            "video_path": video_path,
            "title": title,
            "description": description,
            "title_length": len(title),
            "description_length": len(description)
        }

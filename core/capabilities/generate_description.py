import os
from typing import Dict, List
from core.ai.vision import QwenVLClient


def generate_description(video_path: str = None, keywords: List[str] = None,
                        style: str = "吸引人") -> Dict:
    """
    根据视频内容生成视频描述文案

    参数:
    - video_path: 视频文件路径（可选）
    - keywords: 关键词列表（可选）
    - style: 文案风格（吸引人/专业/简洁/温情）

    返回: {
        "description": str,      # 主描述文案
        "hashtags": [str],       # 话题标签
        "tips": [str]            # 小贴士
    }
    """
    try:
        if video_path and os.path.exists(video_path):
            video_analysis = _analyze_video_for_description(video_path)
        else:
            video_analysis = {}

        client = QwenVLClient()

        prompt = _build_description_prompt(video_analysis, keywords, style)

        result = client.analyze_text(
            text=prompt,
            prompt="你是一个专业的抖音文案策划师，请根据以下信息生成视频描述文案。请直接输出文案内容。"
        )

        if not result.get("success"):
            return {
                "success": False,
                "error": result.get("error", "AI 调用失败"),
                "description": "",
                "hashtags": [],
                "tips": []
            }

        parsed = _parse_description_result(result.get("text", ""), keywords)

        if not parsed.get("description"):
            parsed["description"] = _generate_fallback_description(video_analysis, style)

        return {
            "success": True,
            "description": parsed["description"],
            "hashtags": parsed.get("hashtags", []),
            "tips": parsed.get("tips", [])
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "description": "",
            "hashtags": [],
            "tips": []
        }


def _analyze_video_for_description(video_path: str) -> Dict:
    try:
        import cv2

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {}

        duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / 30.0

        frames = []
        for i in range(3):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i * 30)
            ret, frame = cap.read()
            if ret:
                temp_path = f"temp_desc_frame_{i}.jpg"
                cv2.imwrite(temp_path, frame)
                frames.append(temp_path)

        cap.release()

        if not frames:
            return {"duration": duration}

        client = QwenVLClient()
        scene_descriptions = []

        for frame_path in frames:
            result = client.analyze_image(
                frame_path,
                "简洁描述这个视频场景，包括：主要人物/物体、环境氛围、可能的视频类型"
            )
            if result.get("success"):
                scene_descriptions.append(result.get("result", ""))

        for frame_path in frames:
            if os.path.exists(frame_path):
                os.remove(frame_path)

        return {
            "duration": duration,
            "scenes": scene_descriptions,
            "highlights": _extract_highlights(scene_descriptions)
        }

    except Exception as e:
        return {}


def _build_description_prompt(video_analysis: Dict, keywords: List[str], style: str) -> str:
    prompt_parts = ["请为以下抖音视频生成描述文案：\n"]

    if video_analysis.get("scenes"):
        prompt_parts.append(f"视频场景：{' '.join(video_analysis['scenes'][:2])}\n")

    if keywords:
        prompt_parts.append(f"关键词：{', '.join(keywords)}\n")

    prompt_parts.append(f"\n文案风格：{style}\n")

    prompt_parts.append("\n要求：")
    prompt_parts.append("1. 描述文案第一行要有吸引力，引导用户看完视频")
    prompt_parts.append("2. 包含3-5个相关话题标签（以#开头）")
    prompt_parts.append("3. 可以添加1-2个小贴士或互动引导")
    prompt_parts.append("4. 总字数控制在100字以内")

    return "".join(prompt_parts)


def _parse_description_result(text: str, keywords: List[str]) -> Dict:
    result = {
        "description": "",
        "hashtags": [],
        "tips": []
    }

    lines = text.strip().split("\n")

    for line in lines:
        line = line.strip()
        if not line:
            continue

        if line.startswith("#"):
            result["hashtags"].append(line)
        elif line.startswith("Tip") or line.startswith("提示") or line.startswith("小贴士"):
            result["tips"].append(line)
        elif not result["description"]:
            result["description"] = line

    if keywords and not result["hashtags"]:
        result["hashtags"] = [f"#{kw}" for kw in keywords[:3]]

    return result


def _extract_highlights(scenes: List[str]) -> List[str]:
    highlights = []

    for scene in scenes:
        scene_lower = scene.lower()
        if "精彩" in scene or "有趣" in scene:
            highlights.append("精彩瞬间")
        if "教程" in scene or "教学" in scene:
            highlights.append("实用技巧")
        if "美食" in scene or "烹饪" in scene:
            highlights.append("美味诱人")

    return list(set(highlights))[:3]


def _generate_fallback_description(video_analysis: Dict, style: str) -> str:
    duration = video_analysis.get("duration", 0)

    templates = {
        "吸引人": "看完这个视频，你会有意想不到的收获！\n\n#推荐 #精彩内容 #必看",
        "专业": "本期内容为大家详细讲解相关知识，建议收藏备用。\n\n#知识分享 #干货",
        "简洁": "简单直接，废话不多说，自己看。\n\n#原创",
        "温情": "希望这个视频能给你带来一点温暖和快乐。\n\n#治愈 #温暖"
    }

    base = templates.get(style, templates["吸引人"])

    if duration > 60:
        base += "\n\n时长较长，建议先收藏慢慢看"

    return base

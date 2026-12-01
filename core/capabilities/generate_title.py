import os
from typing import Dict, List
from core.ai.vision import QwenVLClient


def generate_title(video_path: str = None, context: str = None) -> Dict:
    """
    根据视频内容生成吸引人的标题

    参数:
    - video_path: 视频文件路径（可选）
    - context: 额外上下文信息（可选）

    返回: {
        "title": str,           # 主标题
        "alternatives": [str],  # 备选标题
        "confidence": float     # 置信度
    }
    """
    try:
        if video_path and os.path.exists(video_path):
            video_analysis = _analyze_video_for_title(video_path)
        else:
            video_analysis = {}

        client = QwenVLClient()

        prompt = _build_title_prompt(video_analysis, context)

        result = client.analyze_text(
            text=prompt,
            prompt="你是一个专业的抖音标题策划师，请根据以下信息生成10个吸引人的视频标题。请直接输出标题列表。"
        )

        if not result.get("success"):
            return {
                "success": False,
                "error": result.get("error", "AI 调用失败"),
                "title": "",
                "alternatives": [],
                "confidence": 0.0
            }

        titles = _parse_titles(result.get("text", ""))

        if not titles:
            titles = [_generate_fallback_title(video_analysis)]

        return {
            "success": True,
            "title": titles[0],
            "alternatives": titles[1:6],
            "confidence": 0.85
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "title": "",
            "alternatives": [],
            "confidence": 0.0
        }


def _analyze_video_for_title(video_path: str) -> Dict:
    try:
        import cv2

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {}

        frames = []
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        for i in range(min(3, total_frames)):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i * (total_frames // 3))
            ret, frame = cap.read()
            if ret:
                temp_path = f"temp_frame_{i}.jpg"
                cv2.imwrite(temp_path, frame)
                frames.append(temp_path)

        cap.release()

        if not frames:
            return {}

        client = QwenVLClient()
        descriptions = []

        for frame_path in frames:
            result = client.analyze_image(
                frame_path,
                "描述这个视频帧的画面内容，用简洁的语言说明视频主题"
            )
            if result.get("success"):
                descriptions.append(result.get("result", ""))

        for frame_path in frames:
            if os.path.exists(frame_path):
                os.remove(frame_path)

        theme = _extract_theme(descriptions)

        return {
            "descriptions": descriptions,
            "theme": theme,
            "duration": total_frames / 30.0 if total_frames > 0 else 0
        }

    except Exception as e:
        print(f"视频分析失败: {e}")
        return {}


def _build_title_prompt(video_analysis: Dict, context: str = None) -> str:
    prompt_parts = ["请为以下抖音视频生成10个吸引人的标题：\n"]

    if video_analysis.get("theme"):
        prompt_parts.append(f"视频主题：{video_analysis['theme']}\n")

    if video_analysis.get("descriptions"):
        prompt_parts.append(f"视频内容：{' '.join(video_analysis['descriptions'][:2])}\n")

    if context:
        prompt_parts.append(f"额外信息：{context}\n")

    prompt_parts.append("\n要求：")
    prompt_parts.append("1. 标题简洁有力，15-30字最佳")
    prompt_parts.append("2. 使用数字、疑问句或感叹句增加吸引力")
    prompt_parts.append("3. 符合抖音平台风格")
    prompt_parts.append("4. 每个标题单独一行，用数字编号")

    return "".join(prompt_parts)


def _parse_titles(text: str) -> List[str]:
    lines = text.strip().split("\n")
    titles = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        for char in "1234567890.、)）":
            line = line.lstrip(char)

        line = line.strip()
        if line and len(line) >= 5:
            titles.append(line)

    return titles[:10]


def _extract_theme(descriptions: List[str]) -> str:
    theme_keywords = {
        "美食": ["美食", "做菜", "烹饪", "吃", "食材"],
        "教程": ["教程", "教学", "怎么", "如何", "学习"],
        "娱乐": ["搞笑", "有趣", "娱乐", "欢乐", "笑"],
        "美景": ["风景", "美景", "旅游", "旅行", "景色"],
        "宠物": ["宠物", "猫", "狗", "动物", "可爱"],
        "时尚": ["穿搭", "时尚", "衣服", "打扮", "美妆"],
        "科技": ["科技", "数码", "手机", "电脑", "智能"],
        "健身": ["健身", "运动", "锻炼", "减肥", "瘦身"]
    }

    combined = " ".join(descriptions).lower()

    for theme, keywords in theme_keywords.items():
        if any(kw in combined for kw in keywords):
            return theme

    return "通用"


def _generate_fallback_title(video_analysis: Dict) -> str:
    theme = video_analysis.get("theme", "有趣")
    templates = {
        "美食": "这个做法太绝了！学会了天天都想吃",
        "教程": "原来这么简单！学会了受用终身",
        "娱乐": "笑到停不下来，最后一个太意外了",
        "美景": "这里太美了！错过真的太可惜",
        "宠物": "太可爱了！看完心情瞬间变好",
        "时尚": "这样穿太好看了！回头率超高",
        "科技": "这个技巧太厉害了！用了才知道有多方便",
        "健身": "每天做这个，变化太大了！",
        "通用": "看完涨知识了！建议收藏"
    }

    return templates.get(theme, templates["通用"])

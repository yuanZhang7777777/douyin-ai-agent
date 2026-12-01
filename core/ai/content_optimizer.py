import os
from typing import Dict, List
from core.ai.vision import QwenVLClient


CONTENT_OPTIMIZER_PROMPT = """你是一个专业的抖音内容优化师。请根据以下信息优化视频标题和文案。

优化要求：
1. 标题要简洁有力，15-30字最佳
2. 使用数字、疑问句或感叹句增加吸引力
3. 文案要引导用户互动和关注
4. 合理使用话题标签（#开头）
5. 符合抖音平台风格
"""


def optimize_title(original_title: str = None, video_path: str = None,
                  keywords: List[str] = None) -> Dict:
    """
    优化视频标题

    参数:
    - original_title: 原始标题（如果有）
    - video_path: 视频文件路径（用于分析内容）
    - keywords: 用户提供的关键词列表

    返回: {
        "success": bool,
        "optimized_title": str,     # 优化后的标题
        "suggestions": [str],       # 其他建议标题
        "keywords_used": [str]      # 使用的关键词
    }
    """
    try:
        client = QwenVLClient()

        video_analysis = None
        if video_path and os.path.exists(video_path):
            video_analysis = _analyze_video_content(video_path)

        optimization_context = _build_optimization_context(original_title, keywords, video_analysis)

        prompt = f"""{CONTENT_OPTIMIZER_PROMPT}

请基于以下信息，生成10个优化后的标题：

{optimization_context}

要求每个标题单独一行，用数字编号。
"""

        result = client.analyze_text(
            text=prompt,
            prompt="你是一个专业的抖音标题策划师，请根据信息生成优化标题。"
        )

        if not result.get("success"):
            return {
                "success": False,
                "error": result.get("error", "AI 调用失败"),
                "optimized_title": original_title or "",
                "suggestions": [],
                "keywords_used": keywords or []
            }

        optimized_titles = _parse_optimized_titles(result.get("text", ""))

        if not optimized_titles:
            optimized_titles = _generate_fallback_optimized_titles(keywords, video_analysis)

        return {
            "success": True,
            "optimized_title": optimized_titles[0],
            "suggestions": optimized_titles[1:6],
            "keywords_used": keywords or []
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "optimized_title": original_title or "",
            "suggestions": [],
            "keywords_used": keywords or []
        }


def _analyze_video_content(video_path: str) -> Dict:
    try:
        import cv2
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {}

        frames = []
        for i in range(3):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i * 30)
            ret, frame = cap.read()
            if ret:
                temp_path = f"temp_optimize_frame_{i}.jpg"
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
                "简洁描述这个视频的核心内容和主题"
            )
            if result.get("success"):
                descriptions.append(result.get("result", ""))

        for frame_path in frames:
            if os.path.exists(frame_path):
                os.remove(frame_path)

        return {
            "descriptions": descriptions,
            "theme": _extract_theme_keyword(descriptions)
        }

    except Exception as e:
        return {}


def _build_optimization_context(original_title: str, keywords: List[str], video_analysis: Dict) -> str:
    context_parts = []

    if original_title:
        context_parts.append(f"原始标题：{original_title}")

    if keywords:
        context_parts.append(f"用户关键词：{', '.join(keywords)}")

    if video_analysis and video_analysis.get("descriptions"):
        context_parts.append(f"视频内容：{' '.join(video_analysis['descriptions'][:2])}")

    return "\n".join(context_parts) if context_parts else "无额外信息"


def _parse_optimized_titles(text: str) -> List[str]:
    lines = text.strip().split("\n")
    titles = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        for char in "1234567890.、)）":
            line = line.lstrip(char)

        line = line.strip()
        if line and 5 <= len(line) <= 50:
            titles.append(line)

    return titles[:10]


def _extract_theme_keyword(descriptions: List[str]) -> str:
    combined = " ".join(descriptions).lower()

    theme_keywords = {
        "美食教程": ["美食", "做菜", "烹饪", "菜谱", "煮"],
        "生活技巧": ["技巧", "方法", "学会", "妙招", "生活"],
        "搞笑娱乐": ["搞笑", "有趣", "笑", "娱乐", "逗"],
        "知识科普": ["知识", "科普", "原理", "原因", "为什么"],
        "情感励志": ["情感", "励志", "感动", "温暖", "治愈"],
        "时尚美妆": ["穿搭", "时尚", "美妆", "打扮", "化妆"]
    }

    for theme, keywords in theme_keywords.items():
        if any(kw in combined for kw in keywords):
            return theme

    return "通用"


def _generate_fallback_optimized_titles(keywords: List[str], video_analysis: Dict) -> List[str]:
    theme = video_analysis.get("theme", "通用") if video_analysis else "通用"

    templates = {
        "美食教程": [
            "这个做法太绝了！学会了天天都想吃",
            "原来这么简单！小白也能变大厨",
            "学会这招，隔壁小孩都馋哭了",
            "这个食谱太厉害了！建议收藏",
            "厨房新手必看！入门级教程"
        ],
        "生活技巧": [
            "这个技巧太有用了！后悔现在才知道",
            "原来这么简单！活了这么多年才知道",
            "学会了受用终身！建议收藏备用",
            "这个方法太绝了！省时又省力",
            "生活小妙招！看完涨知识了"
        ],
        "搞笑娱乐": [
            "笑到停不下来！最后这波操作太意外",
            "太有才了！忍不住看了三遍",
            "这也太搞笑了吧！笑死我了",
            "最后一个神转折！猜不到结局",
            "笑到肚子疼！这创意太绝了"
        ],
        "知识科普": [
            "涨知识了！原来事情是这样的",
            "揭秘！你不知道的秘密",
            "深度解析！看完恍然大悟",
            "科普时间！你想知道的都在这里",
            "原来如此！看完长知识了"
        ],
        "情感励志": [
            "看完沉默了！这个故事太戳心了",
            "太感人了！忍不住红了眼眶",
            "励志！看完充满了力量",
            "温暖人心！这就是爱的样子",
            "治愈！心情不好的时候看看"
        ],
        "通用": [
            "看完涨知识了！建议收藏",
            "这个内容太棒了！错过可惜",
            "太实用了！学会了受用终身",
            "强烈推荐！内容真的很好",
            "干货满满！建议先收藏再看"
        ]
    }

    return templates.get(theme, templates["通用"])

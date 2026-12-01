import os
from typing import Dict, List
from core.ai.vision import QwenVLClient


def analyze_video(video_path: str) -> Dict:
    try:
        if not os.path.exists(video_path):
            return {
                "success": False,
                "error": "视频文件不存在"
            }

        frames = _extract_key_frames(video_path)

        if not frames:
            return {
                "success": False,
                "error": "无法提取视频帧"
            }

        client = QwenVLClient()
        analysis = client.analyze_video_frames(frames)

        generated_text = _generate_promotion_text(analysis)

        return {
            "success": True,
            "summary": analysis.get("summary", ""),
            "highlights": analysis.get("highlights", []),
            "captions": analysis.get("captions", []),
            "generated_text": generated_text,
            "tags": analysis.get("tags", [])
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def _extract_key_frames(video_path: str, max_frames: int = 5) -> List[str]:
    frames = []
    temp_dir = "temp_frames"
    os.makedirs(temp_dir, exist_ok=True)

    try:
        import cv2

        cap = cv2.VideoCapture(video_path)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        if total_frames == 0:
            return frames

        interval = max(1, total_frames // max_frames)

        for i in range(max_frames):
            frame_pos = i * interval
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_pos)
            ret, frame = cap.read()

            if ret:
                frame_path = os.path.join(temp_dir, f"frame_{i}.jpg")
                cv2.imwrite(frame_path, frame)
                frames.append(frame_path)

        cap.release()
    except Exception as e:
        print(f"抽帧失败: {e}")

    return frames


def _generate_promotion_text(analysis: Dict) -> str:
    summary = analysis.get("summary", "")
    highlights = analysis.get("highlights", [])

    text = summary
    if highlights:
        text += "\n\n精彩看点: " + " | ".join(highlights[:3])

    return text

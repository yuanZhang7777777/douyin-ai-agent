import os
import time
import glob
from typing import Dict, List, Optional

from core.device import Device
from core.capabilities.publish_video import publish_video
from core.capabilities.generate_title import generate_title
from core.capabilities.generate_description import generate_description


def scan_videos(source: str) -> List[str]:
    """扫描视频文件，支持目录或单个文件"""
    video_exts = ("*.mp4", "*.mov", "*.avi", "*.mkv", "*.flv", "*.wmv")

    if os.path.isfile(source):
        return [source]

    if os.path.isdir(source):
        videos = []
        for ext in video_exts:
            videos.extend(glob.glob(os.path.join(source, "**", ext), recursive=True))
        videos.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        return videos

    return []


def batch_publish(device: Device, source: str = None, count: int = 0,
                  keywords: List[str] = None, style: str = "吸引人",
                  interval: int = 60, target: str = None) -> Dict:
    """
    批量发布视频

    两种模式：
    - source 为目录/文件路径：扫描本地视频，逐个推送+发布
    - source 为 None：从手机相册按顺序轮发，不重复

    参数:
    - source: 视频文件路径、目录路径，或 None（从手机相册选）
    - count: 发布数量（0=全部）
    - keywords: 关键词列表
    - style: 文案风格
    - interval: 每条视频间隔（秒）
    - target: 设备目标（phone/emulator）
    """
    # 模式 1：有本地视频文件
    if source:
        return _batch_from_local(device, source, count, keywords, style, interval)

    # 模式 2：从手机相册轮发
    return _batch_from_album(device, count, interval)


def _batch_from_local(device: Device, source: str, count: int,
                      keywords: List[str], style: str, interval: int) -> Dict:
    """从本地视频文件批量发布"""
    videos = scan_videos(source)

    if not videos:
        return {"success": False, "error": f"未找到视频文件: {source}"}

    total = len(videos) if count == 0 else min(count, len(videos))
    results = []

    print(f"\n[batch] 扫描到 {len(videos)} 个视频，将发布 {total} 个")
    for i, v in enumerate(videos[:total]):
        print(f"  {i+1}. {os.path.basename(v)}")

    for i, video_path in enumerate(videos[:total]):
        print(f"\n{'='*50}")
        print(f"[batch] === 发布第 {i+1}/{total} 个: {os.path.basename(video_path)} ===")
        print(f"{'='*50}")

        try:
            title_result = generate_title(video_path)
            if not title_result.get("success"):
                print(f"[batch] 标题生成失败: {title_result.get('error')}，跳过")
                results.append({"video": video_path, "success": False, "error": "标题生成失败"})
                continue

            title = title_result["title"]

            desc_result = generate_description(video_path, keywords, style)
            if not desc_result.get("success"):
                print(f"[batch] 描述生成失败: {desc_result.get('error')}，跳过")
                results.append({"video": video_path, "success": False, "error": "描述生成失败"})
                continue

            description = desc_result["description"]
            hashtags = desc_result.get("hashtags", [])
            full_description = description
            if hashtags:
                full_description += "\n\n" + " ".join(hashtags)

            publish_result = publish_video(device, video_path, title, full_description)

            results.append({
                "video": video_path,
                "title": title,
                "success": publish_result.get("success", False),
                "video_id": publish_result.get("video_id"),
                "error": publish_result.get("error")
            })

            if publish_result.get("success"):
                print(f"[batch] 第 {i+1} 个发布成功: {title}")
            else:
                print(f"[batch] 第 {i+1} 个发布失败: {publish_result.get('error')}")

        except Exception as e:
            print(f"[batch] 第 {i+1} 个异常: {e}")
            results.append({"video": video_path, "success": False, "error": str(e)})

        if i < total - 1:
            print(f"[batch] 等待 {interval} 秒后发布下一个...")
            time.sleep(interval)

    success_count = sum(1 for r in results if r.get("success"))
    fail_count = len(results) - success_count

    return {
        "success": fail_count == 0,
        "total": len(results),
        "success_count": success_count,
        "fail_count": fail_count,
        "results": results
    }


def _batch_from_album(device: Device, count: int = 1, interval: int = 60) -> Dict:
    """从手机相册按顺序轮发，不重复已发过的视频"""
    total = max(count, 1)
    results = []

    print(f"\n[batch] 相册轮发模式，将发布 {total} 个视频")

    for i in range(total):
        print(f"\n{'='*50}")
        print(f"[batch] === 发布第 {i+1}/{total} 个（相册轮发）===")
        print(f"{'='*50}")

        try:
            publish_result = publish_video(device, video_path=None)

            results.append({
                "video": f"相册视频 #{publish_result.get('video_index', i)}",
                "title": publish_result.get("title", ""),
                "success": publish_result.get("success", False),
                "video_id": publish_result.get("video_id"),
                "error": publish_result.get("error")
            })

            if publish_result.get("success"):
                print(f"[batch] 第 {i+1} 个发布成功: {publish_result.get('title', '')}")
            else:
                print(f"[batch] 第 {i+1} 个发布失败: {publish_result.get('error')}")

        except Exception as e:
            print(f"[batch] 第 {i+1} 个异常: {e}")
            results.append({"video": f"相册视频 #{i}", "success": False, "error": str(e)})

        if i < total - 1:
            print(f"[batch] 等待 {interval} 秒后发布下一个...")
            time.sleep(interval)

    success_count = sum(1 for r in results if r.get("success"))
    fail_count = len(results) - success_count

    return {
        "success": fail_count == 0,
        "total": len(results),
        "success_count": success_count,
        "fail_count": fail_count,
        "results": results
    }

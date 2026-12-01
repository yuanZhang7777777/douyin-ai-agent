import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.device import Device
from core.capabilities.check_messages import check_messages
from core.capabilities.browse import browse
from core.capabilities.batch_publish import batch_publish, scan_videos
from core.services.message_service import MessageService
from core.services.publish_service import PublishService


def get_device(target=None):
    return Device(target=target)


def device_info_cmd(target=None):
    device = get_device(target)
    if device.connect():
        info = device.device_info()
        print("\n========== 设备信息 ==========")
        print(f"状态: {info['status']}")
        print(f"屏幕尺寸: {info['screen_size']}")
        print(f"当前应用: {info['current_app']}")
        print(f"抖音包名: {info['package']}")
        print("==============================\n")
        return True
    else:
        print("设备连接失败，请检查 ADB 连接和模拟器状态")
        return False


def check_messages_cmd(target=None):
    device = get_device(target)
    device.connect()
    result = check_messages(device)
    print("\n========== 私信检查结果 ==========")
    print(f"成功: {result.get('success')}")
    print(f"有未读: {result.get('has_unread')}")
    print(f"未读数量: {result.get('unread_count')}")
    print(f"发送者: {result.get('senders')}")
    print("==============================\n")
    return result


def auto_reply_cmd(target=None):
    device = get_device(target)
    device.connect()
    service = MessageService(device)
    result = service.auto_reply()
    print("\n========== 自动回复结果 ==========")
    print(f"成功: {result.get('success')}")
    if result.get('unread_count'):
        print(f"未读数量: {result.get('unread_count')}")
    if result.get('replies_sent'):
        print(f"已发送回复: {len(result.get('replies_sent'))}")
        for r in result.get('replies_sent'):
            print(f"  - {r.get('sender')}: {r.get('reply')}")
    print("==============================\n")
    return result


def browse_cmd(duration: int = 30, target=None):
    device = get_device(target)
    device.connect()
    result = browse(device, duration)
    print("\n========== 浏览结果 ==========")
    print(f"成功: {result.get('success')}")
    print(f"浏览时长: {result.get('duration')}秒")
    print(f"滚动次数: {result.get('scroll_count')}")
    print("==============================\n")
    return result


def auto_publish_cmd(video_path: str = None, context: str = None, keywords: str = None, style: str = "吸引人", target=None):
    device = get_device(target)
    device.connect()
    service = PublishService(device)
    kw_list = keywords.split(",") if keywords else None
    result = service.auto_publish(video_path, context, kw_list, style)
    print("\n========== 自动发布结果 ==========")
    print(f"成功: {result.get('success')}")
    if result.get('success'):
        print(f"\n标题: {result.get('title')}")
        print(f"\n描述:\n{result.get('description')}")
        if result.get('video_id'):
            print(f"\n视频ID: {result.get('video_id')}")
            print(f"发布时间: {result.get('post_time')}")
        if result.get('video_index') is not None:
            print(f"相册视频序号: 第{result.get('video_index')+1}个")
    else:
        print(f"错误: {result.get('error')}")
    print("==============================\n")
    return result


def batch_publish_cmd(source: str = None, count: int = 0, keywords: str = None,
                      style: str = "吸引人", interval: int = 60, target=None):
    device = get_device(target)
    if not device.connect():
        print("设备连接失败")
        return

    kw_list = keywords.split(",") if keywords else None
    result = batch_publish(device, source, count, kw_list, style, interval, target)

    print("\n========== 批量发布结果 ==========")
    print(f"总计: {result.get('total')}")
    print(f"成功: {result.get('success_count')}")
    print(f"失败: {result.get('fail_count')}")
    print("\n详情:")
    for i, r in enumerate(result.get('results', []), 1):
        status = "OK" if r.get('success') else "FAIL"
        video_name = r.get('video', '相册视频')
        if video_name and not video_name.startswith("相册"):
            video_name = os.path.basename(video_name)
        print(f"  {i}. [{status}] {video_name} - {r.get('title', r.get('error', ''))}")
    print("==================================\n")
    return result


def scan_videos_cmd(source: str):
    videos = scan_videos(source)
    print(f"\n========== 扫描到 {len(videos)} 个视频 ==========")
    for i, v in enumerate(videos, 1):
        size_mb = os.path.getsize(v) / 1024 / 1024
        print(f"  {i}. {os.path.basename(v)} ({size_mb:.1f}MB)")
    print("========================================\n")


def main():
    parser = argparse.ArgumentParser(description="抖音自动化工具")
    parser.add_argument("command", nargs="?", default="device-info",
                        choices=[
                            "device-info", "check-messages", "auto-reply", "browse",
                            "auto-publish", "batch-publish", "scan-videos"
                        ],
                        help="命令")
    parser.add_argument("--device", "-D", type=str, default=None,
                        help="目标设备: phone(真机) 或 emulator(模拟器)，默认 emulator")
    parser.add_argument("--duration", "-d", type=int, default=30, help="浏览时长（秒）")
    parser.add_argument("--video", "-v", type=str, help="视频文件路径")
    parser.add_argument("--keywords", "-k", type=str, help="关键词（逗号分隔）")
    parser.add_argument("--style", "-s", type=str, default="吸引人",
                        choices=["吸引人", "专业", "简洁", "温情"], help="文案风格")
    parser.add_argument("--count", "-n", type=int, default=0,
                        help="批量发布数量（0=全部）")
    parser.add_argument("--interval", "-i", type=int, default=60,
                        help="批量发布间隔（秒），默认 60")

    args = parser.parse_args()
    target = args.device

    if args.command == "device-info":
        device_info_cmd(target)
    elif args.command == "check-messages":
        check_messages_cmd(target)
    elif args.command == "auto-reply":
        auto_reply_cmd(target)
    elif args.command == "browse":
        browse_cmd(args.duration, target)
    elif args.command == "auto-publish":
        auto_publish_cmd(args.video, keywords=args.keywords, style=args.style, target=target)
    elif args.command == "batch-publish":
        source = args.video or None
        batch_publish_cmd(source, args.count, args.keywords, args.style, args.interval, target)
    elif args.command == "scan-videos":
        source = args.video or "."
        scan_videos_cmd(source)


if __name__ == "__main__":
    main()

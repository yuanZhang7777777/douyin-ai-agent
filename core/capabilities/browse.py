import time
import random
from typing import Dict
from core.humanize import random_delay

DOUYIN_PACKAGE = "com.ss.android.ugc.aweme"


def browse(device, duration: int = 30) -> Dict:
    start_time = time.time()
    scroll_count = 0
    errors = []

    # 先确保在抖音首页视频流
    _ensure_feed(device)

    while time.time() - start_time < duration:
        try:
            # 每次操作前检查是否还在抖音
            if not _on_feed(device):
                _ensure_feed(device)

            random_delay(2.0, 6.0)

            # 只做滑动和停留，不做随机点击（避免跳出视频流）
            action = random.choices(
                ["scroll", "stay", "like"],
                weights=[60, 30, 10]
            )[0]

            if action == "scroll":
                _random_scroll(device)
                scroll_count += 1
            elif action == "stay":
                random_delay(1.0, 3.0)
            elif action == "like":
                _double_tap_like(device)

        except Exception as e:
            errors.append(str(e))
            try:
                device.press_back()
                random_delay(1.0, 2.0)
            except:
                pass

    return {
        "success": len(errors) == 0,
        "duration": duration,
        "scroll_count": scroll_count,
        "errors": errors if errors else None
    }


def scroll_up(device, times: int = 1) -> Dict:
    try:
        width, height = device.get_screen_size()

        for _ in range(times):
            device.swipe(width // 2, int(height * 0.7), width // 2, int(height * 0.3))
            random_delay(0.5, 1.5)

        return {
            "success": True,
            "action": "scroll_up",
            "times": times
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def scroll_down(device, times: int = 1) -> Dict:
    try:
        width, height = device.get_screen_size()

        for _ in range(times):
            device.swipe(width // 2, int(height * 0.3), width // 2, int(height * 0.7))
            random_delay(0.5, 1.5)

        return {
            "success": True,
            "action": "scroll_down",
            "times": times
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def random_wait(min_sec: float = 1.0, max_sec: float = 5.0) -> Dict:
    random_delay(min_sec, max_sec)
    return {"success": True, "action": "random_wait"}


def _ensure_feed(device):
    """确保在抖音首页视频流"""
    d = device.session
    try:
        current = d.app_current()
        if current.get("package") != DOUYIN_PACKAGE:
            d.app_start(DOUYIN_PACKAGE)
            random_delay(3.0, 5.0)
    except:
        d.app_start(DOUYIN_PACKAGE)
        random_delay(3.0, 5.0)


def _on_feed(device) -> bool:
    """检查是否在抖音视频流页面"""
    try:
        current = device.session.app_current()
        return current.get("package") == DOUYIN_PACKAGE
    except:
        return False


def _random_scroll(device):
    width, height = device.get_screen_size()

    # 避开底部导航栏（底部15%是系统导航区域）
    start_x = random.randint(int(width * 0.3), int(width * 0.7))
    start_y = random.randint(int(height * 0.5), int(height * 0.7))
    end_x = random.randint(int(width * 0.3), int(width * 0.7))
    end_y = random.randint(int(height * 0.2), int(height * 0.4))

    duration = random.uniform(0.3, 0.8)

    device.swipe(start_x, start_y, end_x, end_y, duration)


def _double_tap_like(device):
    """双击点赞（模拟真人在视频内容区双击）"""
    width, height = device.get_screen_size()
    x = random.randint(int(width * 0.3), int(width * 0.7))
    y = random.randint(int(height * 0.3), int(height * 0.6))
    d = device.session
    d.click(x, y)
    time.sleep(0.05)
    d.click(x, y)

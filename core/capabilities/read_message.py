import xml.etree.ElementTree as ET
import re
import time
from typing import Dict, List
from core.humanize import random_delay

DOUYIN_PACKAGE = "com.ss.android.ugc.aweme"


def read_message(device, sender: str = None) -> Dict:
    try:
        if sender:
            entered = _enter_chat(device, sender)
            if not entered:
                return {"success": False, "error": f"无法进入 {sender} 的聊天", "sender": sender, "messages": []}
            time.sleep(2)

        messages = _parse_messages(device)

        return {
            "success": True,
            "sender": sender or "unknown",
            "messages": messages,
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "sender": sender or "unknown",
            "messages": [],
        }


def _enter_chat(device, sender: str) -> bool:
    """确保在消息页，然后点击进入发送者的聊天"""
    d = device.session

    # 确保在消息页面
    xml = d.dump_hierarchy()
    if "互动消息" not in xml and "系统通知" not in xml and "发起聊天" not in xml:
        # 不在消息页，先导航过去
        from core.capabilities.check_messages import _navigate_to_messages
        _navigate_to_messages(device)
        time.sleep(2)

    # 点击发送者名称进入聊天
    try:
        el = d(text=sender)
        if el.exists(timeout=5):
            el.click()
            random_delay(1.5, 2.5)
            return True
    except Exception:
        pass

    # 找不到精确匹配，尝试部分匹配
    try:
        el = d(textContains=sender)
        if el.exists(timeout=3):
            el.click()
            random_delay(1.5, 2.5)
            return True
    except Exception:
        pass

    print(f"[read_message] 未找到发送者: {sender}")
    return False


def _parse_messages(device) -> List[Dict]:
    """从聊天页面解析消息列表 — 纯布局分析"""
    messages = []
    try:
        xml = device.get_xml()
        root = ET.fromstring(xml)

        width, height = device.get_screen_size()

        all_items = []
        for elem in root.iter():
            text = (elem.get("text") or "").strip()
            if not text or len(text) < 1:
                continue
            bounds = elem.get("bounds") or ""
            m = re.findall(r"\[(\d+),(\d+)\]", bounds)
            if len(m) < 2:
                continue
            x1, y1 = int(m[0][0]), int(m[0][1])
            x2, y2 = int(m[1][0]), int(m[1][1])
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2

            # 排除底部输入区域和顶部标题栏
            if cy > height - 200 or cy < 100:
                continue

            all_items.append({"text": text, "cx": cx, "cy": cy})

        all_items.sort(key=lambda e: e["cy"])

        # 去重：同一 y 位置附近只保留一个
        seen_y = []
        skip_texts = {"发送消息", "说点什么", "表情", "礼物", "更多", "语音", "图片"}
        for item in all_items:
            if item["text"] in skip_texts:
                continue
            is_dup = False
            for sy in seen_y:
                if abs(item["cy"] - sy) < 30:
                    is_dup = True
                    break
            if is_dup:
                continue
            seen_y.append(item["cy"])

            is_mine = item["cx"] > width // 2
            messages.append({"text": item["text"], "is_mine": is_mine})

    except Exception as e:
        print(f"[read_message] 解析消息失败: {e}")

    return messages

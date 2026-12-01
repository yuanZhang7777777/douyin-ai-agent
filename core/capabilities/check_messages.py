import xml.etree.ElementTree as ET
import re
from typing import Dict, List
import time

from core.humanize import random_delay

DOUYIN_PACKAGE = "com.ss.android.ugc.aweme"


def check_messages(device) -> Dict:
    try:
        _ensure_douyin(device)
        _navigate_to_messages(device)
        time.sleep(2)

        xml = device.get_xml()
        unread_chats = _parse_message_list(xml)

        has_unread = len(unread_chats) > 0
        senders = [chat["sender"] for chat in unread_chats]
        unread_count = sum(chat["unread_count"] for chat in unread_chats)

        return {
            "success": True,
            "has_unread": has_unread,
            "unread_count": unread_count,
            "senders": senders,
            "chats": unread_chats
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "has_unread": False,
            "unread_count": 0,
            "senders": [],
            "chats": []
        }


def _ensure_douyin(device):
    """确保抖音在前台"""
    d = device.session
    try:
        current = d.app_current()
        if current.get("package") == DOUYIN_PACKAGE:
            return
    except Exception:
        pass

    d.app_start(DOUYIN_PACKAGE)
    for i in range(15):
        time.sleep(2)
        try:
            current = d.app_current()
            if current.get("package") == DOUYIN_PACKAGE:
                return
        except Exception:
            pass


def _navigate_to_messages(device):
    """导航到抖音消息页面"""
    d = device.session
    xml = device.get_xml()

    # 已经在消息页
    if '消息' in xml and ('互动消息' in xml or '新关注' in xml or '系统通知' in xml):
        return

    # 点底部消息按钮
    for sel in [
        lambda: d(description="消息"),
        lambda: d(text="消息"),
    ]:
        try:
            el = sel()
            if el.exists(timeout=3):
                el.click()
                random_delay(2.0, 3.0)
                _dismiss_popups(device)
                return
        except Exception:
            continue


def _dismiss_popups(device):
    """关闭各种弹窗"""
    d = device.session
    for t in ["我知道了", "确定", "关闭", "以后再说", "暂不", "跳过"]:
        try:
            if d(text=t).exists(timeout=0.5):
                d(text=t).click()
                random_delay(0.5, 1.0)
                return
        except Exception:
            pass


def _parse_message_list(xml: str) -> List[Dict]:
    """解析消息页面的聊天列表 — 纯文本+布局分析"""
    chats = []
    try:
        root = ET.fromstring(xml)

        all_items = []
        for elem in root.iter():
            text = (elem.get("text") or "").strip()
            if not text:
                continue
            bounds = elem.get("bounds") or ""
            m = re.findall(r"\[(\d+),(\d+)\]", bounds)
            if len(m) < 2:
                continue
            x1, y1 = int(m[0][0]), int(m[0][1])
            x2, y2 = int(m[1][0]), int(m[1][1])
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            all_items.append({"text": text, "cx": cx, "cy": cy})

        if not all_items:
            return chats

        system_labels = {"新关注我的", "互动消息", "系统通知", "服务通知", "限时日常", "状态设置",
                         "消息", "发起聊天", "创建群聊", "通讯录"}

        all_items.sort(key=lambda e: e["cy"])
        rows = []
        for item in all_items:
            if item["text"] in system_labels:
                continue
            matched = False
            for row in rows:
                if abs(row[0]["cy"] - item["cy"]) < 60:
                    row.append(item)
                    row.sort(key=lambda e: e["cx"])
                    matched = True
                    break
            if not matched:
                rows.append([item])

        for row in rows:
            if len(row) < 2:
                continue

            sender = ""
            preview = ""
            unread_count = 0

            for item in row:
                t = item["text"]
                if not sender and item["cx"] < 400 and len(t) <= 20:
                    sender = t
                elif t.isdigit() and len(t) <= 3 and item["cx"] > 500:
                    unread_count = int(t)
                elif len(t) > 2 and not t.isdigit():
                    preview = t

            if sender and (preview or unread_count > 0):
                chats.append({
                    "sender": sender,
                    "preview": preview,
                    "unread_count": unread_count
                })

    except Exception as e:
        print(f"[check_messages] 解析消息列表失败: {e}")

    return chats

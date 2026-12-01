import time
from typing import Dict
from core.humanize import random_delay

DOUYIN_PACKAGE = "com.ss.android.ugc.aweme"


def send_reply(device, recipient: str, text: str) -> Dict:
    try:
        d = device.session

        # 找输入框 — 用 text/description/class 选择器
        input_found = False
        for sel in [
            lambda: d(text="发送消息"),
            lambda: d(description="输入框"),
            lambda: d(text="说点什么..."),
            lambda: d(textContains="发消息"),
            lambda: d(className="android.widget.EditText"),
        ]:
            try:
                el = sel()
                if el.exists(timeout=2):
                    random_delay(0.3, 0.8)
                    el.click()
                    input_found = True
                    break
            except Exception:
                continue

        if not input_found:
            return {"success": False, "error": "未找到输入框"}

        random_delay(0.5, 1.0)
        d.send_keys(text)
        random_delay(0.3, 0.6)

        # 找发送按钮
        sent = False
        for sel in [
            lambda: d(text="发送"),
            lambda: d(description="发送"),
            lambda: d(descriptionMatches=".*发送.*"),
        ]:
            try:
                el = sel()
                if el.exists(timeout=3):
                    el.click()
                    sent = True
                    break
            except Exception:
                continue

        if not sent:
            d.press("enter")

        random_delay(1.0, 2.0)

        # 发完后按返回，回到消息列表
        d.press("back")
        random_delay(1.0, 2.0)

        return {
            "success": True,
            "recipient": recipient,
            "text": text,
            "message_id": f"msg_{int(time.time())}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "recipient": recipient,
            "text": text
        }

from typing import Dict
from core.ai.vision import QwenVLClient


# 敏感词替换表（抖音会检测和限流的词汇）
SENSITIVE_WORDS = {
    "微信": "卫星",
    "加微信": "加卫星",
    "微信号": "卫星号",
    "加我微信": "加我卫星",
    "VX": "卫星",
    "vx": "卫星",
    "加V": "加卫星",
    "转账": "转款",
    "付款": "付钱",
    "价格": "多少",
    "多少钱": "多少",
    "购买": "拿下",
    "下单": "安排",
    "私聊": "滴滴",
    "关注我": "点个关注",
    "直播": "播播",
    "卖": "出",
    "卖货": "出货",
}

# 引流业务信息
BUSINESS_INFO = {
    "product": "自动化视频发布工具",
    "contact": "卫星 123456",
    "keywords": ["自动化", "视频发布", "批量发布", "抖音运营", "自动发布"],
}

LEAD_SYSTEM_PROMPT = """你是抖音账号的客服，推广自动化视频发布工具。

你的唯一目标：让用户加卫星 123456 了解详情。

规则：
- 像真人聊天，口语化，最多2句话
- 不管用户说什么，都要往"加卫星"引导
- "微信"必须说成"卫星"
- 不要用表情符号
- 不要解释产品细节，只说"加我卫星聊"
- 不要超过30个字

示例回复：
- "在的，加我卫星 123456 聊"
- "有的，卫星 123456 加我了解下"
- "嗯嗯，具体加卫星 123456 我发你看"
- "可以呀，卫星 123456 发你详情"
"""


def generate_reply(context: Dict) -> str:
    sender = context.get("sender", "用户")
    messages = context.get("messages", [])
    context_screenshot = context.get("context_screenshot")

    conversation = _build_conversation_text(messages)

    prompt = f"""用户 '{sender}' 发来了消息：
{conversation}

请生成一条自然的回复（只输出回复文本）："""

    try:
        client = QwenVLClient()

        result = client.analyze_text(text=prompt, prompt=LEAD_SYSTEM_PROMPT)
        if result.get("success"):
            reply = result.get("text", "").strip()
            return _replace_sensitive(reply)

    except Exception as e:
        print(f"[reply_generator] AI 回复生成失败: {e}")

    return _fallback_reply(conversation)


def _replace_sensitive(text: str) -> str:
    """替换敏感词"""
    for old, new in SENSITIVE_WORDS.items():
        text = text.replace(old, new)
    return text


def _build_conversation_text(messages: list) -> str:
    if not messages:
        return "（用户刚发来消息，没有历史记录）"

    lines = []
    for msg in messages:
        is_mine = msg.get("is_mine", False)
        text = msg.get("text", "")
        speaker = "我方" if is_mine else "用户"
        lines.append(f"{speaker}: {text}")

    return "\n".join(lines)


def _fallback_reply(conversation: str) -> str:
    """AI 不可用时的备用回复"""
    return "在的，加我卫星 123456 聊"

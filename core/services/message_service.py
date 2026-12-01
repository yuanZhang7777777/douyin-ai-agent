from typing import Dict
from core.capabilities.check_messages import check_messages
from core.capabilities.read_message import read_message
from core.capabilities.send_reply import send_reply
from core.ai.reply_generator import generate_reply


class MessageService:
    def __init__(self, device):
        self.device = device

    def auto_reply(self) -> Dict:
        check_result = check_messages(self.device)

        if not check_result.get("success"):
            return {
                "success": False,
                "error": check_result.get("error", "检查消息失败"),
                "stage": "check_messages"
            }

        if not check_result.get("has_unread"):
            return {
                "success": True,
                "action": "no_unread",
                "message": "没有未读消息"
            }

        senders = check_result.get("senders", [])
        unread_count = check_result.get("unread_count", 0)

        replies_sent = []

        for sender in senders:
            read_result = read_message(self.device, sender)

            if not read_result.get("success"):
                # 进入聊天失败，跳过这个发送者
                print(f"[message_service] 跳过 {sender}: {read_result.get('error')}")
                continue

            context = {
                "sender": sender,
                "messages": read_result.get("messages", []),
            }

            reply_text = generate_reply(context)

            send_result = send_reply(self.device, sender, reply_text)

            if send_result.get("success"):
                replies_sent.append({
                    "sender": sender,
                    "reply": reply_text,
                    "message_id": send_result.get("message_id")
                })

        return {
            "success": True,
            "unread_count": unread_count,
            "replies_sent": replies_sent,
            "total_replies": len(replies_sent)
        }

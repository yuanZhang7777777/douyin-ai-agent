import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from core.capabilities.check_messages import check_messages
from core.capabilities.read_message import read_message
from core.capabilities.send_reply import send_reply
from core.services.message_service import MessageService
from core.device import Device


class DouyinMessagingSkill:
    name = "douyin_messaging"
    description = "抖音私信自动回复技能"

    def __init__(self):
        self.device = Device()
        self.message_service = MessageService(self.device)

    def check_messages(self) -> dict:
        return check_messages(self.device)

    def read_message(self, sender: str) -> dict:
        return read_message(self.device, sender)

    def send_reply(self, recipient: str, text: str) -> dict:
        return send_reply(self.device, recipient, text)

    def auto_reply(self) -> dict:
        return self.message_service.auto_reply()

    def execute(self, action: str, **kwargs) -> dict:
        if action == "check_messages":
            return self.check_messages()
        elif action == "read_message":
            return self.read_message(kwargs.get("sender", ""))
        elif action == "send_reply":
            return self.send_reply(
                kwargs.get("recipient", ""),
                kwargs.get("text", "")
            )
        elif action == "auto_reply":
            return self.auto_reply()
        else:
            return {"error": f"未知动作: {action}"}


def get_skill():
    return DouyinMessagingSkill()


if __name__ == "__main__":
    skill = get_skill()
    result = skill.check_messages()
    print(result)

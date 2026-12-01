from typing import Dict
from agent_adapters.base import BaseAdapter
from core.capabilities.check_messages import check_messages
from core.capabilities.read_message import read_message
from core.capabilities.send_reply import send_reply
from core.capabilities.browse import browse


WORKBUDDY_TOOLS = [
    {
        "name": "douyin_check_messages",
        "description": "检查抖音私信未读消息",
        "parameters": {},
        "returns": "dict"
    },
    {
        "name": "douyin_read_messages",
        "description": "读取指定用户的私信",
        "parameters": {"sender": "string"},
        "returns": "dict"
    },
    {
        "name": "douyin_send_reply",
        "description": "发送私信回复",
        "parameters": {"recipient": "string", "text": "string"},
        "returns": "dict"
    },
    {
        "name": "douyin_auto_publish",
        "description": "从手机相册自动发布视频",
        "parameters": {},
        "returns": "dict"
    },
    {
        "name": "douyin_browse",
        "description": "浏览抖音养号",
        "parameters": {"duration": "int"},
        "returns": "dict"
    }
]


class WorkBuddyAdapter(BaseAdapter):
    name = "workbuddy"
    description = "WorkBuddy Agent 适配器"

    def get_tools(self) -> list:
        return WORKBUDDY_TOOLS

    def execute_tool(self, tool_name: str, **kwargs) -> Dict:
        if not self.device:
            from core.device import Device
            self.device = Device()
            self.device.connect()

        tool_handlers = {
            "douyin_check_messages": lambda: check_messages(self.device),
            "douyin_read_messages": lambda: read_message(self.device, kwargs.get("sender", "")),
            "douyin_send_reply": lambda: send_reply(self.device, kwargs.get("recipient", ""), kwargs.get("text", "")),
            "douyin_auto_publish": lambda: self._auto_publish(),
            "douyin_browse": lambda: browse(self.device, kwargs.get("duration", 30)),
        }

        handler = tool_handlers.get(tool_name)
        if handler:
            return handler()

        return {"success": False, "error": f"未知工具: {tool_name}"}

    def _auto_publish(self) -> Dict:
        from core.services.publish_service import PublishService
        service = PublishService(self.device)
        return service.auto_publish()

import os
import sys
import subprocess
from typing import Dict
from agent_adapters.base import BaseAdapter


HERMES_TOOLS = [
    {
        "name": "auto_publish",
        "description": "从手机相册自动发布视频到抖音（AI自动选视频+生成文案）",
        "input": {},
        "output": {"success": "boolean", "title": "string", "video_id": "string", "post_time": "string"}
    },
    {
        "name": "check_messages",
        "description": "检查抖音私信未读消息",
        "input": {},
        "output": {"has_unread": "boolean", "unread_count": "int", "senders": "array"}
    },
    {
        "name": "send_reply",
        "description": "发送私信回复给指定用户",
        "input": {"recipient": "string", "text": "string"},
        "output": {"success": "boolean", "message_id": "string"}
    },
    {
        "name": "browse_douyin",
        "description": "模拟真人浏览抖音养号",
        "input": {"duration": "int (optional, default 30) - 浏览时长秒数"},
        "output": {"success": "boolean", "scroll_count": "int"}
    }
]


class HermesAdapter(BaseAdapter):
    name = "hermes"
    description = "Hermes Agent 适配器 - 自动发布、私信管理、浏览养号"

    def get_tools(self) -> list:
        return HERMES_TOOLS

    def execute_tool(self, tool_name: str, **kwargs) -> Dict:
        handlers = {
            "auto_publish": self._auto_publish,
            "check_messages": self._check_messages,
            "send_reply": self._send_reply,
            "browse_douyin": lambda: self._browse_douyin(kwargs.get("duration", 30)),
        }

        handler = handlers.get(tool_name)
        if handler:
            return handler()

        return {"success": False, "error": f"未知工具: {tool_name}"}

    def _auto_publish(self) -> Dict:
        from core.services.publish_service import PublishService
        if not self.device:
            from core.device import Device
            self.device = Device()
            self.device.connect()
        service = PublishService(self.device)
        return service.auto_publish()

    def _check_messages(self) -> Dict:
        from core.capabilities.check_messages import check_messages
        if not self.device:
            from core.device import Device
            self.device = Device()
            self.device.connect()
        return check_messages(self.device)

    def _send_reply(self, **kwargs) -> Dict:
        from core.capabilities.send_reply import send_reply
        if not self.device:
            from core.device import Device
            self.device = Device()
            self.device.connect()
        return send_reply(self.device, kwargs.get("recipient", ""), kwargs.get("text", ""))

    def _browse_douyin(self, duration: int = 30) -> Dict:
        from core.capabilities.browse import browse
        if not self.device:
            from core.device import Device
            self.device = Device()
            self.device.connect()
        return browse(self.device, duration)

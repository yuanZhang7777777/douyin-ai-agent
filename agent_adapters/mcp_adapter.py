from typing import Dict
from agent_adapters.base import BaseAdapter
from core.capabilities.check_messages import check_messages
from core.capabilities.read_message import read_message
from core.capabilities.send_reply import send_reply
from core.capabilities.browse import browse, scroll_up, scroll_down


MCP_TOOLS = [
    {
        "name": "check_unread_messages",
        "description": "检查抖音是否有未读私信消息",
        "input": {},
        "output": {"has_unread": "bool", "unread_count": "int", "senders": "list"}
    },
    {
        "name": "read_messages",
        "description": "读取指定发送者的私信内容",
        "input": {"sender": "str"},
        "output": {"messages": "list", "context_screenshot": "str"}
    },
    {
        "name": "send_reply",
        "description": "发送私信回复给指定用户",
        "input": {"recipient": "str", "text": "str"},
        "output": {"success": "bool", "message_id": "str"}
    },
    {
        "name": "auto_publish",
        "description": "从手机相册自动发布视频到抖音（不指定视频文件，AI自动选+生成文案）",
        "input": {},
        "output": {"success": "bool", "title": "str", "video_id": "str"}
    },
    {
        "name": "browse_douyin",
        "description": "模拟真人浏览抖音（刷视频）",
        "input": {"duration": "int (秒)"},
        "output": {"scroll_count": "int"}
    },
    {
        "name": "scroll_up",
        "description": "向上滚动页面",
        "input": {"times": "int"},
        "output": {"success": "bool"}
    },
    {
        "name": "scroll_down",
        "description": "向下滚动页面",
        "input": {"times": "int"},
        "output": {"success": "bool"}
    }
]


class MCPAdapter(BaseAdapter):
    name = "mcp"
    description = "Model Context Protocol 适配器"

    def get_tools(self) -> list:
        return MCP_TOOLS

    def execute_tool(self, tool_name: str, **kwargs) -> Dict:
        if not self.device:
            from core.device import Device
            self.device = Device()
            self.device.connect()

        tool_handlers = {
            "check_unread_messages": lambda: check_messages(self.device),
            "read_messages": lambda: read_message(self.device, kwargs.get("sender", "")),
            "send_reply": lambda: send_reply(self.device, kwargs.get("recipient", ""), kwargs.get("text", "")),
            "auto_publish": lambda: self._auto_publish(),
            "browse_douyin": lambda: browse(self.device, kwargs.get("duration", 30)),
            "scroll_up": lambda: scroll_up(self.device, kwargs.get("times", 1)),
            "scroll_down": lambda: scroll_down(self.device, kwargs.get("times", 1)),
        }

        handler = tool_handlers.get(tool_name)
        if handler:
            return handler()

        return {"success": False, "error": f"未知工具: {tool_name}"}

    def _auto_publish(self) -> Dict:
        from core.services.publish_service import PublishService
        service = PublishService(self.device)
        return service.auto_publish()

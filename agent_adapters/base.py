from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseAdapter(ABC):
    def __init__(self, device=None):
        self.device = device

    @abstractmethod
    def get_tools(self) -> list:
        pass

    @abstractmethod
    def execute_tool(self, tool_name: str, **kwargs) -> Dict:
        pass

    def format_response(self, result: Any) -> Dict:
        return {
            "success": result.get("success", True),
            "data": result,
            "error": result.get("error")
        }

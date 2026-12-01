import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from core.capabilities.browse import browse, scroll_up, scroll_down
from core.device import Device
from core.humanize import random_delay


class DouyinBrowseSkill:
    name = "douyin_browse"
    description = "抖音浏览技能"

    def __init__(self):
        self.device = Device()

    def browse(self, duration: int = 30) -> dict:
        return browse(self.device, duration)

    def scroll_up(self, times: int = 1) -> dict:
        return scroll_up(self.device, times)

    def scroll_down(self, times: int = 1) -> dict:
        return scroll_down(self.device, times)

    def random_wait(self, min_sec: float = 1.0, max_sec: float = 5.0) -> dict:
        random_delay(min_sec, max_sec)
        return {"success": True, "action": "random_wait"}

    def execute(self, action: str, **kwargs) -> dict:
        if action == "browse":
            return self.browse(kwargs.get("duration", 30))
        elif action == "scroll_up":
            return self.scroll_up(kwargs.get("times", 1))
        elif action == "scroll_down":
            return self.scroll_down(kwargs.get("times", 1))
        elif action == "random_wait":
            return self.random_wait(
                kwargs.get("min_sec", 1.0),
                kwargs.get("max_sec", 5.0)
            )
        else:
            return {"error": f"未知动作: {action}"}


def get_skill():
    return DouyinBrowseSkill()


if __name__ == "__main__":
    skill = get_skill()
    result = skill.browse()
    print(result)

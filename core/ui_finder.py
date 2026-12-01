"""
已废弃 (DEPRECATED) — 请使用 uiautomator2 选择器代替。

用法示例：
  # 旧方式（已废弃）
  finder = UIFinder(device)
  x, y = finder.find_by_text("发送")
  device.click(x, y)

  # 新方式（推荐）
  d = device.session
  d(text="发送").click()
"""
import time
import xml.etree.ElementTree as ET
from typing import Optional, Tuple
import warnings


class UIFinder:
    def __init__(self, device):
        warnings.warn("UIFinder 已废弃，请使用 device.session(text=...).click() 等 uiautomator2 选择器", DeprecationWarning, stacklevel=2)
        self.device = device

    def find_by_text(self, text: str, timeout: float = 10) -> Optional[Tuple[int, int]]:
        start_time = time.time()
        while time.time() - start_time < timeout:
            xml = self.device.get_xml()
            bounds = self._extract_bounds_by_text(xml, text)
            if bounds:
                center_x, center_y = self._get_center(bounds)
                return (center_x, center_y)
            time.sleep(0.5)

        return None

    def find_by_id(self, resource_id: str, timeout: float = 10) -> Optional[Tuple[int, int]]:
        start_time = time.time()
        while time.time() - start_time < timeout:
            xml = self.device.get_xml()
            bounds = self._extract_bounds_by_id(xml, resource_id)
            if bounds:
                center_x, center_y = self._get_center(bounds)
                return (center_x, center_y)
            time.sleep(0.5)

        return None

    def find_by_description(self, description: str, timeout: float = 10) -> Optional[Tuple[int, int]]:
        start_time = time.time()
        while time.time() - start_time < timeout:
            xml = self.device.get_xml()
            bounds = self._extract_bounds_by_description(xml, description)
            if bounds:
                center_x, center_y = self._get_center(bounds)
                return (center_x, center_y)
            time.sleep(0.5)

        return None

    def _extract_bounds_by_text(self, xml: str, text: str) -> Optional[str]:
        try:
            root = ET.fromstring(xml)
            for elem in root.iter():
                if elem.get("text") == text:
                    return elem.get("bounds")
            return None
        except:
            return None

    def _extract_bounds_by_id(self, xml: str, resource_id: str) -> Optional[str]:
        try:
            root = ET.fromstring(xml)
            for elem in root.iter():
                if resource_id in (elem.get("resource-id") or ""):
                    return elem.get("bounds")
            return None
        except:
            return None

    def _extract_bounds_by_description(self, xml: str, description: str) -> Optional[str]:
        try:
            root = ET.fromstring(xml)
            for elem in root.iter():
                if elem.get("content-desc") == description:
                    return elem.get("bounds")
            return None
        except:
            return None

    def _get_center(self, bounds: str) -> Tuple[int, int]:
        coords = bounds.replace("[", "").replace("]", ",").split(",")
        x1, y1, x2, y2 = int(coords[0]), int(coords[1]), int(coords[2]), int(coords[3])
        return ((x1 + x2) // 2, (y1 + y2) // 2)

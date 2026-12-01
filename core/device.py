import time
import subprocess
import shutil
from typing import Optional, Tuple

import uiautomator2 as u2
from PIL import Image
import yaml
import os


def _find_adb() -> Optional[str]:
    """自动查找系统中的 adb.exe"""
    # 1. 系统 PATH
    found = shutil.which("adb")
    if found:
        return found

    # 2. 常见安装位置
    common_paths = [
        os.path.expanduser(r"~\AppData\Local\Android\Sdk\platform-tools\adb.exe"),
        r"C:\Android\sdk\platform-tools\adb.exe",
        r"D:\Android\sdk\platform-tools\adb.exe",
    ]

    # 3. LDPlayer 自带的 adb
    for drive in ["D:", "C:", "E:", "F:"]:
        for folder in ["leidian", r"Program Files", "software"]:
            common_paths.append(os.path.join(drive, folder, "LDPlayer9", "adb.exe"))

    # 4. 独立 platform-tools
    for drive in ["D:", "E:", "C:"]:
        common_paths.append(os.path.join(drive, "soft", "platform-tools-latest-windows", "platform-tools", "adb.exe"))
        common_paths.append(os.path.join(drive, "platform-tools", "adb.exe"))

    for p in common_paths:
        if os.path.exists(p):
            return p

    return None


def _list_adb_devices(adb_exe: str = None) -> list:
    """运行 adb devices 返回在线设备列表"""
    if not adb_exe:
        adb_exe = _find_adb()
    if not adb_exe:
        return []

    try:
        r = subprocess.run(
            [adb_exe, "devices"],
            capture_output=True, text=True, timeout=10
        )
        devices = []
        for line in r.stdout.strip().split("\n")[1:]:
            parts = line.strip().split("\t")
            if len(parts) == 2 and parts[1] == "device":
                devices.append(parts[0])
        return devices
    except Exception:
        return []


from core.config_loader import load_config


class Device:
    def __init__(self, config_path: str = None, target: str = None):
        self.config = load_config(config_path)

        self.adb_config = self.config.get("adb", {})
        self.u2_config = self.config.get("uiautomator2", {})
        self.douyin_config = self.config.get("douyin", {})
        self.target = target or self.adb_config.get("default", "emulator")

        self.device: Optional[u2.Device] = None
        self.session: Optional[u2.Session] = None
        self._adb_exe = _find_adb()

    def connect(self) -> bool:
        """连接设备，依次尝试：配置serial → 自动发现 → 无serial直连"""
        serial = self._resolve_serial()
        if serial:
            if self._try_connect(serial):
                return True

        # 自动发现：用 adb devices 找到的第一个设备
        if self._adb_exe:
            devices = _list_adb_devices(self._adb_exe)
            for dev_serial in devices:
                if dev_serial != serial:  # 避免重试同一个
                    if self._try_connect(dev_serial):
                        return True

        # 最后尝试：u2 自动发现
        if self._try_connect_usb():
            return True

        print("[Device] 所有连接方式均失败")
        return False

    def _resolve_serial(self) -> str:
        """从配置中解析目标设备的 serial"""
        devices = self.adb_config.get("devices", {})
        if self.target in devices:
            serial = devices[self.target].get("device_id", "")
            if serial:
                return serial

        # 兼容：直接传 serial 作为 target
        if self.target and (":" in self.target or self.target.startswith("emulator")):
            return self.target

        return ""

    def _try_connect(self, serial: str) -> bool:
        """尝试用指定 serial 连接"""
        label = self._get_label()
        try:
            self.device = u2.connect(serial)
            self.session = self.device
            print(f"[Device] 连接成功: {serial} ({label})")
            return True
        except Exception as e:
            print(f"[Device] 连接 {serial} 失败: {e}")
            return False

    def _try_connect_usb(self) -> bool:
        """尝试 u2 USB 自动发现"""
        try:
            self.device = u2.connect_usb()
            self.session = self.device
            print(f"[Device] 通过 USB 自动发现连接成功")
            return True
        except Exception:
            return False

    def _get_label(self) -> str:
        """获取设备标签"""
        devices = self.adb_config.get("devices", {})
        if self.target in devices:
            return devices[self.target].get("label", self.target)
        return self.target

    def screenshot(self, save_path: str = None) -> Image.Image:
        if self.session is None:
            raise RuntimeError("设备未连接，请先调用 connect()")

        img = self.session.screenshot()

        if save_path:
            img.save(save_path)
            print(f"[Device] 截图已保存: {save_path}")

        return img

    def click(self, x: int, y: int) -> bool:
        if self.session is None:
            raise RuntimeError("设备未连接")

        self.session.click(x, y)
        print(f"[Device] 点击: ({x}, {y})")
        return True

    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, duration: float = 0.5) -> bool:
        if self.session is None:
            raise RuntimeError("设备未连接")

        self.session.swipe(start_x, start_y, end_x, end_y, duration=duration)
        print(f"[Device] 滑动: ({start_x}, {start_y}) -> ({end_x}, {end_y})")
        return True

    def input_text(self, text: str) -> bool:
        if self.session is None:
            raise RuntimeError("设备未连接")

        self.session.set_fastinput_ime(True)
        self.session.send_keys(text)
        print(f"[Device] 输入文本: {text[:20]}...")
        return True

    def get_xml(self, raw: bool = False) -> str:
        if self.session is None:
            raise RuntimeError("设备未连接")

        xml_content = self.session.dump_hierarchy()
        return xml_content

    def get_current_app(self) -> dict:
        if self.session is None:
            raise RuntimeError("设备未连接")

        info = self.session.app_info(self.douyin_config.get("package_name", "com.ss.android.ugc.aweme"))
        return info

    def pull_file(self, remote_path: str, local_path: str) -> bool:
        if self.session is None:
            raise RuntimeError("设备未连接")

        try:
            self.session.pull(remote_path, local_path)
            print(f"[Device] 文件拉取: {remote_path} -> {local_path}")
            return True
        except Exception as e:
            print(f"[Device] 文件拉取失败: {e}")
            return False

    def press_home(self) -> bool:
        if self.session is None:
            raise RuntimeError("设备未连接")

        self.session.press("home")
        return True

    def press_back(self) -> bool:
        if self.session is None:
            raise RuntimeError("设备未连接")

        self.session.press("back")
        return True

    def get_screen_size(self) -> Tuple[int, int]:
        if self.session is None:
            raise RuntimeError("设备未连接")

        width, height = self.session.window_size()
        return width, height

    def device_info(self) -> dict:
        if self.session is None:
            return {"status": "disconnected"}

        info = {
            "status": "connected",
            "screen_size": self.get_screen_size(),
            "current_app": self.get_current_app().get("name", "unknown"),
            "package": self.douyin_config.get("package_name", "com.ss.android.ugc.aweme")
        }
        return info

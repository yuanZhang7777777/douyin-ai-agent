"""Unit tests for douyin-ai-agent core modules, config loading, Vision client, and Agent adapters."""

from __future__ import annotations

import base64
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Allow importing Device in headless CI environments where uiautomator2 may not be installed.
if "uiautomator2" not in sys.modules:
    sys.modules["uiautomator2"] = types.SimpleNamespace(Device=object, Session=object, connect=MagicMock(), connect_usb=MagicMock())

from agent_adapters.hermes_adapter import HermesAdapter
from agent_adapters.mcp_adapter import MCP_TOOLS, MCPAdapter
from agent_adapters.workbuddy_adapter import WorkBuddyAdapter
from core.ai.vision import QwenVLClient, VisionLLMClient
from core.capabilities.batch_publish import scan_videos
from core.config_loader import load_config
from core.device import Device, _list_adb_devices
from core.humanize import human_click, human_swipe, random_scroll_distance


class TestConfigLoader:
    def test_loads_default_and_env_overrides(self, monkeypatch):
        monkeypatch.setenv("DOUYIN_AI_API_KEY", "test-key-from-env")
        monkeypatch.setenv("DOUYIN_VISION_MODEL", "custom-vl")
        monkeypatch.setenv("DOUYIN_DEVICE_SERIAL", "emulator-5554")

        cfg = load_config()
        assert cfg["glm"]["api_key"] == "test-key-from-env"
        assert cfg["glm"]["vision_model"] == "custom-vl"
        assert cfg["adb"]["devices"][cfg["adb"]["default"]]["device_id"] == "emulator-5554"

    def test_strips_placeholder_api_key(self, monkeypatch):
        monkeypatch.delenv("DOUYIN_AI_API_KEY", raising=False)
        monkeypatch.delenv("GLM_API_KEY", raising=False)
        cfg = load_config()
        assert cfg["glm"]["api_key"] == ""


class TestHumanize:
    def test_human_click_applies_bounded_jitter(self, monkeypatch):
        monkeypatch.setattr("core.humanize.time.sleep", lambda _: None)
        mock_device = MagicMock()
        human_click(mock_device, 500, 800, variance=10)
        mock_device.click.assert_called_once()
        cx, cy = mock_device.click.call_args[0]
        assert 490 <= cx <= 510
        assert 790 <= cy <= 810

    def test_human_swipe_applies_jitter_and_duration(self):
        mock_device = MagicMock()
        human_swipe(mock_device, 500, 1200, 500, 400)
        mock_device.swipe.assert_called_once()
        sx, sy, ex, ey, dur = mock_device.swipe.call_args[0]
        assert 495 <= sx <= 505
        assert 1195 <= sy <= 1205
        assert 395 <= ey <= 405
        assert 0.3 <= dur <= 0.8

    def test_random_scroll_distance_within_screen_ratio(self):
        for _ in range(20):
            dx, dy = random_scroll_distance(2000)
            assert dx == 0
            assert 600 <= abs(dy) <= 1200


class TestDevice:
    def test_device_initializes_without_local_settings_yaml(self):
        dev = Device(target="emulator")
        assert dev.target == "emulator"
        assert dev._resolve_serial() == "127.0.0.1:5555"

    def test_direct_serial_passthrough(self):
        dev = Device(target="192.168.1.50:5555")
        assert dev._resolve_serial() == "192.168.1.50:5555"

    def test_list_adb_devices_parses_stdout(self):
        fake_proc = MagicMock(stdout="List of devices attached\nemulator-5554\tdevice\noffline-dev\toffline\nABCD1234\tdevice\n")
        with patch("core.device.subprocess.run", return_value=fake_proc):
            devices = _list_adb_devices(adb_exe="adb")
        assert devices == ["emulator-5554", "ABCD1234"]


class TestVisionClient:
    def test_alias_and_missing_key_error(self):
        assert QwenVLClient is VisionLLMClient
        client = VisionLLMClient(api_key="")
        res = client.analyze_text("hello")
        assert res["success"] is False
        assert "Missing API key" in res["error"]

    def test_analyze_image_encodes_mime_and_parses_response(self, tmp_path: Path):
        img_file = tmp_path / "sample.png"
        raw_bytes = b"\x89PNG\r\n\x1a\nfake"
        img_file.write_bytes(raw_bytes)

        fake_resp = MagicMock(status_code=200)
        fake_resp.json.return_value = {"choices": [{"message": {"content": "检测到发布按钮位于底部中央"}}]}

        client = VisionLLMClient(api_key="unit-test-key", base_url="https://example.invalid/v4")
        with patch("core.ai.vision.requests.post", return_value=fake_resp) as post_mock:
            res = client.analyze_image(str(img_file), prompt="找发布按钮")

        assert res == {"success": True, "result": "检测到发布按钮位于底部中央"}
        sent_payload = post_mock.call_args.kwargs["json"]
        img_url = sent_payload["messages"][0]["content"][0]["image_url"]["url"]
        assert img_url == f"data:image/png;base64,{base64.b64encode(raw_bytes).decode()}"

    def test_analyze_video_frames_empty(self):
        client = VisionLLMClient(api_key="unit-test-key")
        assert client.analyze_video_frames([]) == {"summary": "", "highlights": [], "captions": [], "tags": []}


class TestAdaptersAndCapabilities:
    def test_mcp_adapter_exposes_seven_standard_tools(self):
        adapter = MCPAdapter(device=MagicMock())
        tools = adapter.get_tools()
        assert len(tools) == 7
        names = {t["name"] for t in tools}
        assert {"check_unread_messages", "read_messages", "send_reply", "auto_publish", "browse_douyin", "scroll_up", "scroll_down"} == names
        assert adapter.execute_tool("nonexistent_tool")["success"] is False

    def test_mcp_adapter_dispatches_browse(self):
        adapter = MCPAdapter(device=MagicMock())
        with patch("agent_adapters.mcp_adapter.browse", return_value={"success": True, "scroll_count": 4}) as mock_browse:
            out = adapter.execute_tool("browse_douyin", duration=15)
        mock_browse.assert_called_once()
        assert out["success"] is True
        assert out["scroll_count"] == 4

    def test_hermes_and_workbuddy_adapters_expose_tools(self):
        assert len(HermesAdapter(device=MagicMock()).get_tools()) >= 1
        assert len(WorkBuddyAdapter(device=MagicMock()).get_tools()) >= 1

    def test_scan_videos_filters_extensions(self, tmp_path: Path):
        (tmp_path / "a.mp4").write_bytes(b"1")
        (tmp_path / "b.mov").write_bytes(b"2")
        (tmp_path / "ignore.txt").write_text("x", encoding="utf-8")
        found = scan_videos(str(tmp_path))
        names = sorted(Path(p).name for p in found)
        assert names == ["a.mp4", "b.mov"]

"""Multimodal Vision & Text LLM client (OpenAI-compatible Chat Completions API)."""

from __future__ import annotations

import base64
import mimetypes
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from core.config_loader import load_config


class VisionLLMClient:
    """Client for multimodal UI screenshot understanding, video frame analysis, and copywriting."""

    def __init__(
        self,
        config_path: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        vision_model: Optional[str] = None,
        text_model: Optional[str] = None,
        max_retries: int = 2,
    ):
        self.config = load_config(config_path)
        glm_config = self.config.get("glm", {})
        self.api_key = api_key if api_key is not None else glm_config.get("api_key", "")
        self.base_url = (base_url or glm_config.get("base_url", "https://open.bigmodel.cn/api/paas/v4")).rstrip("/")
        self.vision_model = vision_model or glm_config.get("vision_model", "glm-4v-flash")
        self.text_model = text_model or glm_config.get("text_model", "glm-4-flash")
        self.max_retries = max(0, max_retries)

    @staticmethod
    def _encode_image(image_path: str | Path) -> tuple[str, str]:
        path = Path(image_path)
        mime_type, _ = mimetypes.guess_type(str(path))
        if not mime_type or not mime_type.startswith("image/"):
            mime_type = "image/jpeg"
        encoded = base64.b64encode(path.read_bytes()).decode("utf-8")
        return mime_type, encoded

    def analyze_image(self, image_path: str, prompt: Optional[str] = None) -> Dict[str, Any]:
        if prompt is None:
            prompt = "请描述这张图片的内容，包括 UI 元素的位置和功能。"

        try:
            mime_type, image_data = self._encode_image(image_path)
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_data}"}},
                        {"type": "text", "text": prompt},
                    ],
                }
            ]
            response = self._call_api(messages, model=self.vision_model)
            return {"success": True, "result": response}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    def analyze_video_frames(self, frame_paths: List[str]) -> Dict[str, Any]:
        if not frame_paths:
            return {"summary": "", "highlights": [], "captions": [], "tags": []}

        try:
            combined_description: List[str] = []
            for i, frame_path in enumerate(frame_paths[:3]):
                result = self.analyze_image(
                    frame_path,
                    f"这是视频的第 {i + 1} 帧，请描述画面内容和关键信息。",
                )
                if result.get("success"):
                    combined_description.append(result.get("result", ""))

            if not combined_description:
                return {"success": False, "error": "未能解析任何视频帧", "summary": "", "highlights": [], "captions": [], "tags": []}

            summary_prompt = "基于以下视频帧描述，请总结视频内容：\n\n" + "\n\n".join(combined_description)
            final_result = self.analyze_text(summary_prompt)
            return {
                "success": final_result.get("success", False),
                "summary": final_result.get("text", ""),
                "highlights": [],
                "captions": [],
                "tags": [],
            }
        except Exception as exc:
            return {"success": False, "error": str(exc), "summary": "", "highlights": [], "captions": [], "tags": []}

    def analyze_text(self, text: str, prompt: Optional[str] = None) -> Dict[str, Any]:
        if prompt is None:
            prompt = "请回复这句话的含义。"

        try:
            messages: List[Dict[str, Any]] = []
            if prompt:
                messages.append({"role": "system", "content": prompt})
            messages.append({"role": "user", "content": text})
            response = self._call_api(messages, model=self.text_model)
            return {"success": True, "text": response}
        except Exception as exc:
            return {"success": False, "error": str(exc), "text": ""}

    def _call_api(self, messages: List[Dict[str, Any]], model: Optional[str] = None) -> str:
        if not self.api_key:
            raise ValueError("Missing API key: set DOUYIN_AI_API_KEY / GLM_API_KEY or configure config/settings.yaml")

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {"model": model or self.text_model, "messages": messages}

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                response = requests.post(url, headers=headers, json=payload, timeout=60)
                if response.status_code == 200:
                    data = response.json()
                    return data.get("choices", [{}])[0].get("message", {}).get("content", "")
                if response.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise RuntimeError(f"API 调用失败: {response.status_code} - {response.text}")
            except requests.RequestException as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise RuntimeError(f"网络请求失败: {exc}") from exc

        raise RuntimeError(f"API 调用重试后仍失败: {last_error}")


# Backwards-compatible alias for existing callers
QwenVLClient = VisionLLMClient

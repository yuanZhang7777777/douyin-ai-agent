"""抖音视频发布 — 确定性选择器 + AI 视觉回退"""
import os
import io
import time
import json
import re
import base64
import subprocess
import shutil
import xml.etree.ElementTree as ET
from typing import Dict, Optional
from core.humanize import random_delay

# ── 状态文件 ──
_STATE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "state")
_STATE_FILE = os.path.join(_STATE_DIR, "last_video_index.json")

SYSTEM_PROMPT = """你是抖音 APP 的自动化操作助手。
你会收到截图和控件树，找到能实现目标的控件，返回 JSON：
{"action":"click"|"input"|"wait"|"done","selector":{"by":"text"|"description"|"resourceId","value":"..."},"input_text":"...","reason":"..."}
只返回一个 JSON。"""


def _read_last_index() -> int:
    try:
        if os.path.exists(_STATE_FILE):
            with open(_STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f).get("last_index", -1)
    except Exception:
        pass
    return -1


def _write_last_index(index: int):
    os.makedirs(_STATE_DIR, exist_ok=True)
    with open(_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"last_index": index, "updated_at": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False)


def _get_next_index() -> int:
    return _read_last_index() + 1


# ── 模块级 ──
_generated_title = ""
_generated_desc = ""


# ═══════════════════════════════════════
# 公开入口
# ═══════════════════════════════════════
def publish_video(device, video_path: str = None, title: str = None,
                  description: str = None, video_index: int = None) -> Dict:
    """
    发布视频到抖音。
    - video_path=None → 从手机相册选视频（自动轮发）
    - video_index → 指定选第几个视频（0-based），None 则自动递增
    """
    global _generated_title, _generated_desc
    _generated_title = title or ""
    _generated_desc = description or ""

    d = device.session
    has_video = video_path and os.path.exists(video_path)
    if video_path and not has_video:
        return {"success": False, "error": f"视频文件不存在: {video_path}"}

    if video_index is None:
        video_index = _get_next_index() if not has_video else 0

    try:
        # 1. 确保抖音在首页
        if not _ensure_home(d):
            return {"success": False, "error": "无法到达抖音首页"}

        # 2. 点击拍摄
        if not _click_camera(d):
            return {"success": False, "error": "拍摄按钮未找到"}

        # 3. 点击相册
        if not _click_album(d):
            return {"success": False, "error": "相册按钮未找到"}

        # 4. 点击视频标签
        _click_video_tab(d)

        # 5. 推送视频（如果有本地文件）
        if has_video:
            _push_video(d, video_path)

        # 6. 选择视频
        pos = video_index + 1
        if not _select_video(d, pos):
            return {"success": False, "error": f"无法选择第{pos}个视频"}

        # 7. 第一步下一步（确认选视频）
        if not _click_next(d, "选视频"):
            return {"success": False, "error": "第一步下一步失败"}

        # 8. 等编辑页，第二步下一步
        if not _wait_and_click_second_next(d):
            return {"success": False, "error": "编辑页下一步失败"}

        # 9. 等发布页
        if not _wait_publish_page(d):
            return {"success": False, "error": "发布页加载超时"}

        # 10. 生成文案（无预设文案时）
        full_text = f"{title or ''}\n{description or ''}".strip()
        if not full_text:
            _generate_text_from_screenshot(d)
            full_text = f"{_generated_title}\n{_generated_desc}".strip()
        if not full_text:
            full_text = f"视频分享 #日常分享 #生活记录"

        # 11. 填写文案
        _fill_description(d, full_text)

        # 12. 发布
        if not _click_publish(d):
            return {"success": False, "error": "发布按钮未找到"}

        # 记录索引
        if not has_video:
            _write_last_index(video_index)

        return {
            "success": True,
            "title": _generated_title or title or "",
            "description": _generated_desc or description or "",
            "video_id": f"video_{int(time.time())}",
            "post_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "video_index": video_index,
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


# ═══════════════════════════════════════
# 确定性操作（u2 选择器）
# ═══════════════════════════════════════

def _ensure_home(d) -> bool:
    """确保在抖音首页"""
    pkg = "com.ss.android.ugc.aweme"
    try:
        current = d.app_current()
        if current.get("package") == pkg:
            xml = d.dump_hierarchy()
            if "拍摄" in xml:
                return True
            # 在抖音但不是首页，按返回
            d.press("back")
            time.sleep(2)
            xml = d.dump_hierarchy()
            if "拍摄" in xml:
                return True
            d.press("back")
            time.sleep(2)
    except Exception:
        pass

    # 启动抖音
    try:
        d.app_start(pkg)
    except Exception:
        pass

    for i in range(25):
        time.sleep(3)
        try:
            xml = d.dump_hierarchy()
            if "拍摄" in xml:
                return True
        except Exception:
            pass

    # 尝试桌面图标
    try:
        el = d(description="抖音")
        if el.exists(timeout=3):
            el.click()
            for i in range(15):
                time.sleep(3)
                if "拍摄" in d.dump_hierarchy():
                    return True
    except Exception:
        pass
    return False


def _click_camera(d) -> bool:
    """点击底部拍摄/加号按钮"""
    # 先处理可能存在的弹窗
    for t in ["存草稿", "以后再说", "知道了", "关闭", "取消"]:
        try:
            el = d(text=t)
            if el.exists(timeout=0.5):
                el.click()
                time.sleep(1)
        except Exception:
            pass

    for sel in [
        lambda: d(descriptionMatches="拍摄.*"),
        lambda: d(descriptionMatches=".*拍摄.*按钮.*"),
    ]:
        try:
            el = sel()
            if el.exists(timeout=5):
                el.click()
                print("[publish] 拍摄按钮 OK")
                time.sleep(5)
                return True
        except Exception:
            continue

    # AI 回退
    return _ai_fallback(d, "点击底部的拍摄按钮（加号图标）")


def _click_album(d) -> bool:
    """点击相册按钮"""
    time.sleep(2)
    for sel in [
        lambda: d(description="相册"),
        lambda: d(descriptionMatches=".*相册.*"),
        lambda: d(text="相册"),
    ]:
        try:
            el = sel()
            if el.exists(timeout=3):
                el.click()
                print("[publish] 相册按钮 OK")
                time.sleep(4)
                return True
        except Exception:
            continue

    return _ai_fallback(d, "点击相册按钮，通常在拍摄页右下角")


def _click_video_tab(d):
    """点击视频标签，只显示视频"""
    time.sleep(2)
    el = d(text="视频")
    if el.exists(timeout=3):
        el.click()
        print("[publish] 视频标签 OK")
        time.sleep(2)


def _select_video(d, position: int) -> bool:
    """
    选择第N个视频（1-indexed）。
    策略：找时长文本 → 定位缩略图 → 点内部的勾选框
    """
    xml = d.dump_hierarchy()
    root = ET.fromstring(xml)

    # 确定网格区域起始 y（标签栏下方）
    tab_y = 0
    for elem in root.iter():
        t = (elem.get("text") or "").strip()
        if t in ("全部", "视频", "图片", "所有照片"):
            bounds = elem.get("bounds", "")
            m = re.findall(r"\[(\d+),(\d+)\]", bounds)
            if len(m) >= 2:
                y2 = int(m[1][1])
                if y2 > tab_y:
                    tab_y = y2
    grid_top = tab_y + 20 if tab_y else 600

    # 找所有时长文本（\d+:\d+ 格式，在网格区域内）
    durations = []
    for elem in root.iter():
        text = (elem.get("text") or "").strip()
        if re.match(r"^\d+:\d+$", text):
            bounds = elem.get("bounds", "")
            m = re.findall(r"\[(\d+),(\d+)\]", bounds)
            if len(m) >= 2:
                x1, y1 = int(m[0][0]), int(m[0][1])
                x2, y2 = int(m[1][0]), int(m[1][1])
                cy = (y1 + y2) // 2
                if cy > grid_top:
                    durations.append({"cx": (x1+x2)//2, "cy": cy, "text": text})

    durations.sort(key=lambda e: (e["cy"], e["cx"]))
    print(f"[publish] 找到 {len(durations)} 个视频: {[e['text'] for e in durations]}")

    if position > len(durations):
        print(f"[publish] 只有 {len(durations)} 个视频，无法选第 {position} 个")
        return False

    target = durations[position - 1]

    # 找包含该时长文本的最小可点击元素（缩略图容器）
    thumb = None
    thumb_area = float("inf")
    for elem in root.iter():
        if elem.get("clickable") != "true":
            continue
        bounds = elem.get("bounds", "")
        m = re.findall(r"\[(\d+),(\d+)\]", bounds)
        if len(m) < 2:
            continue
        x1, y1 = int(m[0][0]), int(m[0][1])
        x2, y2 = int(m[1][0]), int(m[1][1])
        area = (x2 - x1) * (y2 - y1)
        if x1 <= target["cx"] <= x2 and y1 <= target["cy"] <= y2 and area < thumb_area:
            thumb_area = area
            thumb = {"x1": x1, "y1": y1, "x2": x2, "y2": y2}

    if not thumb:
        return _ai_fallback(d, f"点击第{position}个视频缩略图")

    # 在缩略图内找勾选框（带 desc 的小元素）
    checkbox = None
    cb_area = float("inf")
    for elem in root.iter():
        desc = (elem.get("content-desc") or "").strip()
        if not desc:
            continue
        bounds = elem.get("bounds", "")
        m = re.findall(r"\[(\d+),(\d+)\]", bounds)
        if len(m) < 2:
            continue
        x1, y1 = int(m[0][0]), int(m[0][1])
        x2, y2 = int(m[1][0]), int(m[1][1])
        # 必须在缩略图范围内
        if not (thumb["x1"] <= x1 and x2 <= thumb["x2"] and thumb["y1"] <= y1 and y2 <= thumb["y2"]):
            continue
        area = (x2 - x1) * (y2 - y1)
        if area < cb_area:
            cb_area = area
            checkbox = {"cx": (x1+x2)//2, "cy": (y1+y2)//2, "desc": desc}

    if checkbox:
        d.click(checkbox["cx"], checkbox["cy"])
        print(f"[publish] 点击勾选框 ({checkbox['cx']},{checkbox['cy']}) desc={checkbox['desc']}")
    else:
        # 直接点缩略图
        cx = (thumb["x1"] + thumb["x2"]) // 2
        cy = (thumb["y1"] + thumb["y2"]) // 2
        d.click(cx, cy)
        print(f"[publish] 点击缩略图 ({cx},{cy})")

    time.sleep(2)

    # 验证：等下一步出现
    if d(text="下一步").exists(timeout=5):
        return True

    # 重试一次
    if checkbox:
        d.click(checkbox["cx"], checkbox["cy"])
        time.sleep(2)
        if d(text="下一步").exists(timeout=5):
            return True

    # AI 回退
    return _ai_fallback(d, f"选择第{position}个视频并确认")


def _click_next(d, step_name: str = "") -> bool:
    """点击下一步按钮"""
    el = d(text="下一步")
    if el.exists(timeout=5):
        el.click()
        print(f"[publish] 下一步 OK ({step_name})")
        time.sleep(3)
        return True
    return _ai_fallback(d, "点击'下一步'按钮")


def _wait_and_click_second_next(d) -> bool:
    """等待编辑页加载，然后点第二个下一步"""
    for i in range(15):
        time.sleep(3)
        current = d.app_current()
        pkg = current.get("package", "")
        if pkg == "com.android.launcher3":
            print("[publish] 抖音崩溃!")
            return False
        if pkg != "com.ss.android.ugc.aweme":
            continue
        try:
            xml = d.dump_hierarchy()
            if "正在导入" in xml:
                print(f"[publish] {(i+1)*3}s: 导入中...")
                continue
            if "添加作品描述" in xml or "发作品" in xml:
                print("[publish] 直接到发布页")
                return True
            if "下一步" in xml:
                print(f"[publish] {(i+1)*3}s: 编辑页OK")
                el = d(text="下一步")
                if el.exists(timeout=3):
                    el.click()
                    print("[publish] 第二步下一步 OK")
                    time.sleep(3)
                    return True
        except Exception:
            pass
    return False


def _wait_publish_page(d) -> bool:
    """等待发布页加载"""
    for i in range(20):
        time.sleep(3)
        current = d.app_current()
        if current.get("package") == "com.android.launcher3":
            return False
        if current.get("package") != "com.ss.android.ugc.aweme":
            continue
        try:
            xml = d.dump_hierarchy()
            if "添加作品描述" in xml or "发作品" in xml or "说点什么" in xml:
                print(f"[publish] 发布页 OK ({(i+1)*3}s)")
                return True
        except Exception:
            pass
    return False


def _fill_description(d, text: str):
    """填写发布文案"""
    el = d(className="android.widget.EditText")
    if el.exists(timeout=3):
        el.click()
        time.sleep(1)
        d.send_keys(text)
        print("[publish] 文案已填写")
        time.sleep(2)


def _click_publish(d) -> bool:
    """点击发作品按钮，带验证"""
    for attempt in range(3):
        # 尝试多种选择器
        for sel in [
            lambda: d(description="发作品"),
            lambda: d(descriptionMatches=".*发作品.*"),
            lambda: d(text="发布"),
            lambda: d(text="发作品"),
        ]:
            try:
                el = sel()
                if el.exists(timeout=3):
                    el.click()
                    print(f"[publish] 点击发布按钮 (attempt {attempt+1})")
                    time.sleep(5)
                    # 验证：如果还在发布页，说明没成功
                    xml = d.dump_hierarchy()
                    if "发作品" not in xml and "添加作品描述" not in xml:
                        print("[publish] 发布成功")
                        return True
                    print("[publish] 还在发布页，重试...")
            except Exception:
                continue

        # 如果选择器都找不到，用 AI 回退
        if attempt == 0:
            _ai_fallback(d, "点击页面底部的'发作品'按钮（粉色/红色按钮）")
            time.sleep(5)
            xml = d.dump_hierarchy()
            if "发作品" not in xml and "添加作品描述" not in xml:
                print("[publish] AI回退发布成功")
                return True

    return False


def _push_video(d, video_path: str):
    """推送视频到设备"""
    ext = os.path.splitext(video_path)[1] or ".mp4"
    filename = f"douyin_{int(time.time())}{ext}"
    remote = f"/sdcard/DCIM/Camera/{filename}"
    d.push(video_path, remote)
    d.shell(f'am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file://{remote}')
    time.sleep(3)


def _generate_text_from_screenshot(d):
    """AI截图生成文案"""
    global _generated_title, _generated_desc
    try:
        from core.ai.vision import QwenVLClient
        ai = QwenVLClient()

        img = d.screenshot()
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=75)
        img_b64 = base64.b64encode(buf.getvalue()).decode()

        _generated_title = ai._call_api(
            messages=[
                {"role": "system", "content": "只输出标题文本，不超过30字。"},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    {"type": "text", "text": "为这段视频截图生成吸引人的标题"}
                ]}
            ],
            model=ai.vision_model
        ).strip()

        _generated_desc = ai._call_api(
            messages=[
                {"role": "system", "content": "只输出描述文本，50字内，含话题标签。"},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    {"type": "text", "text": "根据截图生成抖音描述"}
                ]}
            ],
            model=ai.vision_model
        ).strip()

        print(f"[publish] AI标题: {_generated_title}")
        print(f"[publish] AI描述: {_generated_desc}")
    except Exception as e:
        print(f"[publish] AI生成文案失败: {e}")
        _generated_title = f"视频分享 {time.strftime('%m月%d日')}"
        _generated_desc = "#日常分享 #生活记录"


# ── AI 回退 ──
def _ai_fallback(d, target: str) -> bool:
    """当确定性选择器失败时，用 AI 视觉判断"""
    print(f"[publish] AI回退: {target}")
    try:
        from core.ai.vision import QwenVLClient
        ai = QwenVLClient()

        img = d.screenshot()
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=75)
        img_b64 = base64.b64encode(buf.getvalue()).decode()
        ui_tree = _dump_ui(d)

        import requests
        resp = requests.post(
            f"{ai.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {ai.api_key}"},
            json={
                "model": ai.vision_model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": [
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                        {"type": "text", "text": f"目标：{target}\n\n控件树：\n{ui_tree}"}
                    ]}
                ],
                "max_tokens": 300
            },
            timeout=30
        )
        result = resp.json()
        text = result["choices"][0]["message"]["content"]

        # 解析 JSON
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(text[start:end])
            action = data.get("action", "")
            if action == "click":
                sel = data.get("selector", {})
                by = sel.get("by", "text")
                val = sel.get("value", "")
                if val:
                    if by == "text":
                        el = d(text=val)
                    elif by == "description":
                        el = d(description=val)
                    else:
                        el = d(resourceIdMatches=f".*{val}")
                    if el.exists(timeout=5):
                        el.click()
                        print(f"[publish] AI点击: {sel}")
                        time.sleep(3)
                        return True
            elif action == "input":
                sel = data.get("selector", {})
                inp = data.get("input_text", "")
                el = d(className="android.widget.EditText")
                if el.exists(timeout=3):
                    el.click()
                    d.send_keys(inp)
                    return True
    except Exception as e:
        print(f"[publish] AI回退失败: {e}")
    return False


def _dump_ui(d) -> str:
    """简化控件树给AI"""
    xml = d.dump_hierarchy()
    root = ET.fromstring(xml)
    lines = []
    for elem in root.iter():
        text = (elem.get("text") or "").strip()
        desc = (elem.get("content-desc") or "").strip()
        rid = elem.get("resource-id") or ""
        clickable = elem.get("clickable") == "true"
        if not (text or desc or clickable):
            continue
        short_rid = rid.split("/")[-1] if "/" in rid else rid
        parts = []
        if text:
            parts.append(f'text="{text}"')
        if desc:
            parts.append(f'desc="{desc}"')
        if short_rid:
            parts.append(f'rid="{short_rid}"')
        if clickable:
            parts.append("clickable")
        if parts:
            lines.append(" | ".join(parts))
    return "\n".join(lines[:80])

import os
import time
import subprocess
from typing import Dict, Optional

# LDPlayer paths - auto-detected or configured
_LDCONSOLE_PATHS = [
    r"D:\leidian\LDPlayer9\ldconsole.exe",
    r"D:\leidian\LDPlayer9\ld.exe",
    r"C:\leidian\LDPlayer9\ldconsole.exe",
    r"D:\Program Files\LDPlayer9\ldconsole.exe",
]

_LD_PATHS = [
    r"D:\leidian\LDPlayer9\ld.exe",
    r"C:\leidian\LDPlayer9\ld.exe",
    r"D:\Program Files\LDPlayer9\ld.exe",
]

# Douyin cache search paths (sdcard + internal data feedCache)
DOUYIN_CACHE_PATHS = [
    "/sdcard/Android/data/com.ss.android.ugc.aweme/cache/",
    "/data/data/com.ss.android.ugc.aweme/files/feedCache/",
]


def _find_ldconsole():
    for p in _LDCONSOLE_PATHS:
        if os.path.exists(p):
            return p
    # Try to find via PATH or common locations
    try:
        result = subprocess.run(["where", "ldconsole.exe"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip().split("\n")[0].strip()
    except Exception:
        pass
    return None


def _find_ld():
    for p in _LD_PATHS:
        if os.path.exists(p):
            return p
    return None


def _ld_shell(cmd: str, index: int = 0, timeout: int = 30) -> str:
    """Execute a shell command on LDPlayer via ld.exe (bypasses ADB)."""
    ld_path = _find_ld()
    if not ld_path:
        raise RuntimeError("未找到 ld.exe，请确认 LDPlayer 安装路径")

    result = subprocess.run(
        [ld_path, "-s", str(index), cmd],
        capture_output=True, text=True, timeout=timeout
    )
    return result.stdout.strip()


def _ld_pull(remote_path: str, local_path: str, index: int = 0) -> bool:
    """Pull a file from LDPlayer using ldconsole pull or cat fallback."""
    ldconsole = _find_ldconsole()
    if ldconsole:
        try:
            result = subprocess.run(
                [ldconsole, "pull", "--index", str(index),
                 "--remote", remote_path, "--local", local_path],
                capture_output=True, text=True, timeout=120
            )
            if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
                return True
        except Exception:
            pass

    # Fallback: use ld.exe cat to copy file content
    ld_path = _find_ld()
    if ld_path:
        try:
            result = subprocess.run(
                [ld_path, "-s", str(index), f"cat '{remote_path}'"],
                capture_output=True, timeout=120
            )
            if result.returncode == 0 and result.stdout:
                with open(local_path, "wb") as f:
                    f.write(result.stdout if isinstance(result.stdout, bytes) else result.stdout.encode("latin1"))
                if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
                    return True
        except Exception:
            pass

    return False


def extract_local_video(device, video_id: str = None) -> Dict:
    try:
        local_cache_dir = "cache"
        os.makedirs(local_cache_dir, exist_ok=True)

        # Try ld.exe first (works without ADB)
        video_files = _find_via_ldexe(local_cache_dir, video_id)

        # Fallback to ADB/uiautomator2 if ld.exe fails
        if not video_files:
            try:
                device.connect()
                video_files = _find_via_adb(device, local_cache_dir)
            except Exception as e:
                print(f"[Extract] ADB 方式也失败: {e}")

        if not video_files:
            return {"success": False, "error": "未找到本地缓存视频"}

        target_video = video_files[0]
        if video_id:
            for vf in video_files:
                if video_id in vf:
                    target_video = vf
                    break

        # Get duration via OpenCV
        duration = 0.0
        try:
            import cv2
            cap = cv2.VideoCapture(target_video)
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            duration = frame_count / fps if fps > 0 else 0.0
            cap.release()
        except Exception:
            pass

        return {
            "success": True,
            "video_path": target_video,
            "duration": duration,
            "thumbnail": None
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


def _find_via_ldexe(local_cache_dir: str, video_id: str = None, index: int = 0) -> list:
    """Find and pull video files using ld.exe shell (no ADB needed)."""
    ld_path = _find_ld()
    if not ld_path:
        print("[Extract] 未找到 ld.exe，跳过 LDPlayer 直连方式")
        return []

    remote_files = []

    for cache_path in DOUYIN_CACHE_PATHS:
        try:
            # Use find to locate large files
            output = _ld_shell(
                f"find {cache_path} -type f -size +100k 2>/dev/null",
                index=index
            )
            if output:
                for line in output.split("\n"):
                    line = line.strip()
                    if line and _looks_like_video(line):
                        remote_files.append(line)
        except Exception as e:
            print(f"[Extract] 搜索 {cache_path} 失败: {e}")

    if not remote_files:
        return []

    # Get file sizes and sort by size descending (larger files more likely to be videos)
    file_sizes = []
    for f in remote_files:
        try:
            size_str = _ld_shell(f"stat -c '%s' '{f}' 2>/dev/null || wc -c < '{f}'", index=index)
            size = int(size_str.strip().split("\n")[0].strip("'")) if size_str else 0
            file_sizes.append((f, size))
        except Exception:
            file_sizes.append((f, 0))

    file_sizes.sort(key=lambda x: x[1], reverse=True)
    file_sizes = file_sizes[:10]

    # Pull files to local
    local_paths = []
    for remote_path, size in file_sizes:
        basename = os.path.basename(remote_path)
        if not basename.endswith(".mp4"):
            basename = f"video_{int(time.time() * 1000)}.mp4"
        local_path = os.path.join(local_cache_dir, basename)

        if os.path.exists(local_path):
            name, ext = os.path.splitext(basename)
            local_path = os.path.join(local_cache_dir, f"{name}_{int(time.time())}{ext}")

        try:
            if _ld_pull(remote_path, local_path, index):
                local_paths.append(local_path)
                print(f"[Extract] Pulled via ld.exe: {remote_path} ({size}B) -> {local_path}")
            else:
                print(f"[Extract] 拉取失败: {remote_path}")
        except Exception as e:
            print(f"[Extract] 拉取异常 {remote_path}: {e}")

    return local_paths


def _find_via_adb(device, local_cache_dir: str) -> list:
    """Find and pull video files via ADB/uiautomator2."""
    try:
        adb_dev = device.session.adb_device
    except Exception:
        return _find_via_subprocess_adb(device, local_cache_dir)

    remote_files = []
    for cache_path in DOUYIN_CACHE_PATHS:
        found = _adb_find_large_files(adb_dev, cache_path)
        if not found:
            found = _adb_list_directory(adb_dev, cache_path)
        remote_files.extend(found)

    if not remote_files:
        return []

    import stat as stat_mod
    remote_files.sort(key=lambda p: _get_mtime(adb_dev, p), reverse=True)
    remote_files = remote_files[:10]

    local_paths = []
    for remote_path in remote_files:
        basename = os.path.basename(remote_path)
        if not basename.endswith(".mp4"):
            basename = f"video_{int(time.time() * 1000)}.mp4"
        local_path = os.path.join(local_cache_dir, basename)

        if os.path.exists(local_path):
            name, ext = os.path.splitext(basename)
            local_path = os.path.join(local_cache_dir, f"{name}_{int(time.time())}{ext}")

        try:
            device.pull_file(remote_path, local_path)
            if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
                local_paths.append(local_path)
                print(f"[Extract] Pulled via ADB: {remote_path} -> {local_path}")
            elif os.path.exists(local_path):
                os.remove(local_path)
        except Exception as e:
            print(f"[Extract] ADB 拉取失败 {remote_path}: {e}")

    return local_paths


def _adb_find_large_files(adb_dev, remote_dir: str) -> list:
    try:
        output = adb_dev.shell(["find", remote_dir, "-type", "f", "-size", "+500k"])
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        lines = [line.strip() for line in str(output).strip().split("\n") if line.strip()]
        return [p for p in lines if _looks_like_video(p)]
    except Exception:
        return []


def _adb_list_directory(adb_dev, remote_dir: str) -> list:
    import stat as stat_mod
    results = []
    _recurse_dir(adb_dev, remote_dir, results)
    return results


def _recurse_dir(adb_dev, dir_path: str, results: list, depth: int = 0):
    import stat as stat_mod
    if depth > 3:
        return
    try:
        for entry in adb_dev.sync.iter_directory(dir_path):
            full_path = dir_path.rstrip("/") + "/" + entry.path
            if entry.mode & stat_mod.S_IFDIR:
                _recurse_dir(adb_dev, full_path, results, depth + 1)
            elif entry.mode & stat_mod.S_IFREG and entry.size > 500 * 1024:
                if _looks_like_video(full_path):
                    results.append(full_path)
    except Exception:
        pass


def _looks_like_video(path: str) -> bool:
    video_exts = {".mp4", ".mp4.tmp", ".video_cache", ".dat", ".cache", ".ts", ".mkv"}
    _, ext = os.path.splitext(path)
    # Douyin feedCache files have no extension, accept extensionless files in cache dirs
    return ext.lower() in video_exts or ext == ""


def _get_mtime(adb_dev, path: str) -> float:
    try:
        info = adb_dev.sync.stat(path)
        return info.mtime.timestamp() if hasattr(info.mtime, 'timestamp') else (info.mtime or 0)
    except Exception:
        return 0


def _find_via_subprocess_adb(device, local_cache_dir: str) -> list:
    host = device.adb_config.get("host", "127.0.0.1")
    port = device.adb_config.get("port", 5555)
    serial = f"{host}:{port}"

    remote_files = []
    for cache_path in DOUYIN_CACHE_PATHS:
        try:
            result = subprocess.run(
                ["adb", "-s", serial, "shell", "find", cache_path, "-type", "f", "-size", "+500k"],
                capture_output=True, text=True, timeout=30
            )
            lines = [l.strip() for l in result.stdout.strip().split("\n") if l.strip()]
            remote_files.extend(p for p in lines if _looks_like_video(p))
        except Exception:
            pass

    remote_files = remote_files[:10]
    local_paths = []
    for remote_path in remote_files:
        basename = os.path.basename(remote_path)
        if not basename.endswith(".mp4"):
            basename = f"video_{int(time.time() * 1000)}.mp4"
        local_path = os.path.join(local_cache_dir, basename)

        if os.path.exists(local_path):
            name, ext = os.path.splitext(basename)
            local_path = os.path.join(local_cache_dir, f"{name}_{int(time.time())}{ext}")

        try:
            subprocess.run(
                ["adb", "-s", serial, "pull", remote_path, local_path],
                capture_output=True, timeout=120
            )
            if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
                local_paths.append(local_path)
                print(f"[Extract] Pulled (ADB subprocess): {remote_path} -> {local_path}")
        except Exception as e:
            print(f"[Extract] Failed: {remote_path}: {e}")

    return local_paths

"""
Shared download helpers: retries, timeout, progress. Use for file/API access
to avoid PowerShell/Invoke-WebRequest network issues.
"""
from __future__ import annotations

import os
import sys
import time
import zipfile
from typing import Optional, Callable

# Optional deps
try:
    import requests
except ImportError:
    requests = None

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None


DEFAULT_TIMEOUT = 60
DEFAULT_RETRIES = 3
CHUNK_SIZE = 64 * 1024

# Proxy: use HTTP_PROXY/HTTPS_PROXY env, or pass proxy_url to download_file
def _get_proxy(proxy_url: Optional[str] = None) -> Optional[dict]:
    url = proxy_url or os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    if not url or not url.strip():
        return None
    url = url.strip()
    return {"http": url, "https": url}


def _progress_bar(total: int, desc: str):
    if tqdm and total and total > 0:
        return tqdm(total=total, desc=desc, unit="iB", unit_scale=True, unit_divisor=1024)
    return None


def download_file(
    url: str,
    dest_path: str,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    show_progress: bool = True,
    proxy_url: Optional[str] = None,
) -> bool:
    """
    Download url to dest_path with retries and optional progress. Returns True on success.
    Uses requests if available, else urllib. Proxy: set HTTP_PROXY/HTTPS_PROXY env or pass proxy_url.
    """
    if os.path.exists(dest_path):
        print(f"Skip (exists): {os.path.basename(dest_path)}")
        return True

    dir_path = os.path.dirname(dest_path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    proxies = _get_proxy(proxy_url)
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            if requests:
                resp = requests.get(url, stream=True, timeout=timeout, proxies=proxies)
                resp.raise_for_status()
                total = int(resp.headers.get("content-length", 0))
                bar = _progress_bar(total, os.path.basename(dest_path)) if show_progress else None
                with open(dest_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                        if chunk:
                            f.write(chunk)
                            if bar:
                                bar.update(len(chunk))
                if bar:
                    bar.close()
                return True
            else:
                import urllib.request
                req = urllib.request.Request(url, headers={"User-Agent": "MuseSynther/1.0"})
                if proxies:
                    opener = urllib.request.build_opener(urllib.request.ProxyHandler(proxies))
                    resp = opener.open(req, timeout=timeout)
                else:
                    resp = urllib.request.urlopen(req, timeout=timeout)
                with resp:
                    total = int(resp.headers.get("Content-Length", 0))
                    bar = _progress_bar(total, os.path.basename(dest_path)) if show_progress else None
                    with open(dest_path, "wb") as f:
                        n = 0
                        while True:
                            chunk = resp.read(CHUNK_SIZE)
                            if not chunk:
                                break
                            f.write(chunk)
                            n += len(chunk)
                            if bar:
                                bar.update(len(chunk))
                    if bar:
                        bar.close()
                return True
        except Exception as e:
            last_err = e
            print(f"Attempt {attempt}/{retries} failed: {e}")
            if attempt < retries:
                time.sleep(2)
    print(f"Failed to download: {url} -> {last_err}")
    return False


def download_zip_and_extract(
    url: str,
    extract_to: str,
    copy_paths: list,
    timeout: int = 120,
    retries: int = DEFAULT_RETRIES,
) -> bool:
    """
    Download zip from url, extract to a temp dir, then copy (subpath_in_zip, dest_dir) pairs.
    copy_paths: list of (path_inside_zip, destination_dir).
    """
    import tempfile
    zip_path = os.path.join(tempfile.gettempdir(), "musesynther_download.zip")
    try:
        if not download_file(url, zip_path, timeout=timeout, retries=retries):
            return False
        with zipfile.ZipFile(zip_path, "r") as zf:
            # Find root folder in zip (e.g. onnxruntime-win-x64-1.23.2)
            names = zf.namelist()
            root = ""
            for n in names:
                if "/" in n or "\\" in n:
                    root = n.split("/")[0].split("\\")[0]
                    break
            for subpath, dest_dir in copy_paths:
                src = os.path.join(root, subpath) if root else subpath
                # Try both forward and backslash
                if src not in names:
                    alt = src.replace("\\", "/")
                    for n in names:
                        if n == alt or n.replace("\\", "/").endswith(alt):
                            src = n
                            break
                if src not in names:
                    # Try path under lib/
                    for n in names:
                        if n.endswith(subpath.replace("\\", "/")) or n.endswith(subpath):
                            src = n
                            break
                if src not in names:
                    print(f"Not found in zip: {subpath}")
                    continue
                os.makedirs(dest_dir, exist_ok=True)
                data = zf.read(src)
                out_file = os.path.join(dest_dir, os.path.basename(subpath))
                with open(out_file, "wb") as f:
                    f.write(data)
                print(f"Extracted: {os.path.basename(out_file)} -> {dest_dir}")
        return True
    finally:
        if os.path.exists(zip_path):
            try:
                os.remove(zip_path)
            except OSError:
                pass

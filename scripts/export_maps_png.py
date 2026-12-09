#!/usr/bin/env python3
"""
批量导出 30 城热力图为 PNG。
仅显示区名和用户数，不显示店名和门店标记。

用法:
  python3 scripts/export_maps_png.py
  python3 scripts/export_maps_png.py --output exports/png
"""

import argparse
import http.server
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.parse

import openpyxl

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
VENV_DIR = os.path.join(PROJECT_DIR, ".venv-export")
CITY_LIST = os.path.join(PROJECT_DIR, "data", "top-30-cities-list.xlsx")


def load_cities():
    wb = openpyxl.load_workbook(CITY_LIST)
    ws = wb.active
    cities = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] and row[1]:
            cities.append(str(row[1]).strip())
    return cities


def ensure_playwright():
    pip = os.path.join(VENV_DIR, "bin", "pip")
    python = os.path.join(VENV_DIR, "bin", "python")
    if not os.path.isdir(VENV_DIR):
        subprocess.check_call([sys.executable, "-m", "venv", VENV_DIR])
    subprocess.check_call([pip, "install", "-q", "playwright", "openpyxl"])
    subprocess.check_call([python, "-m", "playwright", "install", "chromium"])
    return python


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(port):
    os.chdir(PROJECT_DIR)
    handler = http.server.SimpleHTTPRequestHandler
    httpd = http.server.HTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def export_all(output_dir, width=1600, height=1200):
    os.makedirs(output_dir, exist_ok=True)
    cities = load_cities()
    python = ensure_playwright()

    port = find_free_port()
    httpd = start_server(port)
    base_url = f"http://127.0.0.1:{port}/index.html"

    export_script = f"""
import os
from urllib.parse import quote
from playwright.sync_api import sync_playwright

cities = {cities!r}
base_url = {base_url!r}
output_dir = {output_dir!r}
width = {width}
height = {height}

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={{"width": width, "height": height}})
    for i, city in enumerate(cities, 1):
        url = base_url + "?export=1&city=" + quote(city)
        print(f"[{{i}}/{{len(cities)}}] {{city}} ...", flush=True)
        page.goto(url, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_function("window.__mapExportDone === true", timeout=120000)
        out = os.path.join(output_dir, f"{{city}}.png")
        page.locator(".map-container").screenshot(path=out)
        print(f"  -> {{out}}", flush=True)
    browser.close()
print("完成", flush=True)
"""

    subprocess.check_call([python, "-c", export_script])
    httpd.shutdown()


def main():
    parser = argparse.ArgumentParser(description="导出30城热力图PNG")
    parser.add_argument("--output", default=os.path.join(PROJECT_DIR, "exports", "png"))
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=1200)
    args = parser.parse_args()
    export_all(args.output, args.width, args.height)
    print(f"\n共导出到: {args.output}")


if __name__ == "__main__":
    main()

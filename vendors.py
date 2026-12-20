# SPDX-License-Identifier: MIT
"""NVIDIA, AMD and Intel graphics-driver checks for DriverForge.

DriverForge detects the graphics hardware and sends the user to the vendor's
official tool or download page. It does not scrape driver files from
third-party sites. NVIDIA App and Intel Driver & Support Assistant can be
installed through WinGet where available; AMD's Adrenalin package is handled
through AMD's official Auto-Detect/download page.
"""
from __future__ import annotations

import json
import platform
import subprocess
import webbrowser
from dataclasses import dataclass

@dataclass
class GraphicsDevice:
    name: str
    vendor: str
    driver_version: str
    driver_date: str
    official_url: str
    helper_name: str
    winget_id: str

VENDORS = {
    "NVIDIA": {
        "url": "https://www.nvidia.com/en-us/drivers/",
        "helper": "NVIDIA App",
        "winget_id": "NVIDIA.NVIDIAApp",
        "markers": ["nvidia", "geforce", "quadro", "rtx", "gtx"],
    },
    "AMD": {
        "url": "https://www.amd.com/en/support/download/drivers.html",
        "helper": "AMD Software: Adrenalin Edition / Auto-Detect and Install",
        "winget_id": "",
        "markers": ["amd", "radeon", "advanced micro devices"],
    },
    "Intel": {
        "url": "https://www.intel.com/content/www/us/en/support/detect.html",
        "helper": "Intel Driver & Support Assistant",
        "winget_id": "Intel.IntelDriverAndSupportAssistant",
        "markers": ["intel", "iris", "uhd graphics", "arc"],
    },
}

def classify_vendor(name: str, manufacturer: str = "") -> str:
    text = f"{name} {manufacturer}".lower()
    for vendor, info in VENDORS.items():
        if any(marker in text for marker in info["markers"]):
            return vendor
    return "Other"

def parse_graphics_json(text: str) -> list[GraphicsDevice]:
    if not text.strip():
        return []
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    devices = []
    for item in data:
        name = str(item.get("Name") or "Unknown graphics device")
        vendor = classify_vendor(name, str(item.get("AdapterCompatibility") or ""))
        info = VENDORS.get(vendor, {"url": "", "helper": "Windows Update / PC manufacturer", "winget_id": ""})
        devices.append(GraphicsDevice(
            name=name,
            vendor=vendor,
            driver_version=str(item.get("DriverVersion") or ""),
            driver_date=str(item.get("DriverDate") or "")[:10],
            official_url=info["url"],
            helper_name=info["helper"],
            winget_id=info["winget_id"],
        ))
    return devices

def detect_graphics() -> list[GraphicsDevice]:
    if platform.system() != "Windows":
        raise RuntimeError("Graphics detection requires Windows 11.")
    script = r"""
Get-CimInstance Win32_VideoController |
  Select-Object Name, AdapterCompatibility, DriverVersion, DriverDate |
  ConvertTo-Json -Depth 3
"""
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True, text=True, timeout=120, check=False,
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout).strip() or "Could not detect graphics hardware")
    return parse_graphics_json(result.stdout)

def open_official_page(device: GraphicsDevice) -> bool:
    return bool(device.official_url and webbrowser.open(device.official_url))

def install_vendor_helper(device: GraphicsDevice) -> str:
    if platform.system() != "Windows":
        raise RuntimeError("Vendor helper installation requires Windows 11.")
    if not device.winget_id:
        open_official_page(device)
        return f"Opened the official {device.vendor} download page. AMD does not provide a reliable WinGet Adrenalin package, so use Auto-Detect and Install there."
    result = subprocess.run(
        ["winget", "install", "--id", device.winget_id, "-e", "--source", "winget",
         "--accept-package-agreements", "--accept-source-agreements"],
        capture_output=True, text=True, timeout=1800, check=False,
    )
    output = (result.stdout + result.stderr).strip()
    if result.returncode != 0:
        raise RuntimeError(output or f"WinGet could not install {device.helper_name}")
    return output or f"{device.helper_name} installed. Open it to check for the latest driver."

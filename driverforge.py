# SPDX-License-Identifier: MIT
"""DriverForge - a free, open-source Windows driver updater prototype.

DriverForge uses Microsoft's own Windows Update driver catalogue rather than
scraping random driver-download sites. That means drivers are signed and
delivered through Windows Update. It cannot invent drivers that manufacturers
have not submitted to Microsoft, and it must never install unsigned drivers
from untrusted sources.
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

APP_NAME = "DriverForge"

try:
    from vendors import detect_graphics, install_vendor_helper, open_official_page
except Exception:  # pragma: no cover
    detect_graphics = install_vendor_helper = open_official_page = None

@dataclass
class DriverInfo:
    device: str
    manufacturer: str
    version: str
    date: str
    inf: str
    signed: str

@dataclass
class DriverUpdate:
    title: str
    description: str
    kb: str
    size_mb: float

def run_powershell(script: str, timeout: int = 180) -> str:
    if platform.system() != "Windows":
        raise RuntimeError("DriverForge driver operations require Windows 11.")
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True, text=True, timeout=timeout, check=False,
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout).strip() or "PowerShell command failed")
    return result.stdout.strip()

def parse_inventory_json(text: str) -> list[DriverInfo]:
    if not text.strip():
        return []
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    drivers = []
    for item in data:
        drivers.append(DriverInfo(
            device=str(item.get("DeviceName") or "Unknown device"),
            manufacturer=str(item.get("Manufacturer") or ""),
            version=str(item.get("DriverVersion") or ""),
            date=str(item.get("DriverDate") or "")[:10],
            inf=str(item.get("InfName") or ""),
            signed="Yes" if item.get("IsSigned") else "No/unknown",
        ))
    return drivers

def inventory() -> list[DriverInfo]:
    script = r"""
Get-CimInstance Win32_PnPSignedDriver |
  Where-Object { $_.DeviceName } |
  Sort-Object DeviceClass, DeviceName |
  Select-Object DeviceName, Manufacturer, DriverVersion, DriverDate, InfName, IsSigned |
  ConvertTo-Json -Depth 3
"""
    return parse_inventory_json(run_powershell(script))

def parse_updates_json(text: str) -> list[DriverUpdate]:
    if not text.strip():
        return []
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    updates = []
    for item in data:
        size = float(item.get("MaxDownloadSize") or 0)
        updates.append(DriverUpdate(
            title=str(item.get("Title") or "Driver update"),
            description=str(item.get("Description") or ""),
            kb=", ".join(str(x) for x in (item.get("KBArticleIDs") or [])),
            size_mb=round(size / (1024 * 1024), 2),
        ))
    return updates

def check_windows_update_drivers() -> list[DriverUpdate]:
    script = r"""
$session = New-Object -ComObject Microsoft.Update.Session
$searcher = $session.CreateUpdateSearcher()
$result = $searcher.Search("IsInstalled=0 and Type='Driver' and IsHidden=0")
$items = @()
foreach ($update in $result.Updates) {
  $items += [PSCustomObject]@{
    Title = $update.Title
    Description = $update.Description
    KBArticleIDs = @($update.KBArticleIDs)
    MaxDownloadSize = $update.MaxDownloadSize
  }
}
$items | ConvertTo-Json -Depth 4
"""
    return parse_updates_json(run_powershell(script, timeout=600))

def create_restore_point() -> str:
    script = r"""
Enable-ComputerRestore -Drive $env:SystemDrive
Checkpoint-Computer -Description "Before DriverForge driver updates" -RestorePointType "MODIFY_SETTINGS"
"Restore point created."
"""
    return run_powershell(script, timeout=300)

def install_windows_update_drivers() -> str:
    """Download and install driver updates offered by Windows Update.

    Requires an elevated (administrator) process. A restore point should be
    created first. Windows may require a restart afterwards.
    """
    script = r"""
$session = New-Object -ComObject Microsoft.Update.Session
$searcher = $session.CreateUpdateSearcher()
$result = $searcher.Search("IsInstalled=0 and Type='Driver' and IsHidden=0")
if ($result.Updates.Count -eq 0) { "No driver updates are available from Windows Update."; exit 0 }
$collection = New-Object -ComObject Microsoft.Update.UpdateColl
foreach ($update in $result.Updates) {
  if (-not $update.EulaAccepted) { $update.AcceptEula() }
  [void]$collection.Add($update)
}
$downloader = $session.CreateUpdateDownloader()
$downloader.Updates = $collection
$download = $downloader.Download()
$installer = $session.CreateUpdateInstaller()
$installer.Updates = $collection
$install = $installer.Install()
"Installed $($collection.Count) driver update(s). Result code: $($install.ResultCode). Reboot required: $($install.RebootRequired)"
"""
    return run_powershell(script, timeout=3600)

def export_driver_backup(folder: str) -> str:
    destination = Path(folder)
    destination.mkdir(parents=True, exist_ok=True)
    script = f'pnputil /export-driver * "{destination}"'
    return run_powershell(script, timeout=1800)

def export_report(path: str, drivers: list[DriverInfo]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(asdict(drivers[0]).keys()) if drivers else ["device"])
        writer.writeheader()
        for driver in drivers:
            writer.writerow(asdict(driver))

def launch_gui():
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title(APP_NAME + " - Free Driver Updater")
    root.geometry("1040x700")
    root.minsize(860, 560)
    try:
        ttk.Style(root).theme_use("clam")
    except tk.TclError:
        pass

    header = ttk.Frame(root, padding=18)
    header.pack(fill="x")
    ttk.Label(header, text="DriverForge", font=("Segoe UI", 26, "bold")).pack(anchor="w")
    ttk.Label(header, text="Free driver updates through Microsoft Windows Update - no random driver sites, no unsigned drivers.").pack(anchor="w", pady=(4, 0))
    if platform.system() != "Windows":
        ttk.Label(header, text="Preview only on this computer: driver operations require Windows 11.", foreground="#B45309").pack(anchor="w", pady=(6, 0))

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=18, pady=(0, 18))

    # Installed drivers
    installed_tab = ttk.Frame(notebook, padding=14)
    notebook.add(installed_tab, text="Installed drivers")
    columns = ("device", "manufacturer", "version", "date", "signed")
    tree = ttk.Treeview(installed_tab, columns=columns, show="headings", height=18)
    for col, width in [("device", 360), ("manufacturer", 200), ("version", 150), ("date", 110), ("signed", 110)]:
        tree.heading(col, text=col.title())
        tree.column(col, width=width, stretch=True)
    tree.pack(fill="both", expand=True)
    status = tk.StringVar(value="Ready.")
    ttk.Label(installed_tab, textvariable=status).pack(anchor="w", pady=8)
    current_drivers: list[DriverInfo] = []

    def background(work, done):
        def runner():
            try:
                result = work()
                root.after(0, lambda: done(result, None))
            except Exception as exc:
                root.after(0, lambda: done(None, exc))
        threading.Thread(target=runner, daemon=True).start()

    def refresh_inventory():
        status.set("Reading installed drivers...")
        def done(drivers, error):
            if error:
                status.set(str(error)); return
            current_drivers.clear(); current_drivers.extend(drivers)
            tree.delete(*tree.get_children())
            for d in drivers:
                tree.insert("", "end", values=(d.device, d.manufacturer, d.version, d.date, d.signed))
            status.set(f"{len(drivers)} installed driver(s) found.")
        background(inventory, done)

    def save_report():
        if not current_drivers:
            messagebox.showinfo(APP_NAME, "Refresh the installed-driver list first."); return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV report", "*.csv")])
        if path:
            export_report(path, current_drivers)
            status.set(f"Report saved to {path}")

    row = ttk.Frame(installed_tab); row.pack(fill="x")
    ttk.Button(row, text="Refresh drivers", command=refresh_inventory).pack(side="left")
    ttk.Button(row, text="Export report", command=save_report).pack(side="left", padx=8)

    # Updates
    updates_tab = ttk.Frame(notebook, padding=14)
    notebook.add(updates_tab, text="Driver updates")
    ttk.Label(updates_tab, text="Check Windows Update for signed driver updates", font=("Segoe UI", 14, "bold")).pack(anchor="w")
    ttk.Label(updates_tab, text="DriverForge creates a restore point before installation. Run as administrator to install. Windows may ask you to restart.", wraplength=900).pack(anchor="w", pady=8)
    update_tree = ttk.Treeview(updates_tab, columns=("title", "kb", "size"), show="headings", height=14)
    for col, width in [("title", 620), ("kb", 140), ("size", 120)]:
        update_tree.heading(col, text={"title": "Update", "kb": "KB", "size": "Size MB"}[col])
        update_tree.column(col, width=width, stretch=True)
    update_tree.pack(fill="both", expand=True, pady=10)
    update_status = tk.StringVar(value="Not checked yet.")
    ttk.Label(updates_tab, textvariable=update_status, wraplength=900).pack(anchor="w")

    def check_updates():
        update_status.set("Checking Windows Update... this can take a few minutes.")
        def done(updates, error):
            if error:
                update_status.set(str(error)); return
            update_tree.delete(*update_tree.get_children())
            for u in updates:
                update_tree.insert("", "end", values=(u.title, u.kb, u.size_mb))
            update_status.set(f"{len(updates)} driver update(s) available." if updates else "No driver updates are available from Windows Update.")
        background(check_windows_update_drivers, done)

    def install_updates():
        if not messagebox.askyesno(APP_NAME, "Create a restore point and install all driver updates offered by Windows Update?"):
            return
        update_status.set("Creating restore point and installing drivers. Do not turn off the computer.")
        def work():
            create_restore_point()
            return install_windows_update_drivers()
        def done(result, error):
            update_status.set(str(error) if error else result)
        background(work, done)

    urow = ttk.Frame(updates_tab); urow.pack(fill="x", pady=10)
    ttk.Button(urow, text="Check for driver updates", command=check_updates).pack(side="left")
    ttk.Button(urow, text="Create restore point + install all", command=install_updates).pack(side="left", padx=8)

    # Graphics vendors tab
    graphics_tab = ttk.Frame(notebook, padding=14)
    notebook.add(graphics_tab, text="NVIDIA / AMD / Intel")
    ttk.Label(graphics_tab, text="Graphics driver checks", font=("Segoe UI", 14, "bold")).pack(anchor="w")
    ttk.Label(graphics_tab, text="DriverForge detects NVIDIA, AMD and Intel graphics hardware, shows the installed driver, and opens the vendor's official updater. NVIDIA App and Intel Driver & Support Assistant can be installed through WinGet; AMD uses its official Auto-Detect page.", wraplength=900).pack(anchor="w", pady=8)
    g_tree = ttk.Treeview(graphics_tab, columns=("vendor", "device", "version", "date", "helper"), show="headings", height=10)
    for col, width in [("vendor", 110), ("device", 320), ("version", 150), ("date", 110), ("helper", 300)]:
        g_tree.heading(col, text=col.title())
        g_tree.column(col, width=width, stretch=True)
    g_tree.pack(fill="both", expand=True, pady=10)
    g_status = tk.StringVar(value="Not checked yet.")
    ttk.Label(graphics_tab, textvariable=g_status, wraplength=900).pack(anchor="w")
    graphics_devices = []

    def detect_gpu():
        g_status.set("Detecting graphics hardware...")
        def done(devices, error):
            if error:
                g_status.set(str(error)); return
            graphics_devices.clear(); graphics_devices.extend(devices)
            g_tree.delete(*g_tree.get_children())
            for index, device in enumerate(devices):
                g_tree.insert("", "end", iid=str(index), values=(device.vendor, device.name, device.driver_version, device.driver_date, device.helper_name))
            g_status.set(f"{len(devices)} graphics device(s) found. Select one, then open its official updater.")
        background(detect_graphics, done)

    def selected_gpu():
        selected = g_tree.selection()
        if not selected:
            messagebox.showinfo(APP_NAME, "Detect and select a graphics device first.")
            return None
        return graphics_devices[int(selected[0])]

    def open_gpu_page():
        device = selected_gpu()
        if device and not open_official_page(device):
            messagebox.showinfo(APP_NAME, "No vendor page for this device. Use Windows Update or the PC manufacturer's support page.")

    def install_gpu_helper():
        device = selected_gpu()
        if not device:
            return
        if not messagebox.askyesno(APP_NAME, f"Install/open {device.helper_name} for {device.name}?"):
            return
        g_status.set(f"Preparing {device.helper_name}...")
        def done(result, error):
            g_status.set(str(error) if error else result[-800:])
        background(lambda: install_vendor_helper(device), done)

    grow = ttk.Frame(graphics_tab); grow.pack(fill="x", pady=10)
    ttk.Button(grow, text="Detect graphics hardware", command=detect_gpu).pack(side="left")
    ttk.Button(grow, text="Open official driver page", command=open_gpu_page).pack(side="left", padx=8)
    ttk.Button(grow, text="Install vendor updater", command=install_gpu_helper).pack(side="left")

    # Backup / safety
    safety_tab = ttk.Frame(notebook, padding=14)
    notebook.add(safety_tab, text="Backup & safety")
    ttk.Label(safety_tab, text="Back up current drivers before changing anything", font=("Segoe UI", 14, "bold")).pack(anchor="w")
    ttk.Label(safety_tab, text="Export uses Windows pnputil and needs administrator rights. Keep the backup folder somewhere safe.", wraplength=900).pack(anchor="w", pady=8)
    backup_status = tk.StringVar(value="No backup started.")
    ttk.Label(safety_tab, textvariable=backup_status, wraplength=900).pack(anchor="w", pady=8)
    def backup():
        folder = filedialog.askdirectory(title="Choose driver backup folder")
        if not folder:
            return
        backup_status.set("Exporting drivers...")
        def done(result, error):
            backup_status.set(str(error) if error else "Driver backup finished. " + result[-500:])
        background(lambda: export_driver_backup(folder), done)
    ttk.Button(safety_tab, text="Export driver backup", command=backup).pack(anchor="w")
    ttk.Label(safety_tab, text="Rollback: Device Manager > device > Properties > Driver > Roll Back Driver, or use the restore point created before installation.", wraplength=900).pack(anchor="w", pady=(18, 0))

    root.mainloop()

def main(argv=None):
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--inventory", action="store_true", help="List installed drivers (Windows only)")
    parser.add_argument("--check-updates", action="store_true", help="Check Windows Update for driver updates")
    parser.add_argument("--install-updates", action="store_true", help="Create a restore point and install Windows Update drivers (admin)")
    parser.add_argument("--export-report", metavar="PATH", help="Export installed-driver report to CSV")
    parser.add_argument("--graphics", action="store_true", help="Detect NVIDIA, AMD and Intel graphics hardware")
    args = parser.parse_args(argv)
    try:
        if args.inventory:
            for d in inventory():
                print(f"{d.device} | {d.manufacturer} | {d.version} | {d.date} | signed: {d.signed}")
            return 0
        if args.check_updates:
            updates = check_windows_update_drivers()
            print(f"{len(updates)} driver update(s) available")
            for u in updates:
                print(f"- {u.title} ({u.size_mb} MB)")
            return 0
        if args.install_updates:
            print(create_restore_point())
            print(install_windows_update_drivers())
            return 0
        if args.graphics:
            for device in detect_graphics():
                print(f"{device.vendor}: {device.name} | driver {device.driver_version} | {device.driver_date}")
                print(f"  Official updater: {device.helper_name} - {device.official_url}")
            return 0
        if args.export_report:
            export_report(args.export_report, inventory())
            print(f"Wrote {args.export_report}")
            return 0
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    launch_gui()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

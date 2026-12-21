# DriverForge - free Windows driver updater

## Download

**[Download DriverForge.exe (latest release)](https://github.com/malleyom1-design/Driverforge/releases/latest)** - no Python needed. The EXE is unsigned, so Windows SmartScreen may warn on first run.

DriverForge is a free, open-source Windows 11 program in the spirit of UniGetUI,
but focused on drivers. It:

- Lists installed drivers, versions, dates and signature status
- Checks Microsoft Windows Update for signed driver updates
- Creates a system restore point before installing
- Installs driver updates offered by Windows Update
- Exports an installed-driver CSV report
- Backs up current drivers with Windows `pnputil`
- Explains rollback through Device Manager or System Restore
- Detects NVIDIA, AMD and Intel graphics hardware and opens the vendor official updater
- Installs NVIDIA App or Intel Driver & Support Assistant through WinGet where available; AMD uses the official Auto-Detect page

## Why Windows Update only?

DriverForge deliberately does **not** scrape random driver-download websites.
Those sites are a common source of malware, bundled junk and wrong drivers.
Windows Update drivers are signed and matched to your hardware by Microsoft.

The trade-off: if a manufacturer has not submitted a newer driver to Microsoft,
DriverForge will not offer it. For graphics cards and specialist hardware, the
manufacturer's own app (NVIDIA, AMD, Intel, Dell, HP, Lenovo) may be newer.

## Run it

Install Python 3.12 on Windows, then:

```powershell
python driverforge.py
```

To install drivers, right-click and run as administrator, or:

```powershell
python driverforge.py --check-updates
python driverforge.py --install-updates
```

## Build DriverForge.exe

Double-click `build-windows.bat` on Windows, or publish the project on GitHub
and use the included Actions workflow. The EXE will be unsigned unless you buy
a code-signing certificate, so SmartScreen may warn on first run.

## Safety

- Create a restore point before installing drivers.
- Back up current drivers first.
- Do not install unsigned drivers from untrusted sites.
- If a device misbehaves after an update, use Device Manager rollback or System Restore.
- DriverForge is a prototype and is not affiliated with Microsoft or UniGetUI.

## Licence

MIT. See `LICENSE`.

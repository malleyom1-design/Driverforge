# SPDX-License-Identifier: MIT
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driverforge import parse_inventory_json, parse_updates_json

def test_parse_inventory():
    drivers = parse_inventory_json('[{"DeviceName":"Intel Wi-Fi","Manufacturer":"Intel","DriverVersion":"1.2.3","DriverDate":"2026-01-02T00:00:00","InfName":"oem1.inf","IsSigned":true}]')
    assert drivers[0].device == "Intel Wi-Fi"
    assert drivers[0].signed == "Yes"

def test_parse_updates():
    updates = parse_updates_json('[{"Title":"Intel driver update","Description":"Wi-Fi","KBArticleIDs":["123"],"MaxDownloadSize":1048576}]')
    assert updates[0].size_mb == 1.0
    assert updates[0].kb == "123"

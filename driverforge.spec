# -*- mode: python ; coding: utf-8 -*-
# SPDX-License-Identifier: MIT
a = Analysis(['driverforge.py'], pathex=[], binaries=[], datas=[('LICENSE', '.'), ('README.md', '.')], hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='DriverForge', debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=False, icon='driverforge.ico', uac_admin=True)

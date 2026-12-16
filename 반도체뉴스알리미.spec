# -*- mode: python ; coding: utf-8 -*-


import sys
import os
import zipfile
import shutil
from pathlib import Path

# Python 3.14+ Tcl/Tk 9.0 zipfs compatibility helper
base_tcl_dir = Path(sys.base_prefix) / "tcl"
extra_datas = []

if base_tcl_dir.exists():
    tcl_zips = list(base_tcl_dir.glob("libtcl*.zip"))
    tk_zips = list(base_tcl_dir.glob("libtk*.zip"))
    
    if tcl_zips or tk_zips:
        extract_root = Path("build") / "tcl_extracted"
        tcl_extract = extract_root / "_tcl_data"
        tk_extract = extract_root / "_tk_data"
        
        tcl_extract.mkdir(parents=True, exist_ok=True)
        tk_extract.mkdir(parents=True, exist_ok=True)
        
        for t_zip in tcl_zips:
            with zipfile.ZipFile(t_zip) as z:
                for member in z.infolist():
                    if member.filename.startswith("tcl_library/"):
                        rel = member.filename[len("tcl_library/"):]
                        if not rel:
                            continue
                        dest = tcl_extract / rel
                        if member.is_dir():
                            dest.mkdir(parents=True, exist_ok=True)
                        else:
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            with open(dest, "wb") as f:
                                f.write(z.read(member))
                                
        for k_zip in tk_zips:
            with zipfile.ZipFile(k_zip) as z:
                for member in z.infolist():
                    if member.filename.startswith("tk_library/"):
                        rel = member.filename[len("tk_library/"):]
                        if not rel:
                            continue
                        dest = tk_extract / rel
                        if member.is_dir():
                            dest.mkdir(parents=True, exist_ok=True)
                        else:
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            with open(dest, "wb") as f:
                                f.write(z.read(member))
                                
        # Copy any additional files in tk9.0 if present (e.g., pkgIndex.tcl)
        tk_dirs = list(base_tcl_dir.glob("tk*"))
        for d in tk_dirs:
            if d.is_dir():
                for item in d.glob("*"):
                    if item.is_file():
                        shutil.copy2(item, tk_extract / item.name)
                        
        extra_datas.append((str(tcl_extract), "_tcl_data"))
        extra_datas.append((str(tk_extract), "_tk_data"))

a = Analysis(
    ['SemNews\\src\\semnews\\__main__.py'],
    pathex=['SemNews/src'],
    binaries=[],
    datas=extra_datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='반도체뉴스알리미',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['review\\icon.ico'],
)

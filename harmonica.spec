# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置。

用法（先装 PyInstaller：pip install pyinstaller）：
    pyinstaller harmonica.spec           # 单文件 exe，产出在 dist/

★ 两个必须带上的资源目录，否则打包出来的程序会缺功能：
    mapping/   键位映射 JSON。运行时按「程序目录/mapping」找
               （hca/mapping.py: Path(__file__).parent.parent / "mapping"）。
               丢了会静默退回内置网页映射，三角洲那份就没了。
    web/       自建网页口琴（验证"扫描码 → e.code"用），run.bat 菜单第 8 项会打开它。
"""

from pathlib import Path
from runpy import run_path

from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable,
    VarFileInfo, VarStruct, VSVersionInfo,
)

release = run_path(str(Path(SPECPATH) / "hca" / "__init__.py"))["__version__"]
file_version = (*map(int, release.split(".")), 0)
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=file_version, prodvers=file_version),
    kids=[
        StringFileInfo([StringTable("080404B0", [
            StringStruct("FileDescription", "三角洲口琴自动演奏"),
            StringStruct("FileVersion", release),
            StringStruct("ProductName", "三角洲口琴自动演奏"),
            StringStruct("ProductVersion", release),
            StringStruct("OriginalFilename", f"delta-harmonica-v{release}.exe"),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0804, 1200])]),
    ],
)

# tkinter 的子模块（ttk 等）要显式收集，否则打包后会 ImportError
hiddenimports = collect_submodules("hca") + [
    "tkinter",
    "tkinter.ttk",
    "tkinter.font",
    "tkinter.filedialog",
]

datas = [
    ("mapping", "mapping"),
    ("web", "web"),
    ("LICENSE", "."),
]

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        # 用不到，砍掉能显著减小体积
        "numpy", "scipy", "matplotlib", "PIL", "pandas",
        "pytest", "IPython", "notebook",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="三角洲口琴自动演奏",
    version=version_info,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,          # 图形程序，不弹控制台黑框
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,              # 有图标就填 "app.ico"
)

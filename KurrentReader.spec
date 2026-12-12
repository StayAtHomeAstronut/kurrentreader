# PyInstaller recipe. Build with:  pyinstaller --noconfirm KurrentReader.spec
from PyInstaller.utils.hooks import (collect_data_files, collect_dynamic_libs,
                                     collect_submodules, copy_metadata)

datas = [("models", "models"), ("assets", "assets"), ("icon.ico", ".")]
for package in ["kraken", "spellchecker", "iso639", "lightning", "pypdfium2"]:
    datas += collect_data_files(package)

# kraken finds its model loaders through package metadata (entry points)
for package in ["kraken", "lightning", "torch", "torchmetrics", "safetensors", "numpy"]:
    try:
        datas += copy_metadata(package)
    except Exception:
        pass

# torchvision renamed its compiled files (_C_stable, image_stable); the built-in hook misses them
binaries = collect_dynamic_libs("torchvision")
# collect_dynamic_libs misses the renamed extension modules, so add every .so/.pyd explicitly
import glob, os, importlib.util
_tv = os.path.dirname(importlib.util.find_spec("torchvision").origin)
for _f in glob.glob(os.path.join(_tv, "*.so")) + glob.glob(os.path.join(_tv, "*.pyd")):
    binaries.append((_f, "torchvision"))

hiddenimports = collect_submodules("kraken") + ["pypdfium2", "spellchecker"]

a = Analysis(
    ["app.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    # coremltools is replaced by a placeholder at run time (see windowsmodel.py)
    excludes=["coremltools", "pytest", "IPython", "notebook", "sphinx"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="KurrentReader",
    console=False,
    icon="icon.ico",
)
coll = COLLECT(exe, a.binaries, a.datas, name="KurrentReader")

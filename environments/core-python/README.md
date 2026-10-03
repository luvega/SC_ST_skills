# 独立 Python 核心运行环境

本次验证使用 Windows x64、CPython 3.12.13。安装到 `outputs/core_validation/python/.venv`，不修改全局 Python 包。

```powershell
uv venv --python 3.12 outputs/core_validation/python/.venv
uv pip sync --python outputs/core_validation/python/.venv/Scripts/python.exe environments/core-python/requirements.lock.txt
```

`requirements.in` 声明直接依赖，`requirements.lock.txt` 记录全部166个实装包的精确版本。关键包为 Scanpy 1.12.4、AnnData 0.13.2、PyDESeq2 0.5.4、NumPy 2.5.3、SciPy 1.18.1、pandas 3.0.6。锁文件与固定数据仅证明本次运行环境；改变操作系统、解释器或包版本应重新运行实例。

# 独立 R 核心运行环境

本次验证使用 Windows x64、R 4.6.0。Seurat、DESeq2及其已存在依赖复制到项目 `renv` 库，SpatialExperiment、scDblFinder、hdf5r等缺失包只安装到项目库；全局包不升级。

从仓库根目录初次设置：

```powershell
Rscript environments/core-r/setup.R
```

已提交的 `renv.lock` 固定完整依赖。新机器应先在自己的bootstrap库安装 `renv`，然后恢复项目锁文件：

```r
renv::restore(project="E:/Codex_Projects/SC_ST_skills/environments/core-r", prompt=FALSE)
```

核心脚本通过自身位置发现SCST项目库；跨项目下载时可显式指定 `--r-library`，路径必须指向实际包含 `Seurat/`、`DESeq2/`等包的目录。本机路径为 `environments/core-r/renv/library/windows/R-4.6/x86_64-w64-mingw32/`，此库目录保持忽略。

关键版本为 Seurat 5.5.0、DESeq2 1.52.0、SpatialExperiment 1.22.0、scDblFinder 1.26.7、Matrix 1.7.5、hdf5r 1.3.16。S4Vectors二进制的R 4.6.1构建提示已记录；本次六项验证以当前R 4.6.0实际运行结果为准，不能从包安装成功推定分析成功。完整sessionInfo与安装日志在本地 `outputs/core_validation/logs/`。

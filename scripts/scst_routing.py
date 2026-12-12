"""Shared task and platform rules for retrieval and planning."""

from dataclasses import dataclass
import re


PLATFORMS = {
    "Visium HD": r"visium[\s_-]*hd",
    "Visium": r"visium",
    "Xenium": r"xenium",
    "CosMx": r"cosmx",
    "CODEX": r"codex",
    "MERFISH": r"merfish",
    "Slide-seq": r"slide[\s_-]*seq",
    "STEREO-seq": r"stereo[\s_-]*seq",
    "IMC": r"imc|imaging mass cytometry",
}
PLATFORM_PATTERN = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(PLATFORMS.values()) + r")(?![a-z0-9])",
    re.IGNORECASE,
)

TASK_TERMS = {
    "pseudobulk": ("pseudobulk", "pseudo-bulk", "伪批量"),
    "velocity": ("velocity", "scvelo"),
    "spatial-qc": ("spatial qc", "spatial quality", "空间质控"),
    "tile-stitching": ("tile stitching", "whole-slide stitching", "图块拼接", "整片拼接", "跨块去重", "跨块细胞去重"),
    "nucleus-expansion-sensitivity": ("nucleus expansion sensitivity", "核扩张距离", "核扩张敏感性", "多图块扩张"),
    "bin-to-cell": ("bin-to-cell", "bin to cell", "bin assignment", "bin 归属", "bin归属", "细胞计数矩阵"),
    "segmentation-qc": ("segmentation qc", "segmentation audit", "分割质控", "分割结果核查"),
    "nuclei-segmentation": ("nuclei segmentation", "nuclear segmentation", "stardist", "核分割"),
    "segmentation": ("segmentation", "cellpose", "baysor", "分割"),
    "deconvolution": ("deconvolution", "rctd", "cell2location", "解卷积", "反卷积"),
    "spatial-variable-genes": ("spatially variable", "空间变异"),
    "spatial-domain": ("spatial domain", "空间域"),
    "niche": ("niche", "neighborhood", "邻域"),
    "communication": ("communication", "cellchat", "通讯", "通信"),
    "composition": ("composition", "abundance", "组成", "丰度"),
    "paired-comparison": ("供体配对",),
    "gene-programs": ("gene set", "enrichment", "通路", "基因程序"),
    "grn": ("grn", "regulon", "scenic", "调控"),
    "perturbation": ("perturbation", "扰动"),
    "trajectory": ("trajectory", "pseudotime", "轨迹", "谱系"),
    "multimodal": ("multimodal", "多模态"),
    "interoperability": ("interoperability", "对象转换"),
    "differential": ("differential expression", "条件差异", "差异表达"),
    "annotation": ("annotation", "marker", "注释"),
    "differential-expression": ("differential", "差异"),
    "qc": ("qc", "quality control", "质控", "doublet", "双细胞"),
    "feature-selection": ("feature-selection", "hvg", "highly variable genes", "高变基因", "特征选择"),
    "normalization": ("normalization", "归一化", "标准化"),
    "clustering": ("clustering", "聚类"),
    "integration": ("integration", "整合", "批次"),
    "load-data": ("read", "load-data", "读取"),
    "spatial": ("spatial", "空间"),
}
TLS_IMAGE_TASKS = {"tls-he", "tls-he-whole"}
TLS_TASKS = TLS_IMAGE_TASKS | {"tls-table"}
SPATIAL_TASKS = TLS_IMAGE_TASKS | {
    "segmentation", "segmentation-qc", "nuclei-segmentation", "bin-to-cell",
    "nucleus-expansion-sensitivity", "tile-stitching", "niche", "neighborhood", "deconvolution", "image",
}
COMPARISON_TASKS = {"pseudobulk", "differential", "differential-expression"}
HD_UNITS = {"bin": ("bin", "binned", "bins", "分箱"),
            "cell": ("segmented", "segmentation", "cell", "cells", "分割细胞", "分割")}


def mentioned_platforms(text: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(normalize_platform(match) for match in PLATFORM_PATTERN.findall(text)))


def normalize_platform(value: str) -> str:
    value = value.strip()
    return next((name for name, pattern in PLATFORMS.items()
                 if re.fullmatch(pattern, value, re.IGNORECASE)), value)


def term_present(term: str, text: str) -> bool:
    if term.isascii():
        return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None
    return term in text


@dataclass(frozen=True)
class RequestRoute:
    task: str | None
    platforms: tuple[str, ...]
    terms: tuple[str, ...]
    single_cell: bool = False
    observation_unit: str | None = None

    @property
    def platform(self) -> str | None:
        return self.platforms[0] if len(self.platforms) == 1 else None

    @property
    def spatial(self) -> bool:
        return any(name in PLATFORMS for name in self.platforms) or (
            self.task in SPATIAL_TASKS or bool(self.task and self.task.startswith("spatial"))
        )

    @property
    def comparison(self) -> bool:
        return self.task in COMPARISON_TASKS

    @property
    def velocity(self) -> bool:
        return self.task == "velocity" or (self.task == "trajectory" and "velocity" in self.terms)


def resolve_request(query: str, task: str | None = None, platform: str | None = None) -> RequestRoute:
    text = query.casefold()
    terms = tuple(key for key, aliases in TASK_TERMS.items()
                  if any(term_present(term, text) for term in aliases))
    if any(term_present(t, text) for t in ("tls", "三级淋巴结构", "三级淋巴样结构",
                                          "tertiary lymphoid structure", "tertiary lymphoid structures")):
        whole_terms = ("wsi", "whole slide", "whole-slide", "tls-he-whole", "整片", "全片",
                       "全切片", "整张切片", "重叠滑窗", "重叠窗口", "跨块去重")
        image_terms = ("h&e", "he", "hooknet", "yolo", "图像", "图块", "检测", "裁图", "两步分类")
        if re.search(r"已有[^，。；,]*(?:注释表|分期表)", text):
            terms = ("tls-table", *terms)
        elif any(term_present(t, text) for t in whole_terms):
            terms = ("tls-he-whole", *terms)
        elif (platform or "").casefold() == "h&e" or any(term_present(t, text) for t in image_terms):
            terms = ("tls-he", *terms)
        elif any(t in text for t in ("注释表", "分期表", "已有分期", "按切片汇总")):
            terms = ("tls-table", *terms)
    explicit_task = task.strip().casefold() if task else None
    single_cell = any(term_present(term, text) for term in (
        "pbmc", "scrna-seq", "snrna-seq", "single cell", "single-cell", "单细胞",
    ))
    platforms = mentioned_platforms(text)
    if platform and platform.strip():
        platforms = (normalize_platform(platform),)
    elif platforms == ("CODEX",) and single_cell and not (
        "spatial" in terms or explicit_task in SPATIAL_TASKS or (explicit_task or "").startswith("spatial")
        or any(term_present(term, text) for term in ("protein", "imaging", "蛋白", "成像"))
    ):
        platforms = ()
    resolved_task = next(iter(terms), None)
    if not platforms and (explicit_task or resolved_task) in TLS_IMAGE_TASKS:
        platforms = ("H&E",)
    if resolved_task == "paired-comparison":
        resolved_task = "pseudobulk"
    if resolved_task == "qc" and ("spatial" in terms or any(name in PLATFORMS for name in platforms)):
        resolved_task = "spatial-qc"
    return RequestRoute(explicit_task or resolved_task, platforms, terms, single_cell and not platforms,
                        hd_unit(text) if platforms == ("Visium HD",) else None)


def hd_unit(text: str) -> str | None:
    units = [unit for unit, aliases in HD_UNITS.items() if any(term_present(word, text) for word in aliases)]
    return units[0] if len(units) == 1 else None


def row_platforms(row: dict) -> tuple[str, ...]:
    declared = row.get("supported_platforms")
    if declared is not None:
        return tuple(normalize_platform(name) for name in declared)
    tags = tuple(normalize_platform(name) for name in row.get("platform", []))
    if row.get("case_id"):
        return tags
    preview = mentioned_platforms(row.get("code_preview", ""))
    title = mentioned_platforms(row.get("source_title", ""))
    if len(preview) == 1:
        return tuple(name for name in tags if name in preview)
    if len(title) == 1:
        return tuple(name for name in tags if name in title)
    return tags if len(tags) <= 1 else ()

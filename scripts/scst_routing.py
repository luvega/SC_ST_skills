"""Shared task and platform rules for retrieval and planning."""

from dataclasses import dataclass
import re
from typing import Literal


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
LANGUAGE = re.compile(r"(?<![a-z0-9_.\\/-])(?:python|r)(?![a-z0-9_\\/-]|\.[a-z0-9])")
REQUIRED_LANGUAGE = re.compile(
    rf"(?:只能?|仅限?|必须|only)\s*(?:使用|用|运行|提供|支持|允许)?\s*{LANGUAGE.pattern}|{LANGUAGE.pattern}\s+only\b"
)
DOUBLET = ("doublet", "doublets", "双细胞", "scrublet", "scdblfinder")
LAYERS = r"(?:un)?spliced(?:\s*(?:和|或|及|、|/|and|or)\s*(?:un)?spliced)?"
SEGMENTATION = r"(?:单?细胞|核)?分割|(?:cell\s+)?segmentation|segmented cells"
MISSING = r"没有|未提供|暂无|缺少|缺失|缺乏|(?<!有)无|\b(?:missing|absent)\b"
RAW = r"(?:原始\s*(?:基因)?(?:counts?|umi|计数)|raw\s*(?:counts?|umi))"
RAW_MATRIX = rf"{RAW}(?:\s*计数)?(?:\s*(?:矩阵|层|matrix))?"
INPUTS = {
    "raw-counts": rf"{RAW}|(?<![a-z])counts\s*层|layers\[['\"]counts['\"]\]",
    "coordinates": r"(?:空间)?(?:坐标|位置)|coordinates?",
    "image": r"(?:组织|病理|配准)?(?:图像|底图|图片)|images?",
    "mask": r"(?:独立)?(?:组织)?(?:掩膜|边界)|(?:tissue )?mask",
}
INPUT = "(?:" + "|".join(INPUTS.values()) + ")"
INPUT_LIST = rf"{INPUT}(?:\s*(?:和|及|、|或|与|/|and)\s*{INPUT})*"
ABSENT_INPUTS = re.compile(
    rf"(?:{MISSING}|未交付|未收到|没|without\b|\bno\b)\s*({INPUT_LIST})"
    rf"|({INPUT_LIST})\s*(?:均|都|尚|还|are\s+|is\s+)?"
    rf"(?:{MISSING}|未交付|未保留|已丢失|不可用|为空|是空的|unavailable|empty)(?!缺失|缺项|缺漏|问题|空值)"
)
DETECTION = r"样本(?:检出率|阳性率)|检出样本(?:比例|占比)|多少份?样本(?:中)?有?检出(?!的?基因)"
NEGATED = re.compile(
    rf"(?:{MISSING}|不是|非|不要|不能|不想|不|(?<!分)别用|未|没|用不了|\b(?:not|without|no)\b|"
    rf"(?:排除|\bexclude\b)(?!\s*(?:双细胞|doublets?)))"
    rf"\s*(?:使用|做过?|用|进行|看|比较|完成|考虑|提供)?\s*("
    rf"{PLATFORM_PATTERN.pattern}|{LANGUAGE.pattern}|{LAYERS}|{SEGMENTATION}|"
    rf"velocity|binned|bins?|分箱|h&e|整片|图像|分期表|(?:去除?|检测|识别)?(?:{'|'.join(DOUBLET)})|"
    rf"(?:细胞)?(?:比例|占比|丰度)|{DETECTION}|差异表达|表达差异|pseudobulk|配对)"
)
ABSENT = re.compile(rf"({LAYERS}|{SEGMENTATION})\s*(?:层)?(?:均|都|还|尚)?(?:{MISSING}|没做|未做|未完成)")

TASK_TERMS = {
    "sample-detection": ("样本检出率", "样本阳性率"),
    "pseudobulk": ("pseudobulk", "pseudo-bulk", "伪批量"),
    "velocity": ("velocity", "scvelo"),
    "spatial-qc": ("spatial qc", "spatial quality", "空间质控"),
    "tile-stitching": ("tile stitching", "whole-slide stitching", "图块拼接", "整片拼接", "跨块去重", "跨块细胞去重"),
    "nucleus-expansion-sensitivity": ("nucleus expansion sensitivity", "核扩张距离", "核扩张敏感性", "多图块扩张"),
    "bin-to-cell": ("bin-to-cell", "bin to cell", "bin assignment", "bin 归属", "bin归属"),
    "segmentation-qc": ("segmentation qc", "segmentation audit", "分割质控", "分割结果核查"),
    "nuclei-segmentation": ("nuclei segmentation", "nuclear segmentation", "stardist", "核分割"),
    "segmentation": ("segmentation", "cellpose", "baysor", "分割"),
    "deconvolution": ("deconvolution", "rctd", "cell2location", "解卷积", "反卷积"),
    "spatial-variable-genes": ("spatially variable", "空间变异"),
    "spatial-domain": ("spatial domain", "空间域", "空间表达域"),
    "niche": ("niche", "neighborhood", "邻域"),
    "communication": ("communication", "cellchat", "通讯", "通信"),
    "composition": ("composition", "abundance", "组成", "丰度", "cell fraction", "proportion", "proportions"),
    "gene-programs": ("gene set", "enrichment", "通路", "基因程序"),
    "grn": ("grn", "regulon", "scenic", "调控"),
    "perturbation": ("perturbation", "扰动"),
    "trajectory": ("trajectory", "pseudotime", "轨迹", "谱系"),
    "multimodal": ("multimodal", "多模态"),
    "interoperability": ("interoperability", "对象转换"),
    "differential": ("differential expression", "差异基因", "差异表达", "表达差异", "基因变化", "表达变化", "表达有什么变化"),
    "annotation": ("annotation", "marker", "注释", "细胞标注"),
    "differential-expression": ("differential", "差异"),
    "qc": ("qc", "quality control", "质控", *DOUBLET),
    "feature-selection": ("feature-selection", "hvg", "highly variable genes", "高变基因", "特征选择"),
    "normalization": ("normalization", "归一化", "标准化"),
    "clustering": ("clustering", "聚类"),
    "integration": ("integration", "整合", "批次校正", "批次效应"),
    "fastq-to-count": ("fastq", "fastqs", "上游计数", "到单细胞计数矩阵"),
    "load-data": ("read", "load-data", "读取"),
    "spatial": ("spatial", "空间"),
    "paired-comparison": ("配对", "paired"),
}
TLS_IMAGE_TASKS = {"tls-he", "tls-he-whole"}
TLS_TASKS = TLS_IMAGE_TASKS | {"tls-table"}
SPATIAL_TASKS = TLS_IMAGE_TASKS | {
    "segmentation", "segmentation-qc", "nuclei-segmentation", "bin-to-cell",
    "nucleus-expansion-sensitivity", "tile-stitching", "niche", "neighborhood", "deconvolution", "image",
}
COMPARISON_TASKS = {"pseudobulk", "differential", "differential-expression"}
HD_UNITS = {"bin": ("bin", "binned", "bins", "分箱"),
            "cell": ("segmented", "segmentation", "cell", "cells", "分割细胞", "分割", "细胞计数矩阵")}


def mentioned_platforms(text: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(normalize_platform(match) for match in PLATFORM_PATTERN.findall(text)))


def normalize_platform(value: str) -> str:
    value = value.strip()
    if value.casefold() == "h&e":
        return "H&E"
    return next((name for name, pattern in PLATFORMS.items()
                 if re.fullmatch(pattern, value, re.IGNORECASE)), value)


def term_present(term: str, text: str) -> bool:
    if term.isascii():
        return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None
    return term in text


_RawCountsStatus = Literal["missing", "reported", "unknown", "conflict"]


def _input_evidence(text: str, comparison: bool) -> tuple[list[str], _RawCountsStatus]:
    if comparison:
        # Normalize the object before testing both absence and delivery.
        text = re.sub(rf"{RAW_MATRIX}|逐基因\s*(?:umi|计数)(?:矩阵)?", "原始计数", text)
        text = re.sub(
            r"(?:是否|有没有|如果|若|假如|计划|拟|将|待|可能|不确定|不清楚|未确认|未核实)\s*(?:已|会)?(?:有|提供|交付|收到)?\s*原始计数"
            r"|原始计数\s*(?:的?(?:文件的?)?(?:路径|名|地址)|总数|汇总|[./\\_]|(?:已交付|可用)?了?(?:吗|[?？]))", " ", text)
        text = re.sub(r"(?:没(?:有)?|暂?未)(?:交付|收到|拿到|提供|保留)", "未提供", text)
    absent = " ".join(a or b for a, b in ABSENT_INPUTS.findall(text))
    missing = [name for name, pattern in INPUTS.items() if re.search(pattern, absent)]
    only_processed = re.search(
        r"(?<!不)(?:只有|仅有|只剩|只保留了?|仅提供|只拿到|仅拿到|\bonly)\s*已?"
        r"(?:log1p|logcounts|归一化|标准化(?:表达|矩阵)|sct\s*残差|(?:log[- ])?normalized)", text)
    if not comparison:
        if only_processed and "raw-counts" not in missing and not re.search(rf"(?:有|保留了?|提供了?)\s*{RAW}", text):
            missing.append("raw-counts")
        return missing, "unknown"
    delivered = r"(?:提供|交付|收到|拿到|保留)"
    reported = re.search(
        rf"(?:有|已(?:经)?{delivered}|{delivered}了)\s*原始计数"
        rf"|原始计数\s*(?:另?已(?:经)?{delivered}|可用|(?:无|没有)(?:缺失|问题)|(?:is|are) available)",
        ABSENT_INPUTS.sub(" ", text))
    limited = only_processed or re.search(
        rf"(?<!不)(?:只|仅)(?:有|剩|给|{delivered})?了?\s*(?:归一化|标准化(?:层|矩阵|表达)|log1p|logcounts)"
        rf"|(?<!不)(?:只|仅)(?:有|剩|给|{delivered})了?[^，。；,;]{{0,20}}细胞(?:数(?!据)|计数(?:汇总|表))", text)
    separate = reported and re.search(r"另有\s*原始计数|原始计数\s*另已|(?<![a-z])x\s*(?:只|仅)", text)
    if limited and "原始计数" not in limited[0] and not separate and "raw-counts" not in missing:
        missing.append("raw-counts")
    if "raw-counts" in missing:
        return missing, "conflict" if reported else "missing"
    return missing, "reported" if reported else "unknown"


@dataclass(frozen=True)
class RequestRoute:
    task: str | None
    platforms: tuple[str, ...]
    terms: tuple[str, ...]
    single_cell: bool = False
    observation_unit: str | None = None
    language: str | None = None
    language_required: bool = False
    excluded_languages: tuple[str, ...] = ()
    excluded_platforms: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    doublet: bool = False
    exclude_doublet: bool = False
    by_patient: bool = False
    raw_counts_status: _RawCountsStatus = "unknown"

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
    def endpoint_unknown(self) -> bool:
        return not self.task and bool({"paired-comparison", "compare-unclear"}.intersection(self.terms))

    @property
    def velocity(self) -> bool:
        return self.task == "velocity" or (self.task == "trajectory" and "velocity" in self.terms)


def resolve_request(query: str, task: str | None = None, platform: str | None = None) -> RequestRoute:
    text = query.casefold()
    excluded = " ".join(NEGATED.findall(text) + ABSENT.findall(text))
    text = ABSENT.sub(" ", NEGATED.sub(" ", text))
    required = set(LANGUAGE.findall(" ".join(REQUIRED_LANGUAGE.findall(text))))
    languages = required or set(LANGUAGE.findall(text))
    language = next(iter(languages)) if len(languages) == 1 else None
    terms = tuple(key for key, aliases in TASK_TERMS.items()
                  if any(term_present(term, text) for term in aliases))
    cell_fraction = re.search(r"(?:细胞|亚群|群体|单核)的?\s*(?:比例|占比)", text)
    if re.search(DETECTION, text) and "sample-detection" not in terms:
        terms = ("sample-detection", *terms)
    if "sample-detection" not in terms and "composition" not in terms and (cell_fraction or (
        not {"qc", "spatial-qc"}.intersection(terms) and re.search(r"占比|比例变化|配对[^，。；,]*比例", text)
    )):
        terms = ("composition", *terms)
    if any(term_present(t, text) for t in ("tls", "三级淋巴结构", "三级淋巴样结构",
                                          "tertiary lymphoid structure", "tertiary lymphoid structures")):
        whole_terms = ("wsi", "whole slide", "whole-slide", "tls-he-whole", "整片", "全片",
                       "全切片", "整张切片", "重叠滑窗", "重叠窗口", "跨块去重")
        image_terms = ("h&e", "he", "hooknet", "yolo", "图像", "图块", "检测", "裁图", "两步分类")
        use_table = re.search(r"(?:已有|现有|只有|已拿到|我有|现成)[^，。；,]*(?:注释表|分期表|分期标签)", text)
        if use_table or ("汇总" in text and re.search(r"(?:已|标好|标完|现成).*?(?:分期|表)", text)):
            terms = ("tls-table", *terms)
        elif any(term_present(t, text) for t in whole_terms):
            terms = ("tls-he-whole", *terms)
        elif (platform or "").casefold() == "h&e" or any(term_present(t, text) for t in image_terms):
            terms = ("tls-he", *terms)
        elif any(t in text for t in ("注释表", "分期表", "已有分期", "按切片汇总", "每张切片", "各占多少")):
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
    if re.search(r"(?:只有|仅有|只拿到|仅拿到|only)\s*(?:原始)?\s*fastqs?(?![a-z0-9])", text):
        resolved_task = "fastq-to-count"
    elif platforms == ("Visium HD",) and "tile-stitching" not in terms and (
        "bin-to-cell" in terms or re.search(r"(?:\bbins?|分箱).{0,20}(?:生成|转成|得到|构建|到)细胞计数矩阵", text)
    ):
        resolved_task = "bin-to-cell"
    if not platforms and (explicit_task or resolved_task) in TLS_IMAGE_TASKS:
        platforms = ("H&E",)
    if platforms == ("Visium HD",) and resolved_task in {"segmentation", "qc", "spatial-qc"} and (
        {"qc", "spatial-qc"}.intersection(terms) and re.search(r"分割细胞|分割结果|segmented[_ ](?:outputs|cells)", text)
    ):
        resolved_task = "segmentation-qc"
    if resolved_task in (None, "spatial") and platforms and re.search(r"低\s*(?:计数|umi)|组织边缘", text):
        resolved_task = "spatial-qc"
    batch_only = resolved_task == "integration" and "整合" not in text and "integration" not in text
    if (batch_only or resolved_task in (None, "paired-comparison", "differential-expression")) and re.search(
        r"比较(?!好|合适|稳妥)|对比|有(?:什么|何|没有)差异|细胞.{0,5}(?:变了|变化|差别|改变)"
        r"|(?:供体|样本|患者)覆盖|(?:donor|sample) coverage", text
    ):
        if re.search(r"(?:细胞(?:内|的)?|基因)表达", text):
            resolved_task = "differential"
        else:
            terms += ("compare-unclear",)
            resolved_task = None
    if "paired-comparison" in terms:
        if resolved_task == "differential":
            resolved_task = "pseudobulk"
        elif resolved_task in ("paired-comparison", "differential-expression"):
            resolved_task = None
    if resolved_task == "qc" and ("spatial" in terms or any(name in PLATFORMS for name in platforms)):
        resolved_task = "spatial-qc"
    explicit_doublet = explicit_task == "doublet"
    task = "qc" if explicit_doublet else explicit_task or resolved_task
    missing, raw_counts_status = _input_evidence(query.casefold(), task in COMPARISON_TASKS)
    exclude_doublet = any(term_present(term, excluded) for term in DOUBLET)
    return RequestRoute(
        task, platforms, terms, single_cell and not platforms,
        observation_unit=hd_unit(text) if platforms == ("Visium HD",) else None,
        language=language,
        language_required=bool(required),
        excluded_languages=tuple(LANGUAGE.findall(excluded)),
        excluded_platforms=mentioned_platforms(excluded),
        raw_counts_status=raw_counts_status,
        missing=tuple(name for name in ("spliced", "unspliced") if term_present(name, excluded)) if (
            task == "velocity" or (task == "trajectory" and "velocity" in terms)
        ) else tuple(missing),
        doublet=task == "qc" and not exclude_doublet and (
            explicit_doublet or any(term_present(term, text) for term in DOUBLET)
        ),
        exclude_doublet=exclude_doublet,
        by_patient=bool(re.search(r"(?:按|每位|每个|逐|以)(?:患者|病人|供体)|per[- ]patient|by patient", text)),
    )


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

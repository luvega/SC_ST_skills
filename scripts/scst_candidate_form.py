"""Describe the actual candidate file without importing or running it."""
import ast
from pathlib import Path
import re


NOTEBOOK_CELL = re.compile(r"(?m)^\s*#\s*%%(?:\s|$)")
PYTHON_ENTRY = re.compile(r"(?m)^(?:if\s+__name__\s*==|(?:\w+\s*=\s*)?argparse\.ArgumentParser\()")
R_INPUT = re.compile(r"(?m)^(?:[\w.]+[ \t]*(?:<-|=)[ \t]*)?(?:\w+::)?(?:commandArgs|readRDS|qread|load|read\.csv|read\.table|Read10X|readH5AD)\s*\(")
DOCUMENT_TEXT = re.compile(r"(?m)^\s*(?:`{3,}|</?details\b|</?summary\b|https?://)")
DIRECTORY_TREE = re.compile(r"(?m)^\s*[│ ]*[├└]──")
R_BROKEN_LINE = re.compile(r"(?m)^\s*(?:<-|<<-|\$|::|:::|\|>|%>%)\s*$")
R_SPLIT_CALL = re.compile(r"(?m)^[\w.]+[ \t]*\n\s*\([\w.]+\s*,")
R_FIGURE = re.compile(r"(?:knitr\s*::\s*)?include_graphics\s*\([^()]*\)\s*")
H5AD_READERS = {"read_h5ad", "readh5ad", "read_h5ad_backed"}
H5AD_CALL = re.compile(r"\b(?:" + "|".join(sorted(H5AD_READERS)) + r")\s*\(", re.IGNORECASE)
QUOTED_OR_COMMENT = re.compile(r"""(\x22{3}|\x27{3})(?:\\[\s\S]|(?!\1)[^\\])*\1|"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*'|#[^\n]*""")


def python_reads_h5ad(tree):
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "attr", getattr(node.func, "id", "")).casefold()
        if name in H5AD_READERS or (name == "read" and any(
            isinstance(arg, ast.Constant) and isinstance(arg.value, str)
            and arg.value.casefold().endswith(".h5ad")
            for arg in [*node.args, *(kw.value for kw in node.keywords)]
        )):
            return True
    return False


def inspect_candidate(candidate, *, read_h5ad=False, operation=None, exclude_doublet=False):
    source = Path(candidate.get("relative_source_path") or "")
    language = candidate.get("language", "")
    script_suffix = {"python": ".py", "r": ".r", "shell": ".sh"}.get(language)
    try:
        code = Path(candidate["local_code_path"]).read_bytes().decode("utf-8-sig")
        # Match Windows readLines() on R exports containing CR CR LF.
        if language == "r":
            code = code.replace("\r\r\n", "\n")
        code = code.replace("\r\n", "\n").replace("\r", "\n")
    except (OSError, UnicodeError):
        return "context-dependent-fragment", "unreadable", "候选文件无法按 UTF-8 读取。"

    notebook = (
        source.suffix.lower() == ".ipynb" or NOTEBOOK_CELL.search(code)
        or (language == "r" and re.match(r"\s*%%R\b", code))
    )
    # Use text checks outside strings for the languages and exports without a Python AST.
    unquoted = QUOTED_OR_COMMENT.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), code)
    entry = {
        "python": PYTHON_ENTRY.search(unquoted),
        "r": R_INPUT.search(unquoted),
        "shell": re.match(r"#![ \t]*/", code),
    }.get(language)
    if candidate.get("case_id"):
        form = "standalone-script"
    elif notebook:
        form = "notebook-cell"
    elif (source.suffix.lower() == script_suffix and candidate.get("source_family") != "bioconductor"
          and not candidate.get("chunk_options") and entry):
        form = "standalone-script"
    else:
        form = "context-dependent-fragment"

    meaningful = "\n".join(line for line in code.splitlines() if line.strip() and not line.lstrip().startswith("#"))
    tree, syntax_error = None, None
    if language == "python" and form != "notebook-cell" and meaningful:
        try:
            tree = ast.parse(code)
        except SyntaxError as error:
            syntax_error = error
    docstring_only = tree is not None and len(tree.body) == 1 and ast.get_docstring(tree) is not None
    if not meaningful or docstring_only or DIRECTORY_TREE.search(unquoted) or R_FIGURE.fullmatch(meaningful):
        return form, "non-code", "此候选仅含说明文字、文件目录示意或插图调用。"
    # ponytail: screen observed split lines here; use R parse separately for full syntax checks.
    broken_r = language == "r" and (R_BROKEN_LINE.search(unquoted) or (
        candidate.get("source_family") == "bioconductor" and R_SPLIT_CALL.search(unquoted)
    ))
    if DOCUMENT_TEXT.search(unquoted) or "\ufffd" in unquoted or broken_r:
        return form, "extraction-damaged", "发现文档标记或残缺语法，回到原始来源核对。"
    if syntax_error is not None:
        return form, "syntax-error", f"Python 语法检查失败，第 {syntax_error.lineno} 行。"
    if language == "python" and notebook and "<-" in unquoted and re.search(
        r"(?m)^\s*(?:library\s*\(|\w+::\w+|%%R\b)", unquoted
    ) and not re.search(r"(?m)^(?:from|import)\s", unquoted):
        return form, "input-mismatch", "该 Notebook 的调用和赋值符合 R 语法，不能当作 Python 使用。"
    call = None
    if operation == "fraction":
        for match in re.finditer(r"\b(table|crosstab|group_by|groupby)\s*\(", unquoted, re.I):
            closing = re.match(r"(?:[^()\n]|\([^()\n]*\))*\)", unquoted[match.end():])
            if not closing:
                continue
            end = match.end() + closing.end()
            args = code[match.end():end]
            if not re.search(r"sample|donor|patient|orig\.ident|replicate", args, re.I):
                continue
            if match[1].lower().startswith("group") and not re.search(
                r"\b(?:n|size|count|value_counts)\s*\(", unquoted[end:end+240]
            ):
                continue
            call = match
            break
        if not call:
            return form, "input-mismatch", "未定位到按样本制表或分组计数的调用。"
    if operation == "pseudobulk" and not candidate.get("case_id"):
        aggregation = re.search(
            r"\b(?:get_pseudobulk|pseudobulk|aggregateAcrossCells|aggregateData|AggregateExpression|"
            r"aggregate_counts|sumCountsAcrossCells|make_pseudobulk)\s*\(|"
            r"groupby\([^\n]+\).*?\.sum\(|(?:rowSums|colSums)\s*\(\w+\[\s*,\s*\w+", unquoted, re.I)
        fields = re.sub(r"(?m)#.*", "", code).lower()
        averages = re.search(r"""(?:statistics|mode|use\.assay\.type)\s*=\s*["'](?:mean|median|logcounts)["']""", fields)
        if not aggregation or averages or not (
            re.search(r"sample|donor|patient|replicate|orig\.ident|subject", fields)
            and re.search(r"groups_col|cell[._ ]?type|collabels|cluster|annotation|label|group\.by|cell[._ ]?class", fields)
        ):
            return form, "input-mismatch", "没有同时定位到所需的计数汇总与样本层级证据。单独的差异分析调用不足以完成 pseudobulk。"
        call = aggregation
    if read_h5ad and not (python_reads_h5ad(tree) if tree is not None else H5AD_CALL.search(unquoted)):
        return form, "input-mismatch", "该文件没有可定位的 H5AD 读取调用。"
    if operation == "doublet" or exclude_doublet:
        detector = {"python": r"scrublet|scrub_doublets|doublet_detection",
                    "r": r"scDblFinder|doubletFinder(?:_v3)?|computeDoubletDensity"}.get(language)
        detected = detector and re.search(rf"\b(?:{detector})\s*\(", unquoted, re.I)
        if detected and exclude_doublet:
            return form, "input-mismatch", "该脚本包含本次排除的双细胞检测调用。"
        if not detected and operation == "doublet":
            return form, "input-mismatch", "未定位到该语言的双细胞检测调用。读取或展示外部标记不能代替检测。"
        if detected:
            call = detected
    if call:
        number = code.count("\n", 0, call.start()) + 1
        line = code.splitlines()[number - 1].partition("#")[0].strip()
        candidate["match_reason"].update(operation_line=number, operation_code=line,
                                         operation_call=call[0].split("(")[0].strip())
    if operation == "fastq-to-count":
        command = re.search(
            r"(?m)^\s*(?:\S*/)?(cellranger\s+(?:count|multi)|spaceranger\s+count|simpleaf\s+quant|"
            r"salmon\s+alevin|alevin-fry\s+quant|STAR\b(?=[^#]*?--soloType))\b", unquoted)
        if not command:
            return form, "input-mismatch", "未定位到从测序读段开始的计数或定量命令。"
        tool = command[1]
        note = "需要上一步比对结果，不能直接读取 FASTQ。" if tool.startswith("alevin-fry") else "须核对读段结构及输出格式。"
        return form, "structure-checked", f"定位到 {tool}。{note}"
    if operation == "velocity" and not re.search(r"\b(?:velocity|velocity_graph|gene_relative_velocity_estimates)\s*\(", unquoted):
        return form, "input-mismatch", "未定位到速度估计或速度图计算，需另查原方法。"
    if form == "notebook-cell":
        return form, "notebook-context", "在原 Notebook 中核对单元顺序、内核及 magic。"
    if tree is not None:
        return form, "syntax-checked", "通过 Python 语法检查。变量、依赖和输入仍需核对。"
    return form, "structure-checked", "已核对来源和文本形态。语法和运行条件需另行检查。"

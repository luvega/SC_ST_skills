---
title: SCST 讲解与写作 skill 使用记录
created: 2026-10-03
type: maintenance
status: active
topics: [writing, provenance, textbook]
source_files: []
related: [book_chapter_map.md]
wiki_role: maintenance
source_count: 0
last_reviewed: 2026-10-03
claims: []
relations:
  - type: applies_to
    target: book_chapter_map.md
---

# SCST 讲解与写作 skill 使用记录

2026-10-03，用户指定 `personal-writing-style`、`shuorenhua`、`sepia`，用于本轮教材讲解和配套说明。已有方法稿按技术文档与教程审校，先记录问题，再作局部修订。来源、数字、代码、命令、引用、对象类型和解释边界均为保护项。方法章所需的固定栏目、操作步骤和必要科学对比继续保留。

| Skill | 实际本地入口 | 本轮作用 | 记录边界 |
|---|---|---|---|
| personal-writing-style | `C:/Users/xsui/.codex/skills/personal-writing-style/SKILL.md` | 读取 `references/style-profile.md`，核对可用文体和规则确认状态 | 当前只有中文基金申请候选观察，未建立已确认的教学讲义风格；不把基金范例移用于教材事实，也不声称已匹配个人教学风格。 |
| shuorenhua | `C:/Users/xsui/.codex/skills/shuorenhua/SKILL.md` | 按 docs 场景检查具体主语、动作、套话、语域和冗余，先保真再回读 | 保护术语、风险说明和可复现信息；不按短语表机械替换。 |
| sepia | `C:/Users/xsui/.codex/skills/sepia/SKILL.md` | 采用 professional/technical tutorial 路由，对现有文稿先列缺陷再 refactor，新说明按 write 路由 | 不为制造自然感加入虚构经历、结果或作者习惯；固定教材结构本身不作为缺陷。 |

实际补读范围包括：personal 的风格档案；shuorenhua 的 protected-spans、positive-style、operation-manual、structures 及适用场景/短语参考；sepia 的 professional-pass、domains/tech-articles、discourse-pass 第1–3节、style-pass 和 voice-skills。各审校记录列出逐章或逐文档发现及处理结果，位于本地 `outputs/maintenance/writing_style_review/`。共享 skill 文件和个人风格样本没有被复制、修改或登记为本轮新样本。

初稿还使用了本地 `academic-chinese-style` 和 `no-ai-slop`。当时未找到 `remove-ai-flavor` 和 `stop-slop`，因此没有记录为已执行。以上使用记录支持写作过程追溯，不证明代码可运行，也不增加生物学证据强度。

Sepia 入口声明 MIT；其余两个本地入口未声明许可证。本书保存自行编写的说明与使用记录，不发布这些 skill 的全文、参考材料或私有范文。若以后复制其内容或公开分发样本，需要单独核对授权。

## 第6章详细样稿改写，2026-10-03

本轮先保存旧稿并建立`references/teaching_reviews/ch06_preflight.md`，列出八项缺陷和必须保留的内容。按用户确认的初学者教程要求重组正文，新增实验背景、数值演算、同章深读、连续R/Python路线、图表判读和带理由的练习答案。

personal-writing-style用于确认语体范围：现有基金候选档案不构成教材个人风格证据。shuorenhua先核对术语、参数、来源、运行数值和解释边界，再处理主语、重复和口号式表达。sepia按technical tutorial处理旧稿的保留与重组，新增段落按write路线；初学者所需定义、递进和专业细节保留，不采用面向熟练工程师的省略。

实际回读包括：示意与真实数据标签一致性、图中颜色与正文一致性、R/Python算法区别、原始counts保存、未运行来源案例状态，以及课程原转录与AI纪要的条件差异。源材料逐点台账位于`references/teaching_coverage/ch06.md`；修订与交付检查位于`references/teaching_reviews/ch06_delivery_review.md`。这次审阅没有确认个人教学风格，也没有代替用户的教学理解验收。

## 第10与17章续写，2026-10-03

第6章实际稿获用户认可后，先记录ch10_ch17_preflight的完整缺陷与保留项，再按technical tutorial路线重组第10/17章。继续应用personal-writing-style的文体范围检查、shuorenhua的术语/数值保护与具体解释、sepia的技术教程回读；没有把基金范例改称个人教学风格。

本轮保留并展开实验背景、供体相关性、聚合/设计/BH演算、对象前置与变化、坐标/面积/边界演算、每图轴/点/颜色/限制、24题答案。逐幅核对后修正QC演示三面板顺序、分子归属颜色和FOV点/边界图例；来源冲突与旧/新API单独记录。运行通过只属于固定输入代码，语言回读不验证其他专项或生物学结论。

## 第17章整张 Visium HD 供图续写，2026-12-12

按技术教程写新小节。personal-writing-style 用于核对文体范围，沿用第17章现有讲解语体。shuorenhua 保留坐标、标签、计数分母与术语，回读公式、练习答案和图例。sepia 按 technical tutorial 组织新段，从重复标签与重复计数的问题展开。已配准供图范围、图外 bin、Space Ranger 对照和独立验证边界依据运行记录。

## 第 24 章 H&E 与 TLS，2026-12-12

以原有注释表的 5/9 为起点，解释检测与分期如何影响分母。沿用 personal-writing-style 的文体适用范围、shuorenhua 的术语与数字回读、sepia 的技术教程顺序。模型类别、裁图坐标、分数与证据范围依据[实测记录](../examples/studies/tls-he-validation.json)单独核对。pstack:poteto-mode 和 ponytail 用于代码审查与验证组织。

## 第 24 章同片全图检测与计数，2026-12-12

教程围绕同一处结构为何被重复计数展开，沿用单窗章节对术语、坐标和分母的讲法。pstack:poteto-mode 和 ponytail 用于安排复算与代码复用。真实图表由 [SCST 绘图脚本](../scripts/book/build_tls_he_whole_figures.py)从固定切片、模型输出与人工轮廓生成，[图表来源](../book/assets/figures/ch24/tls-he-whole.provenance.json)和[实测记录](../examples/studies/tls-he-whole-validation.json)单独保存。

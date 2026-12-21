import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from common import ROOT, REPORTS, FIG

OUT = ROOT / "建模实验报告" / "建模实验报告-开源仓库热度预测.docx"
CN = "宋体"
HEI = "黑体"
EN = "Times New Roman"


def set_font(run, cn=CN, size=10.5, bold=False):
    run.font.name = EN
    run.font.size = Pt(size)
    run.font.bold = bold
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:ascii"), EN)
    fonts.set(qn("w:hAnsi"), EN)
    fonts.set(qn("w:eastAsia"), cn)


def add_par(doc, text, cn=CN, size=10.5, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
            line=1.5, first=21, before=0, after=0, keep=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = align
    pf.line_spacing = line
    if first:
        pf.first_line_indent = Pt(first)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = keep
    if text:
        set_font(p.add_run(text), cn, size, bold)
    return p


def add_h1(doc, text):
    p = add_par(doc, text, HEI, 12, True, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 0, 10, 4, True)
    p.paragraph_format.keep_together = True


def add_h2(doc, text):
    p = add_par(doc, text, HEI, 10.5, True, WD_ALIGN_PARAGRAPH.LEFT, 1.5, 0, 6, 4, True)
    p.paragraph_format.keep_together = True


def add_caption(doc, text, before=4, after=2):
    add_par(doc, text, HEI, 9, False, WD_ALIGN_PARAGRAPH.CENTER, 1.5, 0, before, after, True)


def set_cell_border(cell, edges):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    for edge, size in edges.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)


def add_table(doc, headers, rows, widths, aligns):
    table = doc.add_table(rows=1, cols=len(headers))
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "8")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    for edge in ("left", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)

    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    for tag in ("w:tblHeader", "w:cantSplit"):
        el = OxmlElement(tag)
        el.set(qn("w:val"), "true")
        trPr.append(el)
    for i, (h, w) in enumerate(zip(headers, widths)):
        cell = hdr.cells[i]
        cell.width = Cm(w)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_border(cell, {"bottom": 4})
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(1.5)
        p.paragraph_format.space_after = Pt(1.5)
        set_font(p.add_run(str(h)), CN, 9, False)

    for row in rows:
        r = table.add_row()
        trPr = r._tr.get_or_add_trPr()
        el = OxmlElement("w:cantSplit")
        el.set(qn("w:val"), "true")
        trPr.append(el)
        for i, (v, w, a) in enumerate(zip(row, widths, aligns)):
            cell = r.cells[i]
            cell.width = Cm(w)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.alignment = {"l": WD_ALIGN_PARAGRAPH.LEFT,
                                            "c": WD_ALIGN_PARAGRAPH.CENTER,
                                            "r": WD_ALIGN_PARAGRAPH.RIGHT}[a]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            set_font(p.add_run(str(v)), CN, 9, False)
    return table


def add_figure(doc, path, caption, width=15.0, before=4):
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width))
    add_caption(doc, caption, before=2, after=6)


def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._element.addnext(fld)
    set_font(run, CN, 9, False)


def f4(v):
    return f"{v:.3f}"


def main():
    comp = pd.read_csv(REPORTS / "model_comparison.csv")
    tune = pd.read_csv(REPORTS / "tuning_results.csv")
    schemes = pd.read_csv(REPORTS / "data_scheme_comparison.csv")
    groups = pd.read_csv(REPORTS / "case_group_performance.csv")
    imp = pd.read_csv(REPORTS / "improvement_comparison.csv")
    stab = pd.read_csv(REPORTS / "stability_rounds.csv")
    stab_sum = pd.read_csv(REPORTS / "stability_summary.csv")
    test_lang = pd.read_csv(REPORTS / "test_by_language.csv")
    metrics = json.loads((REPORTS / "final_test_metrics.json").read_text(encoding="utf-8"))

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for m in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(sec, m, Cm(2.5))
    add_page_number(sec)
    normal = doc.styles["Normal"]
    normal.font.name = EN
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), CN)

    add_par(doc, "开源仓库热度预测建模实验报告", HEI, 18, True, WD_ALIGN_PARAGRAPH.CENTER, None, 0, 0, 6)
    add_par(doc, "基于 GitHub、npm 与 PyPI 多源数据的模型比较、改进与测试", CN, 12, False,
            WD_ALIGN_PARAGRAPH.CENTER, None, 0, 0, 4)
    add_par(doc, "梁钦胜    2415070111    24 计本班    人工智能学院 计算机科学与技术", CN, 10.5, False,
            WD_ALIGN_PARAGRAPH.CENTER, None, 0, 0, 4)
    add_par(doc, "代码仓库    https://github.com/LL124-Arch/scikit-learn", CN, 10.5, False,
            WD_ALIGN_PARAGRAPH.CENTER, None, 0, 0, 14)

    add_h1(doc, "一、建模任务与评价方式")
    add_par(doc, "本次的任务是判断一个开源仓库能不能达到同语言前 25% 的星标水平。数据沿用第二次课确定的 636 条样本，"
                 "标签为星标数是否不低于该语言样本的 75 分位；本次不再重新采集，也不改动标签口径，只在同一份数据上完成"
                 "模型选择、参数调整、数据方案比较、案例分析与稳定性检验，最后用预留的测试集给出结论。")

    add_h2(doc, "1.1  数据与建模对象")
    add_par(doc, "数据按语言 × 标签分层，以 7∶1.5∶1.5 切分为训练、验证、测试三部分，表 1 给出三部分的规模与正类比例。"
                 "验证集承担全部选择工作，测试集自始至终不参与模型、参数和数据方案的比较，只在最终测试阶段使用一次。")
    add_caption(doc, "表 1  建模使用的三部分数据")
    add_table(doc, ["划分", "样本量", "正类", "正类比例", "用途"],
              [["训练集 train", "445", "168", "37.8%", "训练模型、交叉验证"],
               ["验证集 valid", "95", "36", "37.9%", "模型、参数与数据方案比较"],
               ["测试集 test", "96", "36", "37.5%", "最终评价，只使用一次"]],
              [3.2, 2.4, 2.0, 2.6, 5.6], ["l", "c", "c", "c", "l"])
    add_par(doc, "18 个入模字段分四类：语言与账号类型是类别字段；仓库规模与成熟度包括年龄、体积、话题数、简介长度、"
                 "许可证、Wiki、Pages、Discussions；README 文本包括词数、是否给出安装命令、徽章数、是否触达截断上限、"
                 "是否抓取失败；此外还有简介缺失标记与 npm、PyPI 两个生态命中标记。")
    add_par(doc, "字段处理保持克制。体积跨四个数量级，取 log(1+x) 后入模，其余数值保持原值；语言与账号类型做独热编码，"
                 "未出现的取值按零向量处理。逻辑回归、K 近邻、支持向量机与朴素贝叶斯对量纲敏感，在其前面加中位数填补与标准化；"
                 "随机森林与梯度提升树直接用原值，不缩放。")

    add_h2(doc, "1.2  模型输入与输出")
    add_par(doc, "输入是一条仓库记录的上述 18 个字段，输出是该仓库达到同语言 75 分位的概率，按 0.5 判定为正类，"
                 "即判为高热度。各模型除随机种子固定为 42 外，参数全部取 scikit-learn 默认值；需要手动设定的，"
                 "在第二部分单独记录初始值。")
    add_par(doc, "参照方法选的是「一律判为训练集最常见类别」。训练集负类占 62.2%，这个方法会把全部样本判为负类，"
                 "准确率 0.621、正类 F1 为 0，用来衡量其他模型的增量是否有意义。")

    add_h2(doc, "1.3  评价指标")
    add_par(doc, "正类只占 37.7%，把全部样本判为负类也能得到 0.621 的准确率，所以准确率只能作为参考。主指标取正类的 F1，"
                 "它同时约束查准与查全，与「找出值得跟进的项目」这一实际用途相符；同时报告 PR-AUC 与 ROC-AUC，"
                 "前者对类别不平衡更敏感，其无技巧基线等于正类比例 0.379，后者衡量整体排序能力。")

    add_h1(doc, "二、模型比较与参数调整")
    add_h2(doc, "2.1  参照方法与初始对照")
    add_par(doc, "六个机器学习方法在默认参数下训练，同一份训练集拟合、同一份验证集评价，结果见表 2 与图 1。")
    add_caption(doc, "表 2  参照方法与六个模型的初始对照（验证集 95 条）")
    rows = []
    for _, r in comp.iterrows():
        rows.append([r["编号"], r["模型"], f"{r['准确率']:.3f}", f"{r['精确率']:.3f}", f"{r['召回率']:.3f}",
                     f"{r['F1']:.3f}", f"{r['PR_AUC']:.3f}", f"{r['ROC_AUC']:.3f}"])
    add_table(doc, ["编号", "模型", "准确率", "精确率", "召回率", "F1", "PR-AUC", "ROC-AUC"], rows,
              [1.2, 2.8, 1.7, 1.7, 1.7, 1.6, 1.8, 1.8], ["c", "l", "c", "c", "c", "c", "c", "c"])
    add_par(doc, "初始结果里没有哪一项全面领先。决策树的 F1 最高（0.568），K 近邻次之（0.561），但两者的 PR-AUC 只有 0.463 与 0.526，"
                 "说明分数靠把接近一半的样本判成正类换来，排序能力并不好。支持向量机精确率 0.733 为最高，召回却只有 0.306，"
                 "过于保守。随机森林准确率 0.674、PR-AUC 0.647，排序能力最好，但阈值偏紧，漏掉了 20 个正类。"
                 "高斯朴素贝叶斯召回 0.889，同时误判 54 个负类，F1 0.525。")
    add_figure(doc, FIG / "fig1_model_comparison.png", "图 1  各模型在验证集上的 F1 与 PR-AUC")
    add_par(doc, "参照方法之外的所有模型都明显优于「全判负类」，说明 18 个字段里确实含有可用信号，"
                 "但最好的一组也只有 0.568 的 F1，与 0.379 的随机基线相比提升有限，说明标签本身带有相当的不确定性。")

    add_h2(doc, "2.2  参数调整")
    add_par(doc, "从初始结果中挑出三类有改进空间的对象：随机森林排序最好但阈值偏紧，梯度提升树同属树集成却明显欠拟合，"
                 "逻辑回归是唯一的线性基线。调整时数据划分、输入字段与评价指标全部不变，只在训练集上拟合、验证集上比较。"
                 "随机森林试了 19 组（树的数量 × 最大深度 × 叶节点最小样本数），梯度提升树 17 组（轮数 × 学习率 × 深度 × 子采样），"
                 "逻辑回归 5 组（正则强度 alpha）。")
    add_caption(doc, "表 3  三个模型的初始参数与最优参数对照")
    pick = {
        "随机森林": "n_estimators=500，max_depth=None，min_samples_leaf=1",
        "梯度提升树": "n_estimators=200，learning_rate=0.05，max_depth=2，subsample=0.8",
        "逻辑回归": "初始参数（alpha=1）",
    }
    rows = []
    for name, best_params in pick.items():
        sub = tune[tune["模型"] == name]
        init = sub[sub["组别"] == "初始参数"].iloc[0]
        best = sub.sort_values(["F1", "PR_AUC"], ascending=False, kind="mergesort").iloc[0]
        rows.append([name, f"{init['F1']:.3f}", f"{init['PR_AUC']:.3f}", best_params,
                     f"{best['F1']:.3f}", f"{best['PR_AUC']:.3f}", f"{best['F1'] - init['F1']:+.3f}"])
    add_table(doc, ["模型", "初始 F1", "初始 PR-AUC", "最终参数", "调整后 F1", "调整后 PR-AUC", "F1 变化"], rows,
              [2.2, 1.7, 2.0, 5.2, 1.7, 1.8, 1.4], ["l", "c", "c", "l", "c", "c", "c"])
    add_figure(doc, FIG / "fig2_param_tuning.png", "图 2  三组参数网格的验证结果（红线为 F1 最高的一组）")
    add_par(doc, "随机森林的收益来自树的规模与叶节点下限。500 棵、不限制深度、叶节点最小 1 样本这一组在 19 组中 F1 与 PR-AUC 同时最高；"
                 "把深度限制到 8 或 12 之后 F1 掉到 0.48~0.53，说明本题的信号以特征之间的局部交互为主，过早剪枝会把有效切分砍掉。"
                 "叶节点最小样本数从 1 提到 3 或 5，精确率上升而召回下降，F1 反而变差。")
    add_par(doc, "梯度提升树最好的一组是 200 轮、学习率 0.05、深度 2、子采样 0.8，F1 从 0.459 提到 0.563，仍低于随机森林。"
                 "它的难点在于正类只有 168 条，提升过程容易被少数难样本支配，深度再大或轮数再多都会转向过拟合。"
                 "逻辑回归在 alpha 取 20、5、1、0.2 四组下，PR-AUC 的差别不到 0.005，F1 在 0.47~0.51 之间，"
                 "说明线性模型在当前特征表达下已经到顶，保留初始参数。")

    add_h2(doc, "2.3  参数调整的结论")
    add_par(doc, "入选的是随机森林的 500 棵树一组：验证集 F1 0.615、PR-AUC 0.683、ROC-AUC 0.736，"
                 "相比初始参数 F1 提高 0.107，PR-AUC 提高 0.036，是三项调整里唯一有实际收益的。"
                 "后续的数据方案比较、案例分析与改进都固定这组参数，不再变动。")

    add_h1(doc, "三、数据方案比较")
    add_h2(doc, "3.1  方案设计与评估方式")
    add_par(doc, "第二次课保留了六套候选数据集，但它们改的是标签口径与筛选范围，标签一旦改变，验证结果就无法与主方案放在一起比较。"
                 "因此这里以 636 条主方案为基准，每次只改动一项：训练样本数量、输入字段、类别编码、样本范围。"
                 "评估固定用同一份验证集 95 条，模型与参数固定为第二部分选出的随机森林。")
    add_caption(doc, "表 4  五套数据方案的对照（验证集 95 条）")
    rows = []
    for _, r in schemes.iterrows():
        rows.append([r["方案"], r["调整内容"], str(r["训练样本"]), str(r["字段数"]),
                     f"{r['F1']:.3f}", f"{r['PR_AUC']:.3f}", f"{r['F1 变化']:+.3f}"])
    add_table(doc, ["方案", "调整内容", "训练样本", "字段数", "F1", "PR-AUC", "F1 变化"], rows,
              [3.2, 5.6, 1.6, 1.3, 1.3, 1.5, 1.5], ["l", "l", "c", "c", "c", "c", "c"])
    add_figure(doc, FIG / "fig3_data_schemes.png", "图 3  五套数据方案的验证集 F1")
    add_h2(doc, "3.2  结果与解释")
    add_par(doc, "四项调整全部让 F1 下降，降幅 0.067~0.084，没有一项接近初始方案。训练集扩容的下降最容易解释："
                 "补入的 456 条样本正类只占 22.6%，年龄中位数 356 天，而主方案的年龄中位数是 2378 天，"
                 "训练分布整体向「刚创建、还没起量」的仓库偏移，模型把年轻仓库的低热度当成常态，验证集上的判别随之变钝。")
    add_par(doc, "删掉 README 五个字段后 F1 掉 0.084，说明 README 词数与徽章数并非噪声，它们承担了一部分项目成熟度的信息。"
                 "去掉语言独热编码后 F1 掉 0.070，与「标签本身按语言定义」一致：不同语言的星标尺度相差近 9 倍，"
                 "失去语言标识后，模型无法校准同一套阈值。剔除 7 条 README 抓取失败的训练样本只让 F1 掉 0.067，"
                 "这一项更多是样本量减少的结果，而不是分布改善。")
    add_h2(doc, "3.3  结论")
    add_par(doc, "保留第二次课的 636 条初始方案，后续不再改动数据。这个结果与第二次课的判断一致："
                 "数据层面的收益已经在质量检查、候选集比较阶段拿到，到建模阶段再动样本量与字段，代价大于收益。")

    add_h1(doc, "四、案例分析与模型改进")
    add_h2(doc, "4.1  分组表现")
    add_par(doc, "把验证集 95 条的逐样本预测按语言、README 是否缺失、是否命中 npm 三组汇总，见表 5 与图 4。"
                 "整体漏判 16 个正类、误判 9 个负类，准确率 0.737。")
    add_caption(doc, "表 5  验证集的分组表现")
    rows = []
    for _, r in groups.iterrows():
        rows.append([r["分组"].replace("README 缺失", "README 缺失标记").replace("npm 命中", "npm 命中"),
                     str(r["样本"]), str(r["正类"]), f"{r['F1']:.3f}", f"{r['命中率']:.3f}"])
    add_table(doc, ["分组", "样本", "正类", "F1", "判对比例"], rows,
              [6.0, 2.0, 2.0, 2.6, 3.4], ["l", "c", "c", "c", "c"])
    add_figure(doc, FIG / "fig4_case_analysis.png", "图 4  验证集混淆矩阵与分语言 F1")
    add_par(doc, "语言之间的差别最大。Go 与 JavaScript 的 F1 都是 0.80，TypeScript 与 Rust 0.75，Java 0.55，C++ 0.44，"
                 "Python 0.29，Jupyter Notebook 为 0。README 缺失与 npm 命中的两个分组样本太少（4 条与 7 条），"
                 "组内 F1 的差异不足以说明规律。")

    add_h2(doc, "4.2  代表案例")
    add_par(doc, "从逐样本结果中选四个案例，覆盖小样本语言、新近爆发、老牌大仓库与阈值边界四种情形，见表 6。")
    add_caption(doc, "表 6  验证集的代表案例")
    add_table(doc, ["案例", "仓库", "语言", "星标 / 门槛", "年龄（天）", "体积（MB）", "概率", "判定"],
              [["1", "NirDiamant/RAG_Techniques", "Jupyter", "30581 / 10074", "870", "39", "0.126", "漏判"],
               ["2", "deepseek-ai/DeepSeek-V3", "Python", "104947 / 91824", "704", "1.7", "0.136", "漏判"],
               ["3", "enonic/xp", "Java", "211 / 30577", "5331", "212", "0.738", "误判"],
               ["4", "vitejs/vite", "TypeScript", "84209 / 90108", "2414", "77", "0.610", "误判"],
               ["5", "h5bp/html5-boilerplate", "JavaScript", "57707 / 60205", "6154", "22", "0.578", "误判"]],
              [1.0, 4.4, 1.8, 2.6, 1.6, 1.5, 1.2, 1.0], ["c", "l", "l", "c", "c", "c", "c", "c"])
    add_par(doc, "案例 1 是 Jupyter Notebook 的 RAG_Techniques，30581 星，门槛只有 10074，模型给出 0.126。"
                 "该语言全样本 38 条、验证集 6 条，模型几乎没有可学的模式，语言先验接近零；"
                 "再叠加 40 MB 的体积和 18 个话题，模型更倾向把它当成「体量大但热度一般」的项目。这类错误来自样本量，不是特征本身。")
    add_par(doc, "案例 2 是 DeepSeek-V3，104947 星，创建仅 704 天，体积只有 1.7 MB。模型最依赖年龄（重要性 0.183）与体积（0.144），"
                 "一个年轻、体积小的仓库在这两个维度上都处于劣势，概率只有 0.136。案例 1 与案例 2 的共性是热度形成速度快于模型对成熟度的预期，"
                 "而这份数据只有一个时点，模型看不到增长过程。")
    add_par(doc, "案例 3 是 Java 的 enonic/xp，211 星，14 年历史，体积 212 MB，模型给出 0.738。"
                 "体积与年龄正是前两位特征，这个案例暴露了它们的副作用：老而大的仓库会被推高热度，"
                 "说明树模型在用「规模」代替「受欢迎程度」。")
    add_par(doc, "案例 4 与案例 5 是阈值两侧的样本。vite 84209 星、门槛 90108，差 6.5%；html5-boilerplate 57707 星、门槛 60205，差 4%，"
                 "两者都被判成热门（0.610 与 0.578）。标签按 75 分位切分，阈值两侧的仓库在特征上几乎连续，"
                 "这类判断接近随机，构成了 F1 的上限，也解释了为什么最好的模型 F1 也只有 0.6 左右。")

    add_h2(doc, "4.3  改进措施与效果")
    add_par(doc, "案例 1、2 指向漏判，案例 3、4 指向误判，据此设计三项改动，每项只动一个方面：给正类加权的 I1，"
                 "把判定阈值从 0.5 改为交叉验证选值的 I2，以及删去弱字段再加权的 I3。三项都在原训练集上拟合，用同一验证集评价。")
    add_caption(doc, "表 7  改进前后的验证结果")
    rows = []
    for _, r in imp.iterrows():
        rows.append([r["方案"], r["改动内容"], f"{r['精确率']:.3f}", f"{r['召回率']:.3f}", f"{r['F1']:.3f}",
                     f"{r['PR_AUC']:.3f}", str(int(r["FP"])), str(int(r["FN"]))])
    add_table(doc, ["方案", "改动内容", "精确率", "召回率", "F1", "PR-AUC", "误判", "漏判"], rows,
              [3.0, 5.0, 1.5, 1.5, 1.3, 1.5, 1.0, 1.0], ["l", "l", "c", "c", "c", "c", "c", "c"])
    add_par(doc, "三项改动没有一项全面变好。I1 的召回没有按预期上升，反而从 0.556 掉到 0.472，F1 降到 0.540，"
                 "说明在当前样本量下重加权主要放大了抽样噪声，正类样本被重复计入后，树的切分点集中在少数难样本上。")
    add_par(doc, "I2 把阈值降到 0.29，召回升到 0.861，但误判从 9 个涨到 37 个，精确率只有 0.456，F1 0.596。"
                 "低阈值换来的高召回建立在大量误判之上，对「筛选值得跟进的仓库」没有实际帮助。")
    add_par(doc, "I3 删去重要性低于 0.03 的四个字段（README 徽章数、README 截断标记、Discussions 开关、简介缺失标记），"
                 "并启用类别权重，F1 升到 0.623、PR-AUC 升到 0.712，误判从 9 个降到 6 个，漏判从 16 个增到 17 个。"
                 "它与案例 3 的判断吻合：删掉弱字段后，老而大的仓库不再靠无关标记被推高，enonic/xp 的概率从 0.738 降到 0.612。"
                 "但案例 1、2 的概率仍在 0.12~0.14 附近，漏判没有改善，说明这一类错误来自样本结构与特征，不是判定规则能解决的。")

    add_h2(doc, "4.4  是否保留改动")
    add_par(doc, "I3 在验证集上 F1 提高 0.008、PR-AUC 提高 0.029，幅度与单次验证的波动相当。"
                 "按指南的要求，这里先把它作为候选方案 B，与调参后的随机森林 A 一起交给第五部分的重复验证，"
                 "由波动范围决定是否采用，而不是凭这一组数字下结论。")

    add_h1(doc, "五、稳定性检验与最终测试")
    add_h2(doc, "5.1  检验设计")
    add_par(doc, "把训练集与验证集合并成 540 条，按语言 × 标签分层重新抽取 445 条训练、95 条验证，重复五轮，测试集始终不动。"
                 "每轮里两套方案共用同一份划分、同一组指标：A 是调参后的随机森林，B 是第四部分的 I3。")
    add_caption(doc, "表 8  五轮重抽样的验证结果")
    a = stab[stab["方案"].str.startswith("A")].set_index("轮次")["F1"]
    b = stab[stab["方案"].str.startswith("B")].set_index("轮次")["F1"]
    rows = [[str(i), f"{a[i]:.3f}", f"{b[i]:.3f}", f"{b[i] - a[i]:+.3f}"] for i in a.index]
    sa = stab_sum.iloc[0]
    sb = stab_sum.iloc[1]
    rows.append(["均值", f"{sa['F1 均值']:.3f}", f"{sb['F1 均值']:.3f}", f"{sb['F1 均值'] - sa['F1 均值']:+.3f}"])
    rows.append(["标准差", f"{sa['F1 标准差']:.3f}", f"{sb['F1 标准差']:.3f}", "—"])
    add_table(doc, ["轮次", "方案 A 的 F1", "方案 B 的 F1", "B − A"], rows,
              [3.2, 3.6, 3.6, 3.2], ["c", "c", "c", "c"])
    add_figure(doc, FIG / "fig5_stability.png", "图 5  两套方案在五轮重抽样中的 F1")
    add_h2(doc, "5.2  波动范围与优劣变化")
    add_par(doc, f"同一套方案在不同划分下的差别远大于两套方案之间的差别。A 的 F1 在 0.476~0.625 之间，标准差 {sa['F1 标准差']:.3f}；"
                 f"B 在 0.500~0.615 之间，标准差 {sb['F1 标准差']:.3f}。两者均值相差 {sb['F1 均值'] - sa['F1 均值']:+.3f}，"
                 "B 只在第三轮赢了 0.024，其余四轮分别输了 0.010、0.010、0.009 与 0.036，优劣并不稳定。")
    add_par(doc, "结论是：在 540 条样本、95 条验证的规模下，验证集 F1 的抽样误差约 ±0.05，"
                 "小于这个幅度的差别不足以支撑方案选择。B 的改动只改善误判、不改善漏判，也没有在重复验证中体现出一致优势，"
                 "因此不保留，最终方案取 A。")
    add_h2(doc, "5.3  最终方案与测试集结果")
    add_par(doc, "最终方案是随机森林：500 棵树、不限制深度、叶节点最小 1 样本，18 个字段，判定阈值 0.5。"
                 "确定方案后，把训练集与验证集合并为 540 条重新训练，用从未参与任何选择的 96 条测试集评价，"
                 "结果见表 9 与图 6。")
    add_caption(doc, "表 9  入选模型在测试集上的结果")
    add_table(doc, ["准确率", "精确率", "召回率", "F1", "ROC-AUC", "PR-AUC", "TP", "FP", "FN", "TN"],
              [[f"{metrics['准确率']:.3f}", f"{metrics['精确率']:.3f}", f"{metrics['召回率']:.3f}", f"{metrics['F1']:.3f}",
                f"{metrics['ROC_AUC']:.3f}", f"{metrics['PR_AUC']:.3f}", str(metrics["TP"]), str(metrics["FP"]),
                str(metrics["FN"]), str(metrics["TN"])]],
              [1.6, 1.6, 1.6, 1.4, 1.8, 1.7, 1.0, 1.0, 1.0, 1.0], ["c"] * 10)
    add_figure(doc, FIG / "fig6_final_test.png", "图 6  测试集的 PR 曲线与混淆矩阵")
    add_par(doc, f"测试集 F1 {metrics['F1']:.3f}，比验证集的 0.615 低 0.034，落在重抽样检验给出的 0.05 波动范围内，"
                 "说明前面的选择没有引入明显的乐观偏差。召回 0.500 意味着两个真正的高热度仓库只能抓到一个，是这份模型最实际的短板；"
                 f"精确率 {metrics['精确率']:.3f} 表示判为热门的仓库里有七成确实进了同语言前 25%。")
    add_h2(doc, "5.4  分语言测试表现")
    add_caption(doc, "表 10  测试集的分语言表现")
    rows = []
    for _, r in test_lang.iterrows():
        rows.append([r["语言"], str(int(r["样本"])), str(int(r["正类"])), f"{r['F1']:.3f}", f"{r['命中率']:.3f}"])
    add_table(doc, ["语言", "样本", "正类", "F1", "判对比例"], rows,
              [4.6, 2.0, 2.0, 3.0, 3.4], ["l", "c", "c", "c", "c"])
    add_par(doc, "C++ 在测试集上 F1 为 0，12 条样本里的 4 个正类全部漏判；Python 0.25，16 条只有 4 条正类判对。"
                 "Go、Rust、TypeScript、JavaScript 在 0.67~0.80，与验证集一致。Jupyter Notebook 只有 5 条样本、1 个正类，"
                 "F1 1.0 是样本太少造成的偶然结果，不能当作该语言可用的证据。")
    add_h2(doc, "5.5  适用范围与局限")
    add_par(doc, "这份模型适合在仓库立项或早期推广阶段，用公开元数据和 README 判断它有没有可能进入同语言前 25%，"
                 "用来筛出值得继续跟进的候选；不适合估计具体星标数，也不适合跨语言直接比较。局限有四点。")
    add_par(doc, "一是样本量小。训练 445 条、验证 95 条，单次 F1 的波动约 0.05，方案之间小于 0.05 的差别无法分辨，"
                 "这也是第五部分只保留一套方案而没有做模型融合的原因。")
    add_par(doc, "二是标签边界模糊。75 分位切分让阈值两侧的仓库在特征上连续，案例 4、5 这类样本的判定接近随机，"
                 "构成 F1 的上限，继续调参的收益有限。")
    add_par(doc, "三是语言覆盖不均。Jupyter Notebook 全样本只有 38 条，模型在该语言上基本无效；Python 与 C++ 的 F1 也明显低于 Go、Rust，"
                 "说明语言独热项只带来有限的校准能力。")
    add_par(doc, "四是缺少时间维度。数据是单时点截面，模型看不到星标增长速度，对近期爆发的仓库系统性低估，案例 2 就是典型。")
    add_h2(doc, "5.6  模型保存与复现")
    add_par(doc, "入选模型连同预处理流水线一起保存为 models/rf_hot_model.joblib，同目录的 model_card.json 记录训练样本、输入字段、"
                 "测试指标、用途与局限；代码/predict_demo.py 给出加载与预测的示例。代码、结果表与图表都在仓库 "
                 "https://github.com/LL124-Arch/scikit-learn 的「03-建模实验」目录下，按该目录 README 的顺序执行即可复现全部结果，"
                 "运行环境为 Python 3.13、scikit-learn 1.10、pandas 3.1，随机种子统一为 42。")

    doc.core_properties.author = "梁钦胜"
    doc.core_properties.last_modified_by = "梁钦胜"
    doc.core_properties.title = "开源仓库热度预测建模实验报告"
    doc.core_properties.comments = ""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print("已生成", OUT)
    print("段落数", len(doc.paragraphs), "表格数", len(doc.tables))


if __name__ == "__main__":
    main()

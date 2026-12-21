import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[2]
FIG = Path(__file__).resolve().parents[1] / 'figures'
CARD = json.loads((Path(__file__).resolve().parent / 'models' / 'model_card.json').read_text(encoding='utf-8'))
OUT = ROOT / '项目报告.docx'
CN = '宋体'
HEI = '黑体'
EN = 'Times New Roman'


def set_font(run, cn=CN, size=10.5, bold=False):
    run.font.name = EN
    run.font.size = Pt(size)
    run.font.bold = bold
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn('w:rFonts'))
    if fonts is None:
        fonts = OxmlElement('w:rFonts')
        rpr.append(fonts)
    fonts.set(qn('w:ascii'), EN)
    fonts.set(qn('w:hAnsi'), EN)
    fonts.set(qn('w:eastAsia'), cn)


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
    borders = tcPr.find(qn('w:tcBorders'))
    if borders is None:
        borders = OxmlElement('w:tcBorders')
        tcPr.append(borders)
    for edge, size in edges.items():
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), str(size))
        el.set(qn('w:space'), '0')
        el.set(qn('w:color'), '000000')
        borders.append(el)


def add_table(doc, headers, rows, widths, aligns):
    table = doc.add_table(rows=1, cols=len(headers))
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'bottom'):
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), '8')
        el.set(qn('w:space'), '0')
        el.set(qn('w:color'), '000000')
        borders.append(el)
    for edge in ('left', 'right', 'insideH', 'insideV'):
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'none')
        el.set(qn('w:sz'), '0')
        el.set(qn('w:space'), '0')
        el.set(qn('w:color'), 'auto')
        borders.append(el)
    tblPr.append(borders)

    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    for tag in ('w:tblHeader', 'w:cantSplit'):
        el = OxmlElement(tag)
        el.set(qn('w:val'), 'true')
        trPr.append(el)
    for i, (h, w) in enumerate(zip(headers, widths)):
        cell = hdr.cells[i]
        cell.width = Cm(w)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_border(cell, {'bottom': 4})
        p = cell.paragraphs[0]
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(1.5)
        p.paragraph_format.space_after = Pt(1.5)
        set_font(p.add_run(str(h)), CN, 9, False)

    for row in rows:
        r = table.add_row()
        trPr = r._tr.get_or_add_trPr()
        el = OxmlElement('w:cantSplit')
        el.set(qn('w:val'), 'true')
        trPr.append(el)
        for i, (v, w, a) in enumerate(zip(row, widths, aligns)):
            cell = r.cells[i]
            cell.width = Cm(w)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.alignment = {'l': WD_ALIGN_PARAGRAPH.LEFT,
                                            'c': WD_ALIGN_PARAGRAPH.CENTER,
                                            'r': WD_ALIGN_PARAGRAPH.RIGHT}[a]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            set_font(p.add_run(str(v)), CN, 9, False)
    return table


def add_figure(doc, name, caption, width=15.0, before=4):
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIG / name), width=Cm(width))
    add_caption(doc, caption, before=2, after=6)


def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    run._element.addnext(fld)
    set_font(run, CN, 9, False)


def main():
    m = CARD['测试集指标']
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for mar in ('top_margin', 'bottom_margin', 'left_margin', 'right_margin'):
        setattr(sec, mar, Cm(2.5))
    add_page_number(sec)
    normal = doc.styles['Normal']
    normal.font.name = EN
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn('w:eastAsia'), CN)

    add_par(doc, '开源仓库热度预测项目报告', HEI, 18, True, WD_ALIGN_PARAGRAPH.CENTER, None, 0, 0, 6)
    add_par(doc, '从多源数据采集、数据集构建、建模实验到桌面软件交付', CN, 12, False,
            WD_ALIGN_PARAGRAPH.CENTER, None, 0, 0, 4)
    add_par(doc, '梁钦胜    2415070111    24 计本班    人工智能学院 计算机科学与技术', CN, 10.5, False,
            WD_ALIGN_PARAGRAPH.CENTER, None, 0, 0, 2)
    add_par(doc, '代码仓库    https://github.com/LL124-Arch/scikit-learn', CN, 10.5, False,
            WD_ALIGN_PARAGRAPH.CENTER, None, 0, 0, 14)

    add_h1(doc, '一、项目概述')
    add_h2(doc, '1.1  目标用户与要解决的问题')
    add_par(doc, '这个软件面向需要在开源生态里做选择的人：选型的学生和开发者、引入依赖的企业团队、'
                 '以及想了解自己项目位置的维护者。他们面对的共同问题是信息不完整——GitHub 上能看到星标、'
                 '话题和 README，但看不出这些表面信息背后，一个项目有没有可能进入同语言的高热度梯队。'
                 '本项目把这个问题做成一个二分类任务：只用仓库创建后就能公开拿到的元数据、README 文本和 '
                 'npm、PyPI 的命中情况，预测该仓库的星标数能否达到同语言样本的 75 分位以上，输出一个概率和判定，'
                 '供使用者按自己的偏好设阈值。软件在仓库立项或早期推广阶段使用，用来筛出值得继续跟进的候选，'
                 '不用于估计具体星标数，也不用于跨语言直接比较。')
    add_h2(doc, '1.2  四次课的完成情况')
    add_par(doc, '项目按四节课推进，各阶段的任务与产出见表 1。第一节课完成选题论证与三源采集；'
                 '第二节课做质量检查、探索分析和候选数据集比较，确定最终数据集；第三节课完成模型比较、'
                 '参数调整、数据方案比较、案例分析、稳定性检验与最终测试，确定入选模型；第四节课把模型封装成 '
                 'Windows 桌面应用，完成打包、安装程序与本报告。四次课的代码、数据、图表和报告都在仓库的 '
                 '01 至 04 四个目录下，各目录 README 写明运行顺序。')
    add_caption(doc, '表 1  四次课的任务与完成情况')
    add_table(doc, ['阶段', '主要任务', '主要产出', '状态'],
              [['第一次课', '选题论证、GitHub/npm/PyPI 三源采集、初版数据集', '开题报告、采集脚本、1116 条仓库记录', '完成'],
               ['第二次课', '质量检查、EDA、六套候选集比较、最终数据集', '数据集报告、636 条最终数据集', '完成'],
               ['第三次课', '七模型比较、调参、数据方案、案例、稳定性、最终测试', '建模实验报告、入选随机森林模型', '完成'],
               ['第四次课', '桌面应用、exe 与安装程序打包、最终报告', '安装程序、用户手册与本报告', '完成']],
              [2.2, 6.2, 5.4, 1.6], ['l', 'l', 'l', 'c'])
    add_h2(doc, '1.3  对照开题报告的落实与调整')
    add_par(doc, '开题报告定的题目、标签口径和数据来源都落实了：标签仍是同语言星标 75 分位，数据仍来自 '
                 'GitHub 元数据、README、npm 与 PyPI 四个公开入口，采集脚本串行加退避的做法也沿用下来。'
                 '第一节课采集 1144 条、剔除主语言不符后 1116 条；第二节课进一步清洗得 1092 条，'
                 '再筛出创建满 365 天的 636 条作为最终样本，正类 240 条（37.7%）。有四处设计在后续课程中做了调整，'
                 '这里说明原因和影响。')
    add_par(doc, '第一处是文本与话题特征。开题报告计划把 README 做 TF-IDF 后用截断 SVD 降到 128 维，'
                 '再拼 100 维高频话题独热。实际改成了 README 词数、徽章数、是否含安装命令、是否触达截断上限、'
                 '是否缺失这几个计数字段，话题只保留数量。原因是最终样本只有 636 条，撑不起两百多维稀疏特征；'
                 '第三节课的消融也显示，去掉 README 五个字段后验证 F1 下降 0.084，说明计数字段已经承担了主要的文本信号。'
                 '影响是丢掉了语义细节，换来的是可解释性，而且这些字段能在手动录入表单里直接填写。')
    add_par(doc, '第二处是生态特征。开题报告计划用近 30 天下载量对数、发布版本数、首发时间；实际只保留 '
                 'npm、PyPI 两个命中标记。原因是生态匹配覆盖率只有 9.9%，九成以上样本缺失，下载量等数值字段'
                 '要么大面积空缺、要么只能靠填补，噪声大于信息。影响是软件能区分「有没有被生态采用」，'
                 '但区分不了「下载量高」和「刚刚上架」，对可疑热度的识别能力弱于开题时的设想。')
    add_par(doc, '第三处是数据划分。开题报告计划按创建年份做时间外推切分；实际改为按语言×标签分层的 '
                 '7∶1.5∶1.5 随机划分（训练 445、验证 95、测试 96），并用五轮重抽样检验波动。原因是筛掉创建不足一年的'
                 '样本后，按年份切分会让测试集集中在少数年份、样本量过小，单次结果方差太大；分层划分保证三部分'
                 '的语言与正类比例一致，重抽样则把验证 F1 约 ±0.05 的抽样误差量化出来，作为方案取舍的依据。'
                 '影响是结论只适用于快照时点这类已活跃的仓库，不能外推到未来新建仓库。')
    add_par(doc, '第四处是模型与工具形态。开题报告列了逻辑回归、随机森林、直方图梯度提升和文本拼接版四个模型；'
                 '实际比较了七个模型（加 K 近邻、决策树、支持向量机、高斯朴素贝叶斯）和多数类参照，'
                 '最终入选调参后的随机森林。工具形态从开题时的「查询工具、演示脚本」升级为完整的 Windows 桌面应用：'
                 '三种数据输入、四项可视化、阈值可调，并封装成带安装向导的安装程序，超出原定计划。'
                 '另外，开题报告提到的用 GH Archive 事件补月度星标增量、把任务升级为增长预测，没有实现，'
                 '原因是课程周期内该接口的请求量太大；其影响是模型看不到增长速度，对近期爆发的仓库系统性低估，'
                 '第三节课的 DeepSeek-V3 案例就是典型。')
    add_h2(doc, '1.4  入选模型与最终指标')
    add_par(doc, '入选模型为随机森林：500 棵树、不限制深度、叶节点最小 1 样本，18 个入模字段，判定阈值 0.5，'
                 '随机种子 42。确定方案后把训练集与验证集合并为 540 条重训，用从未参与选择的 96 条测试集评价一次，'
                 '结果见表 2。准确率 0.729，精确率 0.692，召回率 0.500，F1 0.581，ROC-AUC 0.754，PR-AUC 0.666。'
                 '召回 0.5 意味着两个真正的高热度仓库只能抓到一个，是模型最实际的短板；精确率 0.692 表示判为热门的'
                 '仓库里约七成确实进了同语言前 25%。模型的训练口径、用途与局限随模型保存在 model_card.json，'
                 '并内置在软件的「模型说明」页。')
    add_caption(doc, '表 2  入选模型在测试集（96 条）上的结果')
    add_table(doc, ['准确率', '精确率', '召回率', 'F1', 'ROC-AUC', 'PR-AUC', 'TP', 'FP', 'FN', 'TN'],
              [[f"{m['准确率']:.3f}", f"{m['精确率']:.3f}", f"{m['召回率']:.3f}", f"{m['F1']:.3f}",
                f"{m['ROC_AUC']:.3f}", f"{m['PR_AUC']:.3f}", str(m['TP']), str(m['FP']),
                str(m['FN']), str(m['TN'])]],
              [1.6, 1.6, 1.6, 1.4, 1.8, 1.7, 1.0, 1.0, 1.0, 1.0], ['c'] * 10)

    add_h1(doc, '二、用户手册')
    add_h2(doc, '2.1  运行环境与安装')
    add_par(doc, '软件运行于 Windows 10/11 64 位，不需要安装 Python 或其他依赖。双击「开源仓库热度预测-安装程序.exe」'
                 '打开中文安装向导：第一步选择安装位置，默认在当前用户目录下的 '
                 'AppData\\Local\\Programs\\RepoHotPredictor，可点「浏览」改到别的文件夹（图 1）；'
                 '第二步在附加任务页勾选是否创建桌面快捷方式（图 2）；确认后开始安装，完成页可直接启动程序（图 3）。'
                 '安装程序约 60 MB，安装后占磁盘约 217 MB。样例数据随安装一并封装，安装后的位置是'
                 '「安装目录\\samples\\样例数据.csv」；开始菜单里也有启动项和卸载项。')
    add_figure(doc, 'fig1_选择安装位置.png', '图 1  安装向导：选择安装位置', 12.0)
    add_figure(doc, 'fig2_附加任务.png', '图 2  安装向导：是否创建桌面快捷方式', 12.0)
    add_figure(doc, 'fig3_安装完成.png', '图 3  安装完成页', 12.0)
    add_h2(doc, '2.2  功能总览')
    add_par(doc, '主界面顶部是工具栏：导入 CSV、手动录入、GitHub 在线获取、开始预测、导出结果、清空，'
                 '以及判定阈值滑杆（0.1~0.9，默认 0.5）。下方三个页签：「数据与预测」用表格列出每条仓库的'
                 '语言、账号类型、年龄、体积、预测概率、判定与真实标签；「可视化」并排显示四张图；'
                 '「模型说明」内置模型卡。判定的含义在表格下方注明：热门 = 模型预计该仓库星标数可达同语言前 25%'
                 '（75 分位以上），预测概率是模型给出的可能性。四种可视化分别是预测概率分布直方图（横轴概率、'
                 '纵轴仓库数量，虚线为当前阈值）、预测类别分布饼图（含图例与占比）、随机森林特征重要性条形图'
                 '（前 12 项，横轴为不纯度下降占比）、实际标签与预测结果的混淆矩阵（导入含 label_hot 列的数据时显示，'
                 '含颜色条与数量标注）。四张图都由当前导入的数据或模型运行结果生成，换数据或调阈值即重算。')
    add_h2(doc, '2.3  完整案例：用样例数据跑一遍预测')
    add_par(doc, '样例文件共 16 条记录，取自项目数据集中的真实仓库，8 种语言各 2 条、正负类各 1 条，'
                 '含 label_hot 真实标签列，方便对照。操作步骤如下。')
    add_par(doc, '（1）启动程序，点「导入 CSV」，选择安装目录\\samples\\样例数据.csv。状态栏显示已导入 16 条记录。'
                 '若文件缺列或取值不合法（如语言不在 8 个目标语言内、0/1 字段填了别的值），会弹出明确提示，'
                 '指出缺哪些字段、哪一行不合法。')
    add_par(doc, '（2）点「开始预测」。表格给出每条仓库的概率与判定，例如 tensorflow/tensorflow 概率 0.890 判热门，'
                 'react/react 0.918 判热门，harttle/liquidjs 0.188 判非热门；16 条中热门与非热门各 8 条。'
                 '因为样例带真实标签，状态栏同时给出对照指标：准确率、精确率、召回率、F1 均为 1.000。'
                 '需要说明这 16 条是演示样例，全部判对不代表模型整体水平，整体水平以表 2 的测试集结果为准。'
                 '结果如图 4。')
    add_figure(doc, 'fig4_预测结果.png', '图 4  样例数据的预测结果与真实标签对照', 15.0)
    add_par(doc, '（3）切到「可视化」页查看四张图（图 5）：直方图里概率在 0.5 阈值两侧分开，饼图显示热门与非热门'
                 '各占 50%，重要性条形图排前的是仓库年龄（0.186）、体积对数（0.139）、README 词数（0.134）、'
                 '简介长度（0.123）与话题数量（0.111），混淆矩阵显示 16 条全部判对。')
    add_figure(doc, 'fig5_可视化.png', '图 5  可视化页的四张图', 15.0)
    add_par(doc, '（4）拖动阈值滑杆，例如调到 0.30，判定、饼图、直方图阈值线与混淆矩阵立即重算，'
                 '更多仓库被判为热门，状态栏的对照指标也随之变化；调回 0.50 恢复默认。'
                 '（5）点「导出结果」，把含概率与判定的表格存成 CSV（UTF-8 BOM 编码，Excel 可直接打开）。'
                 '点「清空」可移除全部记录重新开始。')
    add_h2(doc, '2.4  手动录入与 GitHub 在线获取')
    add_par(doc, '点「手动录入」打开表单（图 6）：填写仓库全名、主语言、账号类型和六个数值字段，'
                 '勾选 0/1 特征；勾「README 缺失」时词数留空即可。提交前逐项校验，不合法会指出具体字段。'
                 '确定后该记录加入表格，再点「开始预测」即可得到它的概率与判定。')
    add_figure(doc, 'fig6_手动录入.png', '图 6  手动录入表单', 12.0)
    add_par(doc, '点「GitHub 在线获取」，输入 owner/repo 形式的仓库全名（如 pallets/flask），点「抓取并加入」。'
                 '程序从 api.github.com 公开接口读取元数据、从 raw.githubusercontent.com 读取 README，'
                 '并按与采集脚本相同的口径派生 18 个入模字段（npm、PyPI 命中标记按语言分别查注册表），'
                 '无需登录。抓取成功后记录加入表格（图 7），与样例一起预测即可，图 10 给出加入在线记录后的界面。'
                 '未认证接口每小时限 60 次，超限或网络不通时弹出提示，稍后再试即可。')
    add_figure(doc, 'fig7_GitHub获取.png', '图 7  GitHub 在线获取成功', 9.5)
    add_h2(doc, '2.5  错误提示与模型说明')
    add_par(doc, '图 8 是一个错误示例：导入的 CSV 只有三列，程序弹出「数据校验未通过」，逐条列出缺少的字段，'
                 '并提示可参考安装目录 samples\\样例数据.csv 的列名与取值。读取失败、文件为空、语言或 0/1 取值'
                 '不合法等情况都有类似提示。「模型说明」页（图 9）写明模型结构、训练样本、测试集指标、用途、'
                 '局限与全部输入字段的口径，使用前建议先看这一页，避免把概率误读成星标数或跨语言比较。')
    add_figure(doc, 'fig8_错误提示.png', '图 8  缺少必要字段时的错误提示', 10.0)
    add_figure(doc, 'fig9_模型说明.png', '图 9  模型说明页', 15.0)
    add_figure(doc, 'fig10_在线记录与指标.png', '图 10  加入在线记录后的预测与对照指标', 15.0)

    add_h1(doc, '三、项目总结')
    add_h2(doc, '3.1  完成情况')
    add_par(doc, '四次课的任务全部完成。软件验收对照指南逐项落实：数据输入有导入 CSV、手动录入、GitHub 在线获取'
                 '三种，格式错误与缺字段都有明确提示；模型运行逐条给出概率与判定并注明含义；可视化有直方图、饼图、'
                 '重要性条形图、混淆矩阵四项，均带图例、单位或坐标说明；扩展功能见 3.4。打包先用 PyInstaller '
                 '以目录模式构建可执行程序（exe 加 _internal 运行库，不是单文件），确认能启动后，再用 Inno Setup '
                 '封装成安装程序：lzma2/ultra64 加固体压缩把 212 MB 的运行目录压到 59.9 MB，小于 100 MB 的要求；'
                 '向导为中文，含选择安装位置与创建桌面快捷方式两个功能；样例文件随安装封装并写明安装后位置。'
                 '打包的完整命令与步骤写在 04-软件交付 的 README 里。')
    add_h2(doc, '3.2  主要难点与解决效果')
    add_par(doc, '一是采集限流。GitHub 未认证接口连着请求几次就 403，改为串行、每次间隔 14 秒、遇 403 或 429 '
                 '退避 60 秒重试，README 改走 raw 域名不占 API 配额，才把 1144 条完整采下来；软件里的在线获取'
                 '沿用同一套退避逻辑，并把超限提示写清楚。二是校园网证书。本机直连接口时 SSL 校验失败，'
                 '改用 Windows 系统证书库（truststore）做校验后恢复正常，打包时一并带上。三是类别不平衡与标签模糊。'
                 '正类只占 37.7%，全判负类也有 0.621 的准确率，所以以正类 F1 和 PR-AUC 为主指标，'
                 '并用五轮重抽样把 ±0.05 的波动量化，避免凭单次验证下结论。四是打包体积与界面线程。'
                 'PyInstaller 默认会把无关包带进去，用 exclude-module 去掉 IPython、pytest 等再配合固体压缩，'
                 '安装程序降到 60 MB 以内；GitHub 抓取放在后台线程，用队列把结果交回界面线程，抓取期间界面不卡死。')
    add_h2(doc, '3.3  现有局限')
    add_par(doc, '模型层面：样本仅 636 条、8 种语言，Jupyter Notebook 只有 38 条，模型在该语言上基本无效；'
                 '75 分位切分让阈值两侧的仓库在特征上连续，这部分判定接近随机，构成 F1 的上限；'
                 '数据是单时点截面，看不到增长速度，对近期爆发的仓库系统性低估。软件层面：在线获取走未认证公开接口，'
                 '每小时限 60 次，只适合少量查询；只支持 Windows；手动录入依赖使用者按口径填字段，填错口径会影响结果，'
                 '模型说明页给出了每个字段的统计方式供对照。')
    add_h2(doc, '3.4  扩展功能与用途')
    add_par(doc, '基础功能之外实现了四项扩展，见表 3。阈值滑杆让使用者按自己的风险偏好调整查准与查全的取舍；'
                 '对照指标让带标签的数据导入后立刻看到模型在这批数据上的表现；导出结果便于留存和分享预测清单；'
                 '模型说明页把训练口径与局限交给使用者，减少误用。')
    add_caption(doc, '表 3  扩展功能与实际用途')
    add_table(doc, ['扩展功能', '实现方式', '实际用途'],
              [['判定阈值可调', '0.1~0.9 滑杆，判定、图表与指标实时重算', '按风险偏好取舍查准与查全'],
               ['对照真实标签', '含 label_hot 时状态栏显示准确率、精确率、召回率、F1', '导入带标签数据即时核对模型表现'],
               ['导出预测结果', '一键导出含概率与判定的 CSV（UTF-8 BOM）', '留存与分享预测清单，Excel 直接打开'],
               ['模型说明页', '内置模型卡：训练口径、测试指标、用途、局限、字段说明', '使用前了解边界，避免误读概率']],
              [3.0, 7.0, 5.4], ['l', 'l', 'l'])

    doc.core_properties.author = '梁钦胜'
    doc.core_properties.last_modified_by = '梁钦胜'
    doc.core_properties.title = '开源仓库热度预测项目报告'
    doc.core_properties.comments = ''
    doc.save(OUT)
    print('已生成', OUT)


if __name__ == '__main__':
    main()

# 第四次课：软件交付

本目录把第三次课确定的入选模型封装成 Windows 桌面应用「开源仓库热度预测系统」，并完成从源代码到安装程序的打包。最终项目报告见仓库根目录 `项目报告.docx`。

## 功能

- **数据获取与导入（三种方式）**
  - 导入本地 CSV：列名与取值口径同第三次课数据集（可参考 `代码/samples/样例数据.csv`）；文件为空、缺列、语言不在 8 个目标语言内、0/1 字段取值非法等情况都会弹出明确提示；
  - 手动录入：表单填写单条仓库信息，勾选 0/1 特征，提交前逐项校验；
  - GitHub 在线获取：输入 `owner/repo`，从 `api.github.com` 公开接口读取元数据、从 `raw.githubusercontent.com` 读取 README，并按第一次课采集脚本的同口径派生 18 个入模字段（npm / PyPI 命中标记按语言分别查注册表）。
- **模型运行与结果展示**：加载 `rf_hot_model.joblib`（随机森林 500 棵，含预处理流水线），逐条给出「预测为热门的概率」与判定，界面注明含义：热门 = 预计星标数可达同语言前 25%（75 分位以上），阈值默认 0.5。
- **数据可视化（四项，均由当前数据或模型运行结果生成）**：预测概率分布直方图（横轴概率、纵轴仓库数量，标出阈值线）、预测类别分布饼图（含图例与占比）、随机森林特征重要性条形图（前 12 项，横轴为不纯度下降占比）、实际标签与预测结果混淆矩阵（导入含 `label_hot` 列的数据时显示，含颜色条与数量标注）。
- **扩展功能**
  1. 判定阈值可调（0.1~0.9 滑杆），调整后判定、图表与对照指标实时重算；
  2. 导入数据含真实标签时自动计算准确率、精确率、召回率、F1 并显示在状态栏；
  3. 预测结果一键导出 CSV（含概率与判定，UTF-8 BOM 编码，Excel 可直接打开）；
  4. 「模型说明」页内置模型卡：训练口径、测试集指标、用途、局限与全部输入字段说明。

## 目录

```
04-软件交付/
├── README.md                 本文件（含打包说明）
├── 代码/
│   ├── app.py                主程序（tkinter 界面）
│   ├── predictor.py          字段口径、校验、模型加载与预测
│   ├── github_fetch.py       GitHub / npm / PyPI 在线抓取
│   ├── charts.py             四张图表（matplotlib）
│   ├── models/               入选模型与模型卡（与 03-建模实验 一致）
│   ├── samples/样例数据.csv   16 条样例（8 语言 × 正负类各 1）
│   ├── app.ico               应用图标
│   ├── build.bat             PyInstaller 构建脚本
│   ├── installer.iss         Inno Setup 安装程序脚本
│   └── ChineseSimplified.isl 安装向导简体中文语言文件
├── figures/                  用户手册用界面与向导图（10 张）
└── 开源仓库热度预测-安装程序.exe   交付的安装程序（随提交压缩包提供，不入库）
```

## 从源代码运行

```bash
pip install -r ../../requirements.txt
cd 04-软件交付/代码
python app.py
```

## 打包说明（源代码 → 可执行程序 → 安装程序）

环境：Windows 10/11 x64，Python 3.12（64 位），PyInstaller 6.x，Inno Setup 6.7。

**第 1 步：安装打包依赖**

```bash
pip install numpy pandas scikit-learn matplotlib joblib requests pillow pyinstaller truststore
```

**第 2 步：用 PyInstaller 构建可执行程序（目录模式，不是单文件）**

在 `04-软件交付/代码` 目录下执行 `build.bat`，等价命令：

```bash
pyinstaller --noconfirm --clean --windowed --name RepoHotPredictor ^
  --icon app.ico ^
  --add-data "models;models" ^
  --add-data "samples;samples" ^
  --add-data "app.ico;." ^
  --exclude-module IPython --exclude-module pytest --exclude-module setuptools ^
  --exclude-module pip --exclude-module notebook --exclude-module sphinx ^
  app.py
```

- `--windowed`：图形界面程序，不弹出控制台；
- 不加 `--onefile`：产物为 `dist\RepoHotPredictor\` 目录（exe + `_internal` 运行库），满足「不能打包成单文件」的要求；
- `--add-data` 把模型、样例与图标带进产物；`--exclude-module` 去掉与运行无关的包以压缩体积。

构建后双击 `dist\RepoHotPredictor\RepoHotPredictor.exe` 确认可启动。

**第 3 步：用 Inno Setup 封装安装程序**

安装 Inno Setup 6（`winget install JRSoftware.InnoSetup`），在同一目录执行：

```bash
iscc installer.iss
```

（`iscc` 默认位于 `C:\Program Files (x86)\Inno Setup 6\ISCC.exe`，未加入 PATH 时用全路径调用。）

脚本要点：`Compression=lzma2/ultra64` + `SolidCompression=yes` 压缩体积；安装向导使用中文界面，包含**选择安装位置**页与**附加任务页的「创建桌面快捷方式」勾选项**；同时把 `samples\样例数据.csv` 安装到 `{app}\samples\`，安装后样例文件位于 **安装目录\samples\样例数据.csv**（默认安装位置为 `%LOCALAPPDATA%\Programs\RepoHotPredictor`，可在向导中更改）。

产物为 `installer_output\开源仓库热度预测-安装程序.exe`，实测 59.9 MB，小于 100 MB（构建出的运行目录约 212 MB，经 lzma2/ultra64 固体压缩后降到约 60 MB）。双击打开安装向导，安装完成后可从桌面快捷方式或开始菜单启动。

## 已知限制

- GitHub 在线获取走未认证公开接口，每小时限 60 次；网络不通或仓库不存在时给出明确提示。HTTPS 校验使用 Windows 系统证书库（truststore），校园网等带证书代理的环境下也能正常访问。
- 模型与训练口径见「模型说明」页：样本 636 条、8 种语言，Jupyter Notebook 样本极少，判定在 75 分位阈值附近本身模糊，结果仅供立项与早期推广参考。

## 运行环境与常见问题

- **安装版不依赖 Python 环境**：运行时与全部第三方库已随 `_internal` 打包，目标机器只需 Windows 10/11 64 位；安装为 per-user，不需要管理员权限。机器上没装 Python、或 Python 版本不对，都不影响安装版运行。
- **源码路线的版本要求**：Python 3.10~3.12（64 位，官方安装包自带 tkinter），`pip install -r requirements.txt` 后 `python app.py`。Python 过旧（如 3.7/3.8）会装不上依赖或报语法错，请升级 Python 或改用安装版。
- **安全软件拦截**：若安装或启动时报解压/写入被拒绝（Permission denied 一类），把安装目录与安装程序加入火绒、360 等安全软件的信任区，或改用源码路线运行。
- **32 位系统或非 Windows**：安装程序与 exe 仅支持 x64 Windows；源码本身跨平台，macOS/Linux 装好 Python 3.10+ 与依赖（含 tkinter）后同样可以 `python app.py`。
- 演示机器若两条路线都受限，可对照根目录 `项目报告.docx` 用户手册一章的 10 张界面与向导图，功能、样例与测试指标均有书面记录。

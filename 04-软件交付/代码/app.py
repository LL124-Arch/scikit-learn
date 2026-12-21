import csv
import json
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

import pandas as pd
import os

# 个别机器上存在失效的字体目录，matplotlib 首次建字体缓存会因此报错，这里临时容错
_listdir = os.listdir


def _safe_listdir(path):
    try:
        return _listdir(path)
    except OSError:
        return []


os.listdir = _safe_listdir
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

import charts
import predictor
from github_fetch import fetch_repo
os.listdir = _listdir

TITLE = "开源仓库热度预测系统"
THRESHOLD_DEFAULT = 0.5


def samples_dir():
    exe_dir = Path(predictor.base_dir())
    for cand in (exe_dir / "samples", exe_dir.parent / "samples"):
        if cand.exists():
            return cand
    return exe_dir


class ManualDialog(tk.Toplevel):
    def __init__(self, master, on_ok):
        super().__init__(master)
        self.title("手动录入仓库信息")
        self.resizable(False, False)
        self.on_ok = on_ok
        self.vars = {}
        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="仓库全名").grid(row=0, column=0, sticky="e", pady=2)
        self.vars["full_name"] = tk.StringVar()
        ttk.Entry(body, textvariable=self.vars["full_name"], width=28).grid(row=0, column=1, sticky="w", pady=2)
        ttk.Label(body, text="主语言").grid(row=0, column=2, sticky="e", padx=(16, 4))
        self.vars["language"] = tk.StringVar(value=predictor.LANGS[0])
        ttk.Combobox(body, textvariable=self.vars["language"], values=predictor.LANGS,
                     state="readonly", width=16).grid(row=0, column=3, sticky="w")
        ttk.Label(body, text="账号类型").grid(row=1, column=0, sticky="e", pady=2)
        self.vars["owner_type"] = tk.StringVar(value="Organization")
        ttk.Combobox(body, textvariable=self.vars["owner_type"], values=predictor.OWNER_TYPES,
                     state="readonly", width=16).grid(row=1, column=1, sticky="w")

        num_fields = [("age_days", "创建至今天数"), ("size_kb", "仓库体积（KB）"),
                      ("topics_count", "话题数量"), ("desc_len", "简介字符数"),
                      ("readme_words", "README 词数"), ("readme_has_badge", "README 徽章数")]
        for i, (key, label) in enumerate(num_fields, start=2):
            ttk.Label(body, text=label).grid(row=i, column=0, sticky="e", pady=2)
            self.vars[key] = tk.StringVar(value="0")
            ttk.Entry(body, textvariable=self.vars[key], width=12).grid(row=i, column=1, sticky="w")

        bin_frame = ttk.LabelFrame(body, text="0/1 特征（勾选为 1）", padding=8)
        bin_frame.grid(row=2, column=2, rowspan=6, columnspan=2, sticky="n", padx=(16, 0))
        bin_labels = [("has_license", "有许可证"), ("has_wiki", "开启 Wiki"),
                      ("has_pages", "部署 Pages"), ("has_discussions", "开启 Discussions"),
                      ("readme_has_install", "README 含安装命令"), ("readme_truncated", "README 达截断上限"),
                      ("readme_missing", "README 缺失"), ("description_missing", "缺少简介"),
                      ("has_npm", "npm 命中"), ("has_pypi", "PyPI 命中")]
        for i, (key, label) in enumerate(bin_labels):
            self.vars[key] = tk.StringVar(value="0")
            ttk.Checkbutton(bin_frame, text=label, variable=self.vars[key],
                            onvalue="1", offvalue="0").grid(row=i // 2, column=i % 2, sticky="w", padx=4)

        btns = ttk.Frame(body)
        btns.grid(row=9, column=0, columnspan=4, pady=(12, 0))
        ttk.Button(btns, text="确定", command=self._ok).pack(side="left", padx=6)
        ttk.Button(btns, text="取消", command=self.destroy).pack(side="left", padx=6)
        self.grab_set()

    def _ok(self):
        row = {k: v.get().strip() for k, v in self.vars.items()}
        if row.get("readme_missing") == "1":
            row["readme_words"] = ""
        good, errors = predictor.validate_rows([row])
        if errors:
            messagebox.showerror("录入信息有误", "\n".join(errors), parent=self)
            return
        self.on_ok(good[0])
        self.destroy()


class GithubDialog(tk.Toplevel):
    def __init__(self, master, on_ok):
        super().__init__(master)
        self.title("GitHub 在线获取")
        self.resizable(False, False)
        self.on_ok = on_ok
        self.q = queue.Queue()
        body = ttk.Frame(self, padding=14)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="仓库全名（owner/repo）：").pack(anchor="w")
        self.name_var = tk.StringVar(value="pallets/flask")
        ttk.Entry(body, textvariable=self.name_var, width=36).pack(anchor="w", pady=4)
        ttk.Label(body, text="数据来源：api.github.com 公开接口与 raw.githubusercontent.com，\n"
                             "无需登录；未认证访问每小时限 60 次。", foreground="#555").pack(anchor="w", pady=4)
        self.status = ttk.Label(body, text="")
        self.status.pack(anchor="w", pady=4)
        btns = ttk.Frame(body)
        btns.pack(pady=(8, 0))
        self.fetch_btn = ttk.Button(btns, text="抓取并加入", command=self._start)
        self.fetch_btn.pack(side="left", padx=6)
        ttk.Button(btns, text="关闭", command=self.destroy).pack(side="left", padx=6)
        self.grab_set()
        self.after(200, self._poll)

    def _start(self):
        name = self.name_var.get().strip()
        self.fetch_btn.config(state="disabled")
        self.status.config(text=f"正在抓取 {name} …")

        def work():
            try:
                row = fetch_repo(name)
                self.q.put(("ok", row))
            except Exception as e:
                self.q.put(("err", str(e)))

        threading.Thread(target=work, daemon=True).start()

    def _poll(self):
        try:
            kind, payload = self.q.get_nowait()
        except queue.Empty:
            if self.winfo_exists():
                self.after(200, self._poll)
            return
        self.fetch_btn.config(state="normal")
        if kind == "err":
            self.status.config(text="")
            messagebox.showerror("抓取失败", payload, parent=self)
            self.after(200, self._poll)
            return
        good, errors = predictor.validate_rows([payload])
        if errors:
            self.status.config(text="")
            messagebox.showerror("数据不满足建模条件", "\n".join(errors), parent=self)
            self.after(200, self._poll)
            return
        self.status.config(text=f"已抓取 {payload['full_name']}")
        self.on_ok(good[0])


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(TITLE)
        self.geometry("1200x780")
        self.minsize(1000, 640)
        icon = predictor.base_dir() / "app.ico"
        if icon.exists():
            self.iconbitmap(str(icon))
        try:
            self.pipe = predictor.load_model()
        except Exception as e:
            messagebox.showerror("模型加载失败", str(e))
            raise
        self.card = json.loads(predictor.card_path().read_text(encoding="utf-8"))
        self.rows = []
        self.result = None
        self.threshold = tk.DoubleVar(value=THRESHOLD_DEFAULT)
        self._build_ui()
        self._refresh_tree()

    # ---------- 界面 ----------
    def _build_ui(self):
        bar = ttk.Frame(self, padding=(10, 8))
        bar.pack(fill="x")
        for text, cmd in [("导入 CSV", self.import_csv), ("手动录入", self.manual_entry),
                          ("GitHub 在线获取", self.github_entry), ("开始预测", self.run_predict),
                          ("导出结果", self.export_result), ("清空", self.clear_all)]:
            ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=3)
        ttk.Label(bar, text="判定阈值").pack(side="left", padx=(18, 2))
        scale = ttk.Scale(bar, from_=0.1, to=0.9, variable=self.threshold, length=140,
                          command=self._on_threshold)
        scale.pack(side="left")
        self.thr_label = ttk.Label(bar, text=f"{self.threshold.get():.2f}")
        self.thr_label.pack(side="left", padx=4)

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        tab1 = ttk.Frame(self.nb)
        self.nb.add(tab1, text="数据与预测")
        cols = ("full_name", "language", "owner_type", "age_days", "size_kb", "prob", "judge", "label")
        heads = ("仓库", "主语言", "账号类型", "年龄（天）", "体积（KB）", "预测概率", "判定", "真实标签")
        widths = (260, 120, 100, 90, 100, 90, 80, 80)
        self.tree = ttk.Treeview(tab1, columns=cols, show="headings", height=18)
        for c, h, w in zip(cols, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center" if c not in ("full_name",) else "w")
        vs = ttk.Scrollbar(tab1, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        vs.pack(side="left", fill="y", pady=6)
        note = ttk.Label(tab1, text="判定含义：热门 = 模型预计该仓库星标数可达同语言前 25%（75 分位以上）；"
                                    "预测概率为模型给出的可能性，阈值默认 0.5。",
                         foreground="#555", wraplength=1100)
        note.pack(side="bottom", fill="x", padx=8, pady=(0, 6))

        tab2 = ttk.Frame(self.nb)
        self.nb.add(tab2, text="可视化")
        self.figs, self.canvases = [], []
        grid = ttk.Frame(tab2)
        grid.pack(fill="both", expand=True)
        for i in range(4):
            fig = Figure(figsize=(5.4, 3.4), dpi=100)
            canvas = FigureCanvasTkAgg(fig, master=grid)
            canvas.get_tk_widget().grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)
            self.figs.append(fig)
            self.canvases.append(canvas)
        grid.rowconfigure((0, 1), weight=1)
        grid.columnconfigure((0, 1), weight=1)
        self._placeholder_charts()

        tab3 = ttk.Frame(self.nb)
        self.nb.add(tab3, text="模型说明")
        txt = tk.Text(tab3, wrap="word", font=("Microsoft YaHei", 10), padx=14, pady=10)
        txt.pack(fill="both", expand=True)
        txt.insert("end", self._card_text())
        txt.config(state="disabled")

        self.status = ttk.Label(self, text="就绪：请导入 CSV、手动录入或从 GitHub 在线获取数据。",
                                relief="sunken", anchor="w", padding=(8, 4))
        self.status.pack(fill="x", side="bottom")

    def _card_text(self):
        c = self.card
        m = c["测试集指标"]
        lines = [
            f"模型：{c['模型']}",
            f"训练样本：{c['训练样本']} 条（{c['训练集划分']}）",
            f"输出：{c['输出']}",
            "",
            "测试集表现（96 条预留样本，只评价一次）：",
            f"  准确率 {m['准确率']:.3f}    精确率 {m['精确率']:.3f}    召回率 {m['召回率']:.3f}    F1 {m['F1']:.3f}",
            f"  ROC-AUC {m['ROC_AUC']:.3f}    PR-AUC {m['PR_AUC']:.3f}",
            "",
            f"用途：{c['用途']}",
            f"局限：{c['局限']}",
            "",
            "输入字段说明：",
        ]
        for k, v in predictor.FIELD_HELP.items():
            lines.append(f"  {k:<22}{v}")
        lines += ["", "数据口径与第三次课建模数据一致：README 词数按空白分词统计，徽章数按「![」标记计数，",
                  "体积取 log(1+KB) 后入模；语言与账号类型做独热编码。"]
        return "\n".join(lines)

    def _placeholder_charts(self):
        msgs = ["导入数据并完成预测后，显示预测概率分布", "导入数据并完成预测后，显示预测类别分布",
                "点击「开始预测」后，显示特征重要性", "导入含 label_hot 列的数据后，显示实际与预测对比"]
        for fig, msg, canvas in zip(self.figs, msgs, self.canvases):
            fig.clear()
            fig.text(0.5, 0.5, msg, ha="center", va="center", fontsize=11, color="#888")
            canvas.draw()

    # ---------- 数据输入 ----------
    def import_csv(self):
        path = filedialog.askopenfilename(
            title="选择数据文件", initialdir=str(samples_dir()),
            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")])
        if path:
            self.import_csv_path(path)

    def import_csv_path(self, path):
        try:
            with open(path, encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None:
                    raise ValueError("文件为空或不是 CSV 格式")
                rows = list(reader)
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            messagebox.showerror("读取失败", f"无法读取文件：{e}")
            return
        if not rows:
            messagebox.showerror("读取失败", "文件中没有数据行。")
            return
        good, errors = predictor.validate_rows(rows)
        if errors:
            shown = "\n".join(errors[:8])
            more = f"\n……共 {len(errors)} 处问题" if len(errors) > 8 else ""
            messagebox.showerror("数据校验未通过",
                                 f"文件缺少必要信息或取值不合法：\n{shown}{more}\n\n"
                                 "可参考安装目录 samples\\样例数据.csv 的列名与取值。")
            return
        self.rows = good
        self.result = None
        self._refresh_tree()
        self._placeholder_charts()
        self.status.config(text=f"已导入 {len(good)} 条记录（{Path(path).name}），点击「开始预测」运行模型。")

    def manual_entry(self):
        ManualDialog(self, self._add_row)

    def github_entry(self):
        GithubDialog(self, self._add_row)

    def _add_row(self, row):
        self.rows.append(row)
        self.result = None
        self._refresh_tree()
        self.status.config(text=f"已加入 {row.get('full_name', '新记录')}，当前共 {len(self.rows)} 条。")

    def clear_all(self):
        self.rows, self.result = [], None
        self._refresh_tree()
        self._placeholder_charts()
        self.status.config(text="已清空。")

    # ---------- 预测与展示 ----------
    def run_predict(self):
        if not self.rows:
            messagebox.showwarning("没有数据", "请先导入 CSV、手动录入或从 GitHub 获取数据。")
            return
        good, errors = predictor.validate_rows(self.rows)
        if errors:
            messagebox.showerror("数据校验未通过", "\n".join(errors[:8]))
            return
        df = predictor.to_frame(good)
        self.result = predictor.predict(self.pipe, df, self.threshold.get())
        self._refresh_tree()
        self._refresh_charts()
        n_hot = int((self.result["判定"] == "热门").sum())
        msg = (f"预测完成：{len(self.result)} 条，热门 {n_hot} 条，非热门 {len(self.result) - n_hot} 条"
               f"（阈值 {self.threshold.get():.2f}）。")
        if "label_hot" in self.result.columns:
            y = pd.to_numeric(self.result["label_hot"], errors="coerce")
            mask = y.notna()
            if mask.any():
                yt = y[mask].astype(int)
                yp = (self.result.loc[mask, "预测概率"] >= self.threshold.get()).astype(int)
                msg += (f"  对照真实标签：准确率 {accuracy_score(yt, yp):.3f}，"
                        f"精确率 {precision_score(yt, yp, zero_division=0):.3f}，"
                        f"召回率 {recall_score(yt, yp, zero_division=0):.3f}，"
                        f"F1 {f1_score(yt, yp, zero_division=0):.3f}。")
        self.status.config(text=msg)

    def _on_threshold(self, _=None):
        self.thr_label.config(text=f"{self.threshold.get():.2f}")
        if self.result is not None:
            self.result["判定"] = self.result["预测概率"].apply(
                lambda p: "热门" if p >= self.threshold.get() else "非热门")
            self._refresh_tree()
            self._refresh_charts()

    def _refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        if self.result is not None:
            for _, r in self.result.iterrows():
                label = r.get("label_hot", "")
                label = "" if pd.isna(label) else ("热门" if int(label) == 1 else "非热门")
                self.tree.insert("", "end", values=(
                    r.get("full_name", ""), r["language"], r["owner_type"],
                    int(r["age_days"]), int(r["size_kb"]),
                    f"{r['预测概率']:.3f}", r["判定"], label))
        else:
            for r in self.rows:
                label = r.get("label_hot", "")
                label = "" if str(label) == "" else ("热门" if int(float(label)) == 1 else "非热门")
                self.tree.insert("", "end", values=(
                    r.get("full_name", ""), r["language"], r["owner_type"],
                    r["age_days"], r["size_kb"], "—", "—", label))

    def _refresh_charts(self):
        if self.result is None:
            return
        probs = self.result["预测概率"].tolist()
        charts.prob_hist(self.figs[0], probs, self.threshold.get())
        charts.class_pie(self.figs[1], self.result["判定"].tolist())
        charts.importance_bar(self.figs[2], predictor.feature_importance(self.pipe))
        if "label_hot" in self.result.columns:
            y = pd.to_numeric(self.result["label_hot"], errors="coerce")
            mask = y.notna()
            if mask.any():
                yt = y[mask].astype(int).tolist()
                yp = (self.result.loc[mask, "预测概率"] >= self.threshold.get()).astype(int).tolist()
                charts.confusion(self.figs[3], yt, yp)
            else:
                self.figs[3].clear()
                self.figs[3].text(0.5, 0.5, "label_hot 列无有效取值", ha="center", va="center", color="#888")
        else:
            self.figs[3].clear()
            self.figs[3].text(0.5, 0.5, "导入含 label_hot 列的数据后，显示实际与预测对比",
                              ha="center", va="center", color="#888")
        for c in self.canvases:
            c.draw()

    def export_result(self):
        if self.result is None:
            messagebox.showwarning("没有结果", "请先点击「开始预测」。")
            return
        path = filedialog.asksaveasfilename(
            title="导出预测结果", defaultextension=".csv",
            initialfile="预测结果.csv", filetypes=[("CSV 文件", "*.csv")])
        if not path:
            return
        try:
            self.result.to_csv(path, index=False, encoding="utf-8-sig")
        except OSError as e:
            messagebox.showerror("导出失败", str(e))
            return
        self.status.config(text=f"结果已导出：{path}")


if __name__ == "__main__":
    App().mainloop()

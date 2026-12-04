#!/usr/bin/env python3
# Build the TotalSegmentator Kaggle demo notebook (job 434). Original code.
import json, sys, os

CASE_ID = sys.argv[1] if len(sys.argv) > 1 else "s0011"
ZENODO_URL = "https://zenodo.org/records/10047263/files/Totalsegmentator_dataset_small_v201.zip"

def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text}

def code(text):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": text}

cells = []

cells.append(md(f"""# TotalSegmentator 演示：一张 CT 自动分出器官、算体积、标椎体编号

**怎么跑（Kaggle）**：把这本笔记本拷到自己的 Kaggle（Code → New Notebook → Import Notebook），
在右边 Settings 里把 **Accelerator 选成 GPU T4 x2**（用单卡就够）、**Internet 打开**，
然后点 **Run All**。跑完往下拉就能看四样结果：彩色 3D 图、彩色叠加图、器官体积表、椎体自动编号图。

**先说清三件事**：
1. **默认跑公开示例病例**，不用你准备任何数据。示例是 TotalSegmentator 官方数据集小版 v2.0.1 里的 **{CASE_ID}** 号病例：
   61 岁男性、全身多发伤 CT（西门子 Somatom Force），从头顶扫到盆腔，肝完整、全脊柱 C1 到 L5 一节不少
   （下载：{ZENODO_URL} ，数据集许可 CC BY 4.0；文件已按 1.5mm 重采样）。
2. **这是科研演示工具，不是医疗器械**，结果不能写进正式报告。主任务 `total` 和肝分段 `liver_segments` 都是
   Apache-2.0 开放许可（官方 README 子任务表核实过）；冠脉 `coronary_arteries`、心腔高清 `heartchambers_highres`
   这类才需要单独许可，本笔记本**不默认开、也不带它们的运行代码**。
3. **换自己的病例**：先在医院电脑上**脱敏**（去掉姓名、住院号、生日），把一个病人的 DICOM 文件夹压成 zip，
   在 Kaggle 右边 Add Data → Upload 传上来，改下面配置格里的两个变量，再 Run All。
"""))

cells.append(md("""## 配置格：换自己的病例只改这里

- `MODE = "example"` 用公开示例；改成 `"mine"` 用你上传的病例 zip。
- `MY_ZIP` 改成你 zip 在 Kaggle 里的路径（上传的数据一般在 `/kaggle/input/你的数据集名/病例.zip`，
  在右边点数据集文件能看到完整路径）。
- `LIVER_SEGMENTS` 是肝分段开关：已核实它是 Apache-2.0 开放、不需要单独许可，默认关只是为了省时间；
  想看肝按 Couinaud 分 8 段就改成 `True` 再跑。
"""))

cells.append(code(f'''# ===== 配置格 =====
MODE = "example"            # "example" = 公开示例CT；"mine" = 我上传的病例zip
MY_ZIP = "/kaggle/input/my-case/case.zip"   # MODE="mine" 时改成你的zip真实路径
LIVER_SEGMENTS = False      # 肝分段(Apache-2.0开放,无需许可)；默认关=省时间，想看改True

EXAMPLE_CASE = "{CASE_ID}"
EXAMPLE_URL = "{ZENODO_URL}"

import os
WORK = "/kaggle/working" if os.path.isdir("/kaggle/working") else os.getcwd()
OUT = os.path.join(WORK, "totalseg_output")
FIG = os.path.join(OUT, "figures")
os.makedirs(FIG, exist_ok=True)
print("模式:", MODE, "| 输出目录:", OUT)
'''))

cells.append(md("## 装软件、看显卡\n有显卡几分钟跑完；没显卡会自动用快速模式在 CPU 上跑，能出图但慢得多。Kaggle 记得在 Settings 里开 GPU。"))
cells.append(code('''import subprocess, sys
try:
    import totalsegmentator  # noqa
    print("TotalSegmentator 已装好")
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                    "TotalSegmentator", "scikit-image", "pandas"], check=True)
    print("安装完成")
print(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout or "没有显卡")
import torch
HAS_GPU = torch.cuda.is_available()
print("用显卡:", HAS_GPU, torch.cuda.get_device_name(0) if HAS_GPU else "")
'''))

cells.append(md("## 拿到片子\n示例模式：下载官方数据集小版的 zip（约 3.2GB，Kaggle 网速快，约几分钟），只解出选定病例的 ct.nii.gz。"))
cells.append(code('''import os, zipfile, glob, subprocess

DATA = os.path.join(WORK, "data"); os.makedirs(DATA, exist_ok=True)
input_path = None

if MODE == "example":
    ct_path = os.path.join(DATA, EXAMPLE_CASE + "_ct.nii.gz")
    if not os.path.exists(ct_path):
        zpath = os.path.join(DATA, "ts_small.zip")
        if not os.path.exists(zpath):
            print("正在下载示例数据集（约3.2GB）……")
            subprocess.run(["curl", "-sL", "-o", zpath, EXAMPLE_URL], check=True)
        with zipfile.ZipFile(zpath) as z:
            name = [n for n in z.namelist()
                    if n.rstrip("/").endswith(EXAMPLE_CASE + "/ct.nii.gz")][0]
            with z.open(name) as src, open(ct_path, "wb") as dst:
                dst.write(src.read())
        os.remove(zpath)
    input_path = ct_path
else:
    assert os.path.exists(MY_ZIP), "找不到你的zip，请检查 MY_ZIP 路径：" + MY_ZIP
    exdir = os.path.join(DATA, "mycase"); os.makedirs(exdir, exist_ok=True)
    with zipfile.ZipFile(MY_ZIP) as z:
        z.extractall(exdir)
    nii = sorted(glob.glob(os.path.join(exdir, "**", "*.nii.gz"), recursive=True))
    if nii:
        input_path = nii[0]
    else:
        # 找第一个装着 DICOM 切片的文件夹，TotalSegmentator 能直接吃文件夹
        for root, _, files in os.walk(exdir):
            if any(f.lower().endswith((".dcm", ".ima")) or "." not in f for f in files):
                input_path = root; break
    print("请确认这份片子已在院内脱敏！")

print("输入:", input_path)
'''))

cells.append(md("## 开始分割（最久的一步）\n跑主任务 `total`（117 类）。先按标准分辨率跑，万一显存不够自动改快速模式重试。"))
cells.append(code('''import subprocess, os, time

SEG = os.path.join(OUT, "seg_total")

def run_seg(fast):
    cmd = ["TotalSegmentator", "-i", str(input_path), "-o", SEG,
           "-ta", "total", "--statistics",
           "--device", "gpu" if HAS_GPU else "cpu"]
    if fast or not HAS_GPU:
        cmd.append("--fast")
    print("执行:", " ".join(cmd))
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout[-1500:]); print(r.stderr[-800:])
    print(f"用时 {(time.time()-t0)/60:.1f} 分钟")
    return r.returncode == 0 and os.path.exists(os.path.join(SEG, "liver.nii.gz"))

if os.path.exists(os.path.join(SEG, "liver.nii.gz")):
    print("已有分割结果，跳过")
else:
    if not run_seg(fast=False):
        print("标准模式没跑成，改快速模式重试……")
        assert run_seg(fast=True), "快速模式也失败了，看上面的报错"
print("分割文件数:", len([f for f in os.listdir(SEG) if f.endswith(".nii.gz")]))
'''))

cells.append(md("## 体积表\n每个主要器官多少毫升，算好存成 csv，Kaggle 右边 Output 里能下载带走。"))
cells.append(code('''import os, glob
import numpy as np, nibabel as nib, pandas as pd

CN = {"liver":"肝脏","spleen":"脾脏","kidney_left":"左肾","kidney_right":"右肾",
 "lung_left":"左肺","lung_right":"右肺","heart":"心脏","aorta":"主动脉",
 "pancreas":"胰腺","gallbladder":"胆囊","stomach":"胃","colon":"结肠",
 "urinary_bladder":"膀胱","prostate":"前列腺","sacrum":"骶骨","trachea":"气管",
 "esophagus":"食管","small_bowel":"小肠","duodenum":"十二指肠",
 "inferior_vena_cava":"下腔静脉","portal_vein_and_splenic_vein":"门静脉",
 "adrenal_gland_left":"左肾上腺","adrenal_gland_right":"右肾上腺"}

rows = []
for p in sorted(glob.glob(os.path.join(SEG, "*.nii.gz"))):
    name = os.path.basename(p)[:-7]
    img = nib.load(p)
    vox = float((img.get_fdata() > 0).sum())
    if vox == 0:
        continue
    ml = vox * float(np.prod(img.header.get_zooms())) / 1000.0
    rows.append({"结构": name, "中文": CN.get(name, ""), "体积_mL": round(ml, 1)})
vol = pd.DataFrame(rows).sort_values("体积_mL", ascending=False).reset_index(drop=True)
vol.to_csv(os.path.join(OUT, "volumes.csv"), index=False, encoding="utf-8-sig")
print("共", len(vol), "个结构有体积")
vol.head(25)
'''))

cells.append(md("## 彩色叠加图\n原片上把器官涂成彩色：肝脏层面、椎体层面各一张轴位，再加冠状、矢状各一张。"))
cells.append(code('''import os, glob
import numpy as np, nibabel as nib
import matplotlib
matplotlib.rcParams["font.family"] = "DejaVu Sans"
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from IPython.display import Image as DImg, display

masks = {}
for p in sorted(glob.glob(os.path.join(SEG, "*.nii.gz"))):
    n = os.path.basename(p)[:-7]
    if n == "statistics":
        continue
    masks[n] = nib.load(p).get_fdata() > 0

ct_img = nib.load(input_path) if str(input_path).endswith((".nii", ".nii.gz")) else None
assert ct_img is not None, "自己的病例是DICOM文件夹时，先在院内转成nii.gz再看叠加图"
ct = ct_img.get_fdata()
label = np.zeros(ct.shape, dtype=np.int32)
names = []
for i, (n, m) in enumerate(masks.items(), start=1):
    label[m] = i; names.append(n)
cmap = ListedColormap(plt.cm.tab20(np.linspace(0, 1, 20))[np.arange(max(len(names),1)) % 20])

def centre(name):
    m = masks.get(name)
    return None if m is None or m.sum() == 0 else np.array(np.where(m)).mean(axis=1)

def show(slice2d, lab2d, title, fname):
    plt.figure(figsize=(7, 7))
    plt.imshow(np.rot90(np.clip(slice2d, -150, 250)), cmap="gray")
    plt.imshow(np.rot90(np.ma.masked_where(lab2d == 0, lab2d)),
               cmap=cmap, vmin=1, vmax=max(len(names), 1), alpha=0.55,
               interpolation="nearest")
    plt.title(title); plt.axis("off"); plt.tight_layout()
    path = os.path.join(FIG, fname); plt.savefig(path, dpi=150); plt.close()
    display(DImg(path)); return path

lc, vc = centre("liver"), centre("vertebrae_L3")
z_liver = int(lc[2]) if lc is not None else ct.shape[2] // 2
z_vert = int(vc[2]) if vc is not None else ct.shape[2] // 3
show(ct[:, :, z_liver], label[:, :, z_liver], "Axial - liver level", "overlay_liver.png")
show(ct[:, :, z_vert], label[:, :, z_vert], "Axial - vertebra level", "overlay_vertebra.png")
y = ct.shape[1] // 2; x = ct.shape[0] // 2
show(ct[:, y, :].T, label[:, y, :].T, "Coronal", "overlay_coronal.png")
show(ct[x, :, :].T, label[x, :, :].T, "Sagittal", "overlay_sagittal.png")
print("叠加图在:", FIG)
'''))

cells.append(md("## 彩色 3D 渲染图\n把主要器官、骨骼、血管做成立体图（静态图，两个角度）。用的轻量办法：每个结构抽表面三角面片拼起来，不用装任何桌面软件。"))
cells.append(code('''import numpy as np, os
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from skimage import measure
from IPython.display import Image as DImg, display

def union(names_):
    out = None
    for n in names_:
        m = masks.get(n)
        if m is not None:
            out = m if out is None else (out | m)
    return out

parts = [("liver", ["liver"], "#d94f30"), ("spleen", ["spleen"], "#7b3294"),
         ("kidneys", ["kidney_left", "kidney_right"], "#1b9e77"),
         ("lungs", ["lung_left", "lung_right"], "#80b1d3"),
         ("heart", ["heart"], "#e7298a"), ("aorta", ["aorta"], "#b2182b"),
         ("vertebrae", [n for n in masks if n.startswith("vertebrae_")], "#f2e6c9"),
         ("ribs", [n for n in masks if n.startswith("rib_")], "#e8e0cc")]
step = 3
fig = plt.figure(figsize=(14, 7))
for vi, (elev, azim) in enumerate([(18, -60), (18, 120)]):
    ax = fig.add_subplot(1, 2, vi + 1, projection="3d")
    for label_name, group, colour in parts:
        m = union(group)
        if m is None or m.sum() < 50:
            continue
        small = m[::step, ::step, ::step]
        if small.sum() < 20:
            continue
        try:
            verts, faces, _, _ = measure.marching_cubes(small.astype(float), level=0.5)
        except Exception:
            continue
        mesh = Poly3DCollection(verts[faces], alpha=0.55 if label_name == "lungs" else 0.9, linewidths=0)
        mesh.set_facecolor(colour); mesh.set_label(label_name)
        ax.add_collection3d(mesh)
    ax.set_xlim(0, ct.shape[0] // step); ax.set_ylim(0, ct.shape[1] // step); ax.set_zlim(0, ct.shape[2] // step)
    ax.view_init(elev=elev, azim=azim); ax.set_axis_off(); ax.set_title(f"3D view {vi+1}")
    try:
        ax.set_box_aspect((ct.shape[0], ct.shape[1], ct.shape[2]))
    except Exception:
        pass
fig.subplots_adjust(top=0.92)
out3d = os.path.join(FIG, "render_3d.png"); fig.savefig(out3d, dpi=150); plt.close(fig)
display(DImg(out3d)); print("3D图:", out3d)
'''))

cells.append(md("## 每节椎体自动编号图\n编号直接来自模型给每节椎体的标签名（vertebrae_C1 … vertebrae_L5），在矢状图上一节节标出。这例扫到哪节就标到哪节。"))
cells.append(code('''import numpy as np, os, re
import matplotlib.pyplot as plt
from IPython.display import Image as DImg, display

verts_found = {}
for n, m in masks.items():
    mt = re.match(r"vertebrae_([CTL]\\d+|S1)$", n)
    if mt and m.sum() > 0:
        verts_found[mt.group(1)] = np.array(np.where(m)).mean(axis=1)
order = {**{f"C{i}": i for i in range(1, 8)},
         **{f"T{i}": 10 + i for i in range(1, 13)},
         **{f"L{i}": 30 + i for i in range(1, 6)}, "S1": 40}
seq = sorted(verts_found, key=lambda k: order.get(k, 99))
print("这例分出的椎体:", "、".join(seq))
xs = int(np.median([c[0] for c in verts_found.values()])) if verts_found else ct.shape[0] // 2
plt.figure(figsize=(7, 9))
plt.imshow(np.rot90(np.clip(ct[xs, :, :], -150, 400)), cmap="gray")
for lab in seq:
    c = verts_found[lab]
    plt.scatter(c[1], ct.shape[2] - 1 - c[2], s=18, c="red")
    plt.annotate(lab, (c[1], ct.shape[2] - 1 - c[2]), color="yellow", fontsize=8,
                 xytext=(4, 4), textcoords="offset points")
plt.title("Vertebrae labels (from TotalSegmentator label names)")
plt.axis("off"); plt.tight_layout()
vp = os.path.join(FIG, "vertebrae_labels.png"); plt.savefig(vp, dpi=150); plt.close()
display(DImg(vp)); print("椎体编号图:", vp)
'''))

cells.append(md("## 肝分段（可选，开关在配置格）\n肝按 Couinaud 分 8 段，每段一个颜色，再给每段体积。已核实这个子任务是 Apache-2.0 开放、不需要单独许可。"))
cells.append(code('''import os, glob, subprocess, time
import numpy as np, nibabel as nib
import matplotlib.pyplot as plt
from IPython.display import Image as DImg, display

SEG_LS = os.path.join(OUT, "seg_liver_segments")
if LIVER_SEGMENTS:
    if not os.path.exists(os.path.join(SEG_LS, "liver_segment_1.nii.gz")):
        cmd = ["TotalSegmentator", "-i", str(input_path), "-o", SEG_LS,
               "-ta", "liver_segments", "--device", "gpu" if HAS_GPU else "cpu"]
        if not HAS_GPU:
            cmd.append("--fast")
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True)
        print(r.stdout[-800:]); print(r.stderr[-400:])
        print(f"肝分段用时 {(time.time()-t0)/60:.1f} 分钟")
    seg_masks = {}
    for p in sorted(glob.glob(os.path.join(SEG_LS, "liver_segment_*.nii.gz"))):
        seg_masks[os.path.basename(p)[:-7]] = nib.load(p).get_fdata() > 0
    if seg_masks:
        vox_ml = float(np.prod(nib.load(input_path).header.get_zooms())) / 1000.0
        for n, m in seg_masks.items():
            print(n, "体积 mL:", round(float(m.sum()) * vox_ml, 1))
        lab = np.zeros(ct.shape, dtype=np.int32)
        for i, (n, m) in enumerate(seg_masks.items(), start=1):
            lab[m] = i
        z = int(np.array(np.where(lab > 0)).mean(axis=1)[2])
        plt.figure(figsize=(7, 7))
        plt.imshow(np.rot90(np.clip(ct[:, :, z], -150, 250)), cmap="gray")
        plt.imshow(np.rot90(np.ma.masked_where(lab[:, :, z] == 0, lab[:, :, z])),
                   cmap="tab10", vmin=1, vmax=8, alpha=0.6, interpolation="nearest")
        plt.title("Liver segments (Couinaud 1-8)"); plt.axis("off"); plt.tight_layout()
        lp = os.path.join(FIG, "liver_segments.png"); plt.savefig(lp, dpi=150); plt.close()
        display(DImg(lp)); print("肝分段图:", lp)
else:
    print("肝分段开关是关的（默认）。想看就把配置格 LIVER_SEGMENTS 改成 True 再 Run All。")
'''))

cells.append(md("""## 跑完了：东西在哪、注意事项

- 所有结果在输出目录 `totalseg_output/`：`figures/` 是图（3D 渲染、4 张叠加、椎体编号、肝分段），
  `volumes.csv` 是体积表，`seg_total/` 是每个结构一个文件的分割结果。Kaggle 在右边 Output 面板里下载。
- **换自己的病例**：回配置格把 `MODE` 改成 `"mine"`、把 `MY_ZIP` 改对，再 Run All。片子必须先在院内脱敏。
- 再提醒：这是科研演示，不是医疗器械；冠脉、心腔高清等子任务要单独许可，本笔记本没开。
"""))

nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python", "version": "3.10"}},
      "nbformat": 4, "nbformat_minor": 5}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "totalseg_kaggle_demo.ipynb")
with open(out, "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
print("written", out, "case", CASE_ID)

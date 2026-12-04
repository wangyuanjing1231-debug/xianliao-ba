import os, glob, json, re
import numpy as np
import nibabel as nib
from PIL import Image
import matplotlib
matplotlib.use('Agg')
from matplotlib import cm
import matplotlib.pyplot as plt
SRC = os.path.expanduser('~/kaggle434_out')
CT_PATH = os.path.join(SRC, 'data', 's0812_ct.nii.gz')
SEG_DIR = os.path.join(SRC, 'totalseg_output', 'seg_total')
DST = os.path.expanduser('~/桌面/results/留存/434-TotalSegmentator演示/素材')
os.makedirs(DST, exist_ok=True)
CN = {'liver':'肝脏','spleen':'脾脏','kidney_left':'左肾','kidney_right':'右肾','heart':'心脏','aorta':'主动脉','pancreas':'胰腺','gallbladder':'胆囊','stomach':'胃','colon':'结肠','urinary_bladder':'膀胱','prostate':'前列腺','sacrum':'骶骨','trachea':'气管','esophagus':'食管','small_bowel':'小肠','duodenum':'十二指肠','inferior_vena_cava':'下腔静脉','portal_vein_and_splenic_vein':'门静脉','adrenal_gland_left':'左肾上腺','adrenal_gland_right':'右肾上腺','brain':'脑','skull':'颅骨'}
CN.update({'lung_upper_lobe_left':'左肺上叶','lung_lower_lobe_left':'左肺下叶','lung_upper_lobe_right':'右肺上叶','lung_middle_lobe_right':'右肺中叶','lung_lower_lobe_right':'右肺下叶','autochthon_left':'左椎旁肌','autochthon_right':'右椎旁肌','iliopsoas_left':'左髂腰肌','iliopsoas_right':'右髂腰肌'})
print('loading CT', flush=True)
ct_img = nib.as_closest_canonical(nib.load(CT_PATH))
ct = ct_img.get_fdata(dtype=np.float32)
print('CT canonical shape', ct.shape, 'zooms', ct_img.header.get_zooms(), flush=True)
names, masks = [], {}
for p in sorted(glob.glob(os.path.join(SEG_DIR, '*.nii.gz'))):
    n = os.path.basename(p)[:-7]
    if n == 'statistics':
        continue
    m = nib.as_closest_canonical(nib.load(p)).get_fdata(dtype=np.float32) > 0
    if m.shape != ct.shape or m.sum() == 0:
        continue
    names.append(n); masks[n] = m
print('structures:', len(names), flush=True)
vox_ml = float(np.prod(ct_img.header.get_zooms())) / 1000.0
vols = {n: float(masks[n].sum()) * vox_ml for n in names}
order = sorted(names, key=lambda n: -vols[n])
label = np.zeros(ct.shape, dtype=np.int16)
for i, n in enumerate(order, start=1):
    label[masks[n]] = i
cols = np.vstack([plt.get_cmap('tab20')(np.linspace(0,1,20)), plt.get_cmap('tab20b')(np.linspace(0,1,20)), plt.get_cmap('tab20c')(np.linspace(0,1,20))])
palette = np.zeros((len(order)+1, 3), dtype=np.uint8)
for i in range(1, len(order)+1):
    palette[i] = (np.array(cols[(i-1) % len(cols)][:3]) * 255).astype(np.uint8)
label_dict = {str(i): {'en': n, 'cn': CN.get(n, ''), 'volume_mL': round(vols[n],1)} for i, n in enumerate(order, start=1)}
with open(os.path.join(DST, 'labels_标签字典.json'), 'w', encoding='utf-8') as f:
    json.dump(label_dict, f, ensure_ascii=False, indent=1)
np.save(os.path.join(DST, 'label_volume_合并标签体.npy'), label)
def centroid(name):
    return np.array(np.where(masks[name])).mean(axis=1)
ver = {}
if 'liver' in masks and 'spleen' in masks:
    ver['liver_centroid_i_RAS'] = float(centroid('liver')[0])
    ver['spleen_centroid_i_RAS'] = float(centroid('spleen')[0])
    ver['liver_is_patient_right'] = bool(centroid('liver')[0] > centroid('spleen')[0])
if 'aorta' in masks and 'inferior_vena_cava' in masks:
    ver['aorta_centroid_i_RAS'] = float(centroid('aorta')[0])
    ver['ivc_centroid_i_RAS'] = float(centroid('inferior_vena_cava')[0])
    ver['aorta_patient_left_of_ivc'] = bool(centroid('aorta')[0] < centroid('inferior_vena_cava')[0])
with open(os.path.join(DST, 'orientation_方向验证.json'), 'w', encoding='utf-8') as f:
    json.dump(ver, f, ensure_ascii=False, indent=1)
print('orientation check:', ver, flush=True)
def win(a):
    return (np.clip((a + 150.0) / 400.0, 0, 1) * 255).astype(np.uint8)
def disp_axial(a):
    return a.T[::-1, ::-1]
def disp_coronal(a):
    return a.T[::-1, ::-1]
def disp_sagittal(a):
    return a.T[::-1, :]
PLANES = [('横断','axial', lambda v,t: v[:,:,t], disp_axial, ct.shape[2]), ('冠状','coronal', lambda v,t: v[:,t,:], disp_coronal, ct.shape[1]), ('矢状','sagittal', lambda v,t: v[t,:,:], disp_sagittal, ct.shape[0])]
def save_png(arr, path):
    Image.fromarray(arr).save(path, optimize=True)
for cn_name, en, slicer, disp, n in PLANES:
    d_orig = os.path.join(DST, '原图_' + cn_name)
    d_over = os.path.join(DST, '叠加_' + cn_name)
    os.makedirs(d_orig, exist_ok=True); os.makedirs(d_over, exist_ok=True)
    for t in range(n):
        g = disp(win(slicer(ct, t)))
        save_png(g, os.path.join(d_orig, '%s_%04d.png' % (en, t)))
        lab = disp(slicer(label, t))
        rgb = np.stack([g,g,g], axis=-1).astype(np.float32)
        m = lab > 0
        if m.any():
            rgb[m] = rgb[m]*0.45 + palette[lab[m]].astype(np.float32)*0.55
        save_png(rgb.astype(np.uint8), os.path.join(d_over, '%s_%04d.png' % (en, t)))
    print('plane', cn_name, n, 'slices done', flush=True)
d_step = os.path.join(DST, '器官上色步骤_横断肝层面')
os.makedirs(d_step, exist_ok=True)
zc = int(centroid('liver')[2]) if 'liver' in masks else ct.shape[2]//2
g = disp_axial(win(ct[:,:,zc]))
save_png(np.stack([g]*3, axis=-1), os.path.join(d_step, 'step_00_原图.png'))
top = [n for n in order if not n.startswith(('rib_', 'vertebrae_'))][:24]
acc = np.zeros(ct.shape[:2], dtype=bool)
for si, n in enumerate(top, start=1):
    acc |= masks[n][:,:,zc]
    rgb = np.stack([g,g,g], axis=-1).astype(np.float32)
    lab2 = disp_axial(label[:,:,zc])
    m = disp_axial(acc)
    cs = palette[lab2]
    rgb[m] = rgb[m]*0.45 + cs[m].astype(np.float32)*0.55
    save_png(rgb.astype(np.uint8), os.path.join(d_step, 'step_%02d_%s.png' % (si, n)))
print('colour steps:', len(top)+1, 'at axial z =', zc, flush=True)
d_vert = os.path.join(DST, '椎体标号步骤_矢状')
os.makedirs(d_vert, exist_ok=True)
vnames = {}
for n in names:
    mt = re.match(r'vertebrae_([CTL][0-9]+|S1)', n)
    if mt:
        vnames[mt.group(1)] = n
vorder = {}
for i in range(1,8): vorder['C' + str(i)] = i
for i in range(1,13): vorder['T' + str(i)] = 10+i
for i in range(1,6): vorder['L' + str(i)] = 30+i
vorder['S1'] = 40
seq = sorted(vnames, key=lambda k: vorder.get(k, 99))
print('vertebrae:', seq, flush=True)
if seq:
    xs = int(np.median([centroid(vnames[s])[0] for s in seq]))
    base = disp_sagittal(win(ct[xs,:,:]))
    def render(done, fname):
        plt.figure(figsize=(5.2, 8.6))
        plt.imshow(base, cmap='gray', vmin=0, vmax=255)
        for s in done:
            c = centroid(vnames[s])
            r, col = ct.shape[2]-1-c[2], c[1]
            plt.scatter(col, r, s=26, c='red')
            plt.annotate(s, (col, r), color='yellow', fontsize=9, fontweight='bold', xytext=(5,3), textcoords='offset points')
        plt.axis('off'); plt.tight_layout(pad=0.2)
        plt.savefig(os.path.join(d_vert, fname), dpi=110); plt.close()
    render([], 'vstep_00_原图.png')
    for si, s in enumerate(seq, start=1):
        render(seq[:si], 'vstep_%02d_%s.png' % (si, s))
    print('vertebra steps:', len(seq)+1, 'at sagittal x =', xs, flush=True)
print('ALL DONE', flush=True)

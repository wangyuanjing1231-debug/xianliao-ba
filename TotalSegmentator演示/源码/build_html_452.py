import os, json, io, base64
import numpy as np
from PIL import Image
D = os.path.expanduser('~/桌面/results/留存/434-TotalSegmentator演示/素材')
OUT = os.path.expanduser('~/桌面/results/留存/434-TotalSegmentator演示/对照网页_v2.html')
lab = np.load(os.path.join(D, 'label_volume_合并标签体.npy'))
dic = json.load(open(os.path.join(D, 'labels_标签字典.json'), encoding='utf-8'))
order = [None] * (len(dic) + 1)
for k, v in dic.items():
    order[int(k)] = v['en']
import glob as G
SEG = os.path.expanduser('~/kaggle434_out/totalseg_output/seg_total')
import nibabel as nib
ct = nib.as_closest_canonical(nib.load(os.path.expanduser('~/kaggle434_out/data/s0812_ct.nii.gz'))).get_fdata(dtype=np.float32)
cols = []
from matplotlib import cm as _cm
import matplotlib.pyplot as plt
_cc = np.vstack([plt.get_cmap('tab20')(np.linspace(0,1,20)), plt.get_cmap('tab20b')(np.linspace(0,1,20)), plt.get_cmap('tab20c')(np.linspace(0,1,20))])
palette = np.zeros((len(dic)+1, 3), dtype=np.uint8)
for i in range(1, len(dic)+1):
    palette[i] = (np.array(_cc[(i-1) % len(_cc)][:3]) * 255).astype(np.uint8)
def win(a):
    return (np.clip((a + 150.0) / 400.0, 0, 1) * 255).astype(np.uint8)
def b64img(im, fmt, **kw):
    buf = io.BytesIO(); im.save(buf, fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode()
PLANES = []
def disp_axial(a): return a.T[::-1, ::-1]
def disp_coronal(a): return a.T[::-1, ::-1]
def disp_sagittal(a): return a.T[::-1, :]
CFG = [('axial', '横断', lambda v,t: v[:,:,t], disp_axial, ct.shape[2], 6), ('coronal', '冠状', lambda v,t: v[:,t,:], disp_coronal, ct.shape[1], 4), ('sagittal', '矢状', lambda v,t: v[t,:,:], disp_sagittal, ct.shape[0], 4)]
data = {}
for en, cnn, slicer, disp, n, step in CFG:
    O, C, L = [], [], []
    for t in range(0, n, step):
        g = disp(win(slicer(ct, t)))
        O.append(b64img(Image.fromarray(g), 'JPEG', quality=58))
        l2 = disp(slicer(lab, t))
        rgba = np.zeros((l2.shape[0], l2.shape[1], 4), dtype=np.uint8)
        m = l2 > 0
        rgba[m, :3] = palette[l2[m]]; rgba[m, 3] = 215
        cim = Image.fromarray(rgba, 'RGBA').resize((l2.shape[1] // 2, l2.shape[0] // 2))
        C.append(b64img(cim, 'PNG', optimize=True))
        L.append(b64img(Image.fromarray(l2.astype(np.uint8)), 'PNG', optimize=True))
    data[en] = {'orig': O, 'color': C, 'label': L}
    print(en, len(O), 'slices', flush=True)
vf = Image.open(os.path.join(D, '椎体标号步骤_矢状', 'vstep_25_S1.png')).convert('RGB')
vf.thumbnail((560, 1000))
VERT = b64img(vf, 'JPEG', quality=60)
labels_js = json.dumps(dic, ensure_ascii=False)
HTML_HEAD = '''<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>CT 对照 v2（初稿）</title><style>body{margin:0;background:#0b0b0e;color:#eee;font-family:sans-serif}h2{font-size:17px;margin:10px}.row{display:flex;gap:6px;padding:0 6px}.cell{flex:1;text-align:center;font-size:13px;color:#bbb}.box{position:relative;width:100%}.box img{width:100%;display:block}.box .ov{position:absolute;left:0;top:0}.ctl{padding:10px}input[type=range]{width:100%}button{padding:8px 14px;margin-right:6px;border-radius:8px;border:1px solid #555;background:#222;color:#eee}button.on{background:#345}#info{padding:8px 10px;font-size:16px;color:#ffd75e;min-height:24px}.note{padding:0 10px 14px;font-size:12px;color:#888}</style></head><body><h2>CT 原图 ↔ 彩色分割对照（v2 初稿）</h2><div class='row'><div class='cell'>原图</div><div class='cell'>彩色叠加（点一下查器官名）</div></div><div class='row'><div class='cell'><div class='box'><img id='imL'></div></div><div class='cell'><div class='box' id='boxR'><img id='imR'><img class='ov' id='imOv'></div></div></div><div id='info'>点右边彩色区域，显示器官名</div><div class='ctl'><div>翻层 <span id='slNo'></span></div><input type='range' id='sl' min='0' max='10' value='0'><div>彩色透明度 <span id='opNo'></span></div><input type='range' id='op' min='0' max='100' value='70'><div style='margin-top:8px'><button data-p='axial' class='pb on'>横断</button><button data-p='coronal' class='pb'>冠状</button><button data-p='sagittal' class='pb'>矢状</button><button id='vb'>椎体编号：关</button></div></div><div class='note'>方向已按放射科习惯修好：横断位病人右侧在图像左边，冠状/矢状头朝上。椎体编号按钮在矢状位时切换到编号图。本页为初稿，图和数据全部内嵌，离线可开。</div>'''
JS = '''<script>var DATA=__DATA__, LABELS=__LABELS__, VERT='__VERT__';var plane='axial', vertOn=false;var imL=document.getElementById('imL'), imR=document.getElementById('imR'), imOv=document.getElementById('imOv'), sl=document.getElementById('sl'), op=document.getElementById('op'), info=document.getElementById('info');var labCv=document.createElement('canvas');function cur(){return DATA[plane];}function show(){var d=cur(), i=+sl.value;if(vertOn&&plane==='sagittal'){imR.src='data:image/jpeg;base64,'+VERT;imOv.style.display='none';imL.src='data:image/jpeg;base64,'+d.orig[Math.min(i,d.orig.length-1)];document.getElementById('slNo').textContent='编号图';return;}imOv.style.display='';imL.src='data:image/jpeg;base64,'+d.orig[i];imR.src='data:image/jpeg;base64,'+d.orig[i];imOv.src='data:image/png;base64,'+d.color[i];imOv.style.opacity=(+op.value)/100;document.getElementById('slNo').textContent=(i+1)+' / '+d.orig.length;document.getElementById('opNo').textContent=op.value+'%';var li=new Image();li.onload=function(){labCv.width=li.width;labCv.height=li.height;labCv.getContext('2d').drawImage(li,0,0);};li.src='data:image/png;base64,'+d.label[i];}sl.oninput=show;op.oninput=show;var pbs=document.querySelectorAll('.pb');pbs.forEach(function(b){b.onclick=function(){pbs.forEach(function(x){x.classList.remove('on');});b.classList.add('on');plane=b.getAttribute('data-p');sl.max=cur().orig.length-1;sl.value=Math.floor(cur().orig.length/2);show();};});var vb=document.getElementById('vb');vb.onclick=function(){vertOn=!vertOn;vb.textContent='椎体编号：'+(vertOn?'开':'关');if(vertOn&&plane!=='sagittal'){plane='sagittal';pbs.forEach(function(x){x.classList.toggle('on',x.getAttribute('data-p')==='sagittal');});sl.max=cur().orig.length-1;}show();};document.getElementById('boxR').addEventListener('click',function(e){if(vertOn)return;var r=imR.getBoundingClientRect();var x=Math.floor((e.clientX-r.left)/r.width*labCv.width), y=Math.floor((e.clientY-r.top)/r.height*labCv.height);var px=labCv.getContext('2d').getImageData(x,y,1,1).data;var id=px[0];if(id>0&&LABELS[String(id)]){var L=LABELS[String(id)];info.textContent=(L.cn?L.cn+' ':'')+L.en+' · 体积 '+L.volume_mL+' mL';}else{info.textContent='这里没有分割到器官';}});sl.max=cur().orig.length-1;sl.value=Math.floor(cur().orig.length/2);show();</script></body></html>'''
html = HTML_HEAD + JS.replace('__LABELS__', labels_js).replace('__VERT__', VERT)
import json as _j
html = html.replace('__DATA__', _j.dumps(data))
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(html)
print('HTML written', OUT, len(html) / 1e6, 'MB')

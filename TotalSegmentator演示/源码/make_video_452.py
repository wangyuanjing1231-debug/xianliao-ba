import os, glob, json
from PIL import Image, ImageDraw, ImageFont
D = os.path.expanduser('~/桌面/results/留存/434-TotalSegmentator演示/素材')
OUT = os.path.expanduser('~/video452/frames')
os.makedirs(OUT, exist_ok=True)
W, H = 720, 1280
import subprocess
fp = subprocess.run(['fc-match', '-f', '%{file}', 'Noto Sans CJK SC'], capture_output=True, text=True).stdout.strip()
print('font:', fp)
F_BIG = ImageFont.truetype(fp, 44)
F_MED = ImageFont.truetype(fp, 36)
F_SML = ImageFont.truetype(fp, 30)
dic = json.load(open(os.path.join(D, 'labels_标签字典.json'), encoding='utf-8'))
CN = {v['en']: v['cn'] for v in dic.values()}
VOL = {v['en']: v['volume_mL'] for v in dic.values()}
idx = [0]
def emit(img_path, caption, sub='', repeat=1):
    im = Image.open(img_path).convert('RGB')
    scale = min(690 / im.width, 980 / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)))
    for _ in range(repeat):
        canvas = Image.new('RGB', (W, H), (8, 8, 10))
        canvas.paste(im, ((W - im.width) // 2, 90 + (980 - im.height) // 2))
        dr = ImageDraw.Draw(canvas)
        dr.text((W // 2, 1150), caption, font=F_BIG, fill=(255, 255, 120), anchor='mm')
        if sub:
            dr.text((W // 2, 1210), sub, font=F_MED, fill=(220, 220, 220), anchor='mm')
        canvas.save(os.path.join(OUT, '%05d.png' % idx[0]))
        idx[0] += 1
# A: axial flythrough
ax = sorted(glob.glob(os.path.join(D, '原图_横断', '*.png')))[::5]
for p in ax:
    emit(p, '第一步：原始 CT', '一张一张往下翻')
print('A done', idx[0], flush=True)
# B: colour steps
steps = sorted(glob.glob(os.path.join(D, '器官上色步骤_横断肝层面', 'step_*.png')))
for p in steps:
    base = os.path.basename(p)
    en = base[8:-4] if base.startswith('step_') else ''
    sub = ('认出：' + CN.get(en, '')) if en and CN.get(en) else '器官一个个被认出来'
    emit(p, '第二步：自动分割上色', sub, repeat=6)
print('B done', idx[0], flush=True)
# C: vertebra steps
vsteps = sorted(glob.glob(os.path.join(D, '椎体标号步骤_矢状', 'vstep_*.png')))
for p in vsteps:
    base = os.path.basename(p)
    lab = base[9:-4] if base.startswith('vstep_') else ''
    sub = ('标到：' + lab) if lab and lab[0] in 'CTL S' else '从颈椎一路标到骶骨'
    emit(p, '第三步：椎体逐节标编号', sub.replace(' ', ''), repeat=6)
print('C done', idx[0], flush=True)
# D: volume card
top = sorted(VOL.items(), key=lambda kv: -kv[1])
top = [(e, v) for e, v in top if CN.get(e)][:10]
card = Image.new('RGB', (W, H), (10, 12, 18))
dr = ImageDraw.Draw(card)
dr.text((W // 2, 130), '第四步：器官体积自动算好', font=F_BIG, fill=(255, 255, 120), anchor='mm')
y = 260
for e, v in top:
    dr.text((70, y), CN[e], font=F_MED, fill=(235, 235, 235))
    dr.text((W - 70, y), ('%.0f mL' % v), font=F_MED, fill=(160, 220, 255), anchor='ra')
    y += 78
dr.text((W // 2, y + 60), '全程自动 · 这例共分出 114 个结构', font=F_SML, fill=(180, 180, 180), anchor='mm')
card_path = os.path.expanduser('~/video452/card.png')
card.save(card_path)
for _ in range(50):
    emit(card_path, '', '', repeat=1)
print('D done, total frames', idx[0], flush=True)
print('TOTAL', idx[0])

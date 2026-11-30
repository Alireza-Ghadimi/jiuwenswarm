from pathlib import Path
import hashlib
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import AsinhNorm
from matplotlib.ticker import FuncFormatter
from PIL import Image, ImageDraw, ImageFont
from safetensors.numpy import load_file

out = Path(__file__).resolve().parent
archive = out.parents[2]/'selected-24-chat-tensors'
receipt = json.loads((out.parent/'native/42ec0761.json').read_text())
def snapshot(path, expected):
    with path.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == expected
    return load_file(path)

q = snapshot(out/'question.safetensors', receipt['question_tensor_sha256'])
keys = sorted(q, key=lambda k:int(k.split('.')[1]))
titles = ['21  ·  Selected chat', '47  ·  Confirms spare screwdriver', '45  ·  Reports misplaced screwdriver']
products = []
for n in (21,47,45):
    record = next(r for r in receipt['ranking'] if r['chat_id']==f'session-{n:03}')
    s = snapshot(archive/record['tensor_path'], record['tensor_sha256'])
    assert set(s)==set(q) and all(s[k].shape==q[k].shape==(1,16,256,256) for k in keys)
    numer = sum(np.einsum('i,i->',q[k].ravel(),s[k].ravel(),dtype=np.float64) for k in keys)
    norm = lambda t: np.sqrt(sum(np.einsum('i,i->',t[k].ravel(),t[k].ravel(),dtype=np.float64) for k in keys))
    assert np.isclose(numer/(norm(q)*norm(s)), record['cosine'], rtol=1e-10)
    products.append(np.stack([s[k][0]*q[k][0] for k in keys]))

fig, axs = plt.subplots(3,1,figsize=(12,7.3),sharex=True,sharey=True)
fig.subplots_adjust(left=.10,right=.98,top=.855,bottom=.107,hspace=.44)
fig.text(.10,.955,'Flattened question × chat memory',fontsize=20,weight='bold')
fig.text(.10,.912,'Screwdriver question   /   10,485,760 signed products per session   /   shared symmetric-log scale',fontsize=11)
for ax, v, title in zip(axs, products, titles):
    flat=v.ravel()
    # Draw the time-ordered extrema per narrow screen column; single-element spikes survive.
    bins=flat.reshape(2560,-1)
    start=np.arange(len(bins))*bins.shape[1]
    idx=np.sort(np.stack([start+bins.argmin(1),start+bins.argmax(1)],axis=1),axis=1).ravel()
    ax.plot(idx/1e6,flat[idx],color='#235e80',lw=.48)
    ax.set_title('Session '+title,loc='left',fontsize=11,weight='bold')
    for boundary in range(1,len(keys)):
        ax.axvline(boundary*1048576/1e6,color='#bbb',lw=.5,zorder=0)
    ax.set_yscale('symlog',linthresh=.01); ax.set_ylim(-130,1700)
    ax.set_yticks([-10,0,10,1000],labels=['−10','0','10','1,000'])
    ax.spines[['right','top']].set_visible(False)
axs[-1].set_xlim(0,10.48576); axs[-1].set_xlabel('Flattened index (millions)  ·  vertical guides separate layers')
fig.text(.017,.49,'Element-wise product',rotation=90,va='center')
fig.text(.10,.018,'Display retains the minimum and maximum of every 4,096 consecutive values in index order.',fontsize=9)
fig.savefig(out/'flattened-products.png',dpi=180); plt.close(fig)

# Render one pixel per tensor coordinate in the full heatmap. Preview downsamples the colors only.
cmap=plt.get_cmap('RdBu_r')
norm=AsinhNorm(linear_width=.001,vmin=-1,vmax=1,clip=True)
fig, axs=plt.subplots(1,3,figsize=(13,7.9))
fig.subplots_adjust(left=.065,right=.982,top=.84,bottom=.165,wspace=.16)
fig.text(.065,.95,'Question × chat memory by layer and head',fontsize=21,weight='bold')
fig.text(.065,.905,'Each tile is a 256 × 256 product matrix. All three sessions share one signed color scale.',fontsize=11)
tiles=[]
for ax, v, title in zip(axs,products,titles):
    # head, row, layer, column -> two axes
    mat=v.transpose(1,2,0,3).reshape(4096,2560)
    pix=Image.fromarray(cmap(norm(mat),bytes=True)[:,:,:3].copy())
    tiles.append(pix)
    ax.imshow(pix.resize((640,1024),Image.Resampling.BOX),extent=(0,10,16,0),aspect='equal')
    ax.set_title('Session '+title,fontsize=9.5,weight='bold')
    ax.set_xticks(np.arange(10)+.5,labels=[k.split('.')[1] for k in keys],fontsize=8)
    ax.set_yticks(np.arange(16)+.5,labels=list(range(16)),fontsize=8)
    ax.set_xlabel('Memory layer')
axs[0].set_ylabel('Head')
cb=fig.colorbar(matplotlib.cm.ScalarMappable(norm=norm,cmap=cmap),cax=fig.add_axes([.26,.071,.48,.021]),orientation='horizontal',extend='both',ticks=[-1,-.1,-.01,0,.01,.1,1])
cb.ax.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'{x:g}'))
cb.set_label('Signed product  ·  colors saturate beyond ±1')
fig.savefig(out/'concatenated-heatmap.png',dpi=170);plt.close(fig)

full=Image.new('RGB',(3*2700+60,4450),'white');d=ImageDraw.Draw(full)
font=ImageFont.truetype('DejaVuSans.ttf',42); small=ImageFont.truetype('DejaVuSans.ttf',26)
d.text((70,18),'Question × chat memory  |  one pixel per product  |  columns: layers, rows: heads',font=font,fill='black')
for j,(pix,title) in enumerate(zip(tiles,titles)):
    x=110+j*2700;y=190
    d.text((x,85),'Session '+title,font=font,fill='black')
    full.paste(pix,(x,y))
    for i,key in enumerate(keys):d.text((x+i*256+112,y-37),key.split('.')[1],font=small,fill='black')
    for h in range(16):d.text((x-50,y+256*h+105),str(h),font=small,fill='black')
bar=Image.fromarray(cmap(np.linspace(0,1,1500)[None,:],bytes=True)[:,:,:3].copy()).resize((1500,30))
full.paste(bar,(120,4330))
for x in [-1,-.1,-.01,0,.01,.1,1]:
    d.text((120+1499*float(norm(x)),4375),str(x),anchor='mt',font=small,fill='black')
d.text((1730,4321),'Signed product; colors saturate beyond ±1',font=font,fill='black')
full.save(out/'concatenated-heatmap-full.png')

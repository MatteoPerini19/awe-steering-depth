"""Reproduce the Study 1 illustration with the typography and geometry of the music figure.
Run python -B draw_text.py from this directory.
Only archived unit vectors and the matching configuration and reference files are read.
"""
from pathlib import Path
from itertools import combinations
import csv
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
import numpy as np

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / 'generation'
SITES = [('qwen3_4b',24),('smollm3_3b',16),('smollm3_3b',17)]
NAMES = {'qwen3_4b':'Qwen3-4B','smollm3_3b':'SmolLM3-3B'}
BANKS = {'Awe':'awe_v2','Joy':'joy','Amusement':'amusement','Curiosity':'interest_curiosity'}
ORDER = ('Awe','Joy','Curiosity','Amusement')
EDGES = list(combinations(range(4),2))
PURPLE, INK = '#4338a8', '#21232b'
plt.rcParams.update({'font.family':'sans-serif', 'font.sans-serif':['Helvetica Neue','Helvetica','Arial','DejaVu Sans'],
                     'font.size':9, 'pdf.fonttype':42, 'svg.fonttype':'path','axes.linewidth':.6})

def read(site, order):
    model, layer = site
    config = json.loads((STUDY/'configs'/model/'final_configuration.json').read_text())
    assert config['model']==model and config['pooling']=='post' and config['estimator']=='meandiff'
    assert layer in map(int,str(config['site_layers']).split('+'))
    keys = [BANKS[e] for e in order]
    # The text archives include row zero. Layer L is row L (03b_joy_cosines.py).
    X = np.stack([np.load(STUDY/'models'/model/'vectors'/(k+'__post__meandiff.npy'),
                          allow_pickle=False)[layer] for k in keys]).astype(float)
    assert X.shape==(4,{'qwen3_4b':2560,'smollm3_3b':2048}[model])
    norm = np.linalg.norm(X,axis=1,keepdims=True)
    assert np.max(abs(norm-1))<1e-6
    X /= norm
    G = X @ X.T
    ref = json.loads((STUDY/'analysis/joy_vector_cosines.json').read_text())[model]['cosines_at_steered_layers']
    for i,j in EDGES:
        a,b = sorted((keys[i],keys[j]),key=list(BANKS.values()).index)
        assert abs(G[i,j]-ref[f'L{layer}:{a}~{b}'])<.000051
    return X,G

def coords(X,G):
    # The four tips lie in a 3D affine subspace. Express them in an orthonormal
    # basis chosen identically within each model, without pooling across models.
    unit = lambda v:v/np.linalg.norm(v)
    top,left,right,bottom = X
    e1 = unit(right-left)
    e3 = unit((top-bottom)-((top-bottom)@e1)*e1)
    w = top+bottom-left-right
    e2 = unit(w-(w@e1)*e1-(w@e3)*e3)
    B = np.stack([e1,e2,e3])
    assert np.max(abs(B@B.T-np.eye(3))) < 1e-10
    q = (X-X.mean(0)) @ B.T
    assert np.max(abs((q[:,None]-q[None,:]) @ B - (X[:,None]-X[None,:]))) < 1e-10
    d = np.linalg.norm(q[:,None]-q[None,:],axis=2)
    assert np.max(abs(d*d - (2-2*G))) < 1e-10
    return q

def cs(degrees):
    return np.cos(np.radians(degrees)),np.sin(np.radians(degrees))

def design(order=ORDER,pitch=25,yaw=16,elevation=24,bearing=25,gap=.20,roll=-3):
    ce,se = cs(elevation)
    cb,sb = cs(bearing)
    grid = np.array([[cb,sb,0],[-sb,cb,0],[0,0,1]])
    def proj(x):
        return np.asarray(x) @ np.array([[1,0],[0,-se],[0,ce]])
    def gp(u,v,z=0):
        return proj(np.array([u,v,z]) @ grid)
    entries=[]
    for site in SITES:
        X,G=read(site,order)
        q=coords(X,G)
        c,s = cs(pitch)
        r = q @ np.array([[1,0,0],[0,c,s],[0,-s,c]])
        c,s = cs(yaw)
        r = r @ np.array([[c,-s,0],[s,c,0],[0,0,1]])
        c,s = cs(roll)
        r = r @ np.array([[c,0,s],[0,1,0],[-s,0,c]])
        assert np.max(abs(np.linalg.norm(r[:,None]-r[None,:],axis=2)**2-(2-2*G))) < 1e-10
        r[:,2] -= r[:,2].min()-gap
        pts=proj(r)
        floor=proj(r*[1,1,0])
        depth=r@np.array([0,ce,se])
        # Check that the designated rear edge passes behind the front edge.
        a,b=np.linalg.solve(np.stack([pts[3]-pts[0],pts[1]-pts[2]],axis=1),pts[1]-pts[0])
        assert 0<a<1 and 0<b<1
        assert depth[0]*(1-a)+depth[3]*a>depth[1]*(1-b)+depth[2]*b
        entries.append(dict(site=site,pts=pts,floor=floor,G=G,foot=r@grid.T,order=order,cross=(a,b)))
    footprint=np.vstack([e['foot'] for e in entries])
    step=.16
    def extent(x):
        size = int(np.ceil((np.ptp(x)+.22)/step))
        return (np.arange(size+1)-size/2)*step+(x.min()+x.max())/2
    us,vs=extent(footprint[:,0]),extent(footprint[:,1])
    u,U,v,V=us[0],us[-1],vs[0],vs[-1]
    h = 4*step
    plane = np.array([gp(u,v),gp(U,v),gp(U,V),gp(u,V)])
    sides = np.array([gp(u,V,h),gp(u,v,h),gp(U,v,h)])
    corners = np.vstack([plane,sides]+[e['pts'] for e in entries])
    lo = corners.min(0) - [.04,.04]
    hi = corners.max(0) + [.04,.04]
    hi[1] = max(hi[1],max(e['pts'][0,1] for e in entries)+.17)
    for entry in entries:
        entry.update(gp=gp,us=us,vs=vs,plane=plane,sides=sides,step=step,h=h,lo=lo,hi=hi)
    return entries

def panel(ax,entry,width):
    gp,us,vs,plane,sides,step,h,lo,hi,pts,floor,G,order,cross = [entry[k] for k in
      ('gp','us','vs','plane','sides','step','h','lo','hi','pts','floor','G','order','cross')]
    u,U,v,V=us[0],us[-1],vs[0],vs[-1]
    ax.set_xlim(lo[0],hi[0])
    ax.set_ylim(lo[1],hi[1])
    ax.axis('off')
    unit=(hi[0]-lo[0])/(72*width)
    def line(a,b,color,lw,z,dash='-'):
        ax.plot([a[0],b[0]],[a[1],b[1]],lw=lw,ls=dash,color=color,zorder=z,solid_capstyle='round')
    def poly(data,color,z,alpha=1.):
        ax.add_patch(Polygon(data,closed=True,facecolor=color,alpha=alpha,edgecolor='none',zorder=z))
    def dot(p,radius,fill,z):
        ax.add_patch(Circle(p,radius*unit,fc=fill,ec='none',zorder=z))
    def label(p,text,fs,color,weight='normal',ha='center'):
        bg = '#f6f7fa' if text == order[3] else 'white'
        box=dict(boxstyle='round,pad=0.135',fc=bg,ec='none')
        ax.text(*p,text,fontsize=fs,ha=ha,va='center',fontweight=weight,color=color,zorder=22,bbox=box)
    # The grid indicates orientation. Its axes have no psychological meaning.
    poly(plane,'#f6f7fa',0)
    for x in us:
        line(gp(x,v),gp(x,V),'#d9dfe8',.36,1)
        line(gp(x,v),gp(x,v,h),'#e8ebf0',.30,1)
    for y in vs:
        line(gp(u,y),gp(U,y),'#d9dfe8',.36,1)
        line(gp(u,y),gp(u,y,h),'#e8ebf0',.30,1)
    for z in np.arange(0,h+step/2,step):
        line(gp(u,V,z),gp(u,v,z),'#e8ebf0',.30,1)
        line(gp(u,v,z),gp(U,v,z),'#e8ebf0',.30,1)
    for i in [1,3]:
        line(plane[0],plane[i],'#bdc6d3',.48,2)
    line(plane[0],sides[1],'#d2d8e2',.44,2)
    for i,j in EDGES:
        line(floor[i],floor[j],'#c1c9d6',.55,3)
    for i in range(4):
        line(floor[i],pts[i],'#97a3b5',.57,4,(0,(2.3,2.4)))
        dot(floor[i],2.1,'#b4bece',5)
    # The rear edge is visible through two lightly tinted facets.
    line(pts[1],pts[2],'#535d71',1.0,6,(0,(3,2.4)))
    poly(pts[[0,1,3]],'#dfddf6',7,.49)
    poly(pts[[0,2,3]],'#f1f0fa',7,.49)
    for i,j in [(0,1),(0,2),(1,3),(2,3),(0,3)]:
        fore = (i,j)==(0,3)
        if fore: line(pts[i],pts[j],'white',3.3,8)
        line(pts[i],pts[j],PURPLE if i==0 else '#555e70',1.4 if fore else 1.06,9+int(fore))
    a,b=cross
    for (i,j),frac in zip(EDGES,[.48,.5,a+(1-a)*.365,b+(1-b)*.50,.46,.5]):
        mag=G[i,j]
        text=f'{mag:+.2f}'.replace('-','−')
        pos=pts[i]*(1-frac)+pts[j]*frac
        label(pos,text,8.35,PURPLE if i==0 else INK)
    offsets=[(0,13,'center'),(-10,1,'right'),(5,17,'center'),(10,-6,'left')]
    for i,(dx,dy,ha) in enumerate(offsets):
        color=PURPLE if i==0 else '#414a5a'
        dot(pts[i],5.7,'white',18)
        dot(pts[i],4.5,color,19)
        label(pts[i]+np.array([dx,dy])*unit,order[i],9.5,
              PURPLE if i==0 else INK,'bold',ha)

def figure(entries,head=True):
    e=entries[0]
    width=3.47
    height=width*(e['hi'][1]-e['lo'][1])/(e['hi'][0]-e['lo'][0])
    space=.16
    W=width*len(entries)+space*(len(entries)-1)
    H=height+(.27 if head else 0)
    fig=plt.figure(figsize=(W,H))
    for k,item in enumerate(entries):
        x=k*(width+space)
        ax=fig.add_axes([x/W,0,width/W,height/H])
        panel(ax,item,width)
        if head:
            m,l=item['site']
            mid=x+width/2+(.105 if m=='qwen3_4b' else .175)
            fig.text((mid-.04)/W,(height+.13)/H,NAMES[m],fontsize=10.1,fontweight='bold',ha='right',va='center',color=INK)
            fig.text((mid+.04)/W,(height+.13)/H,f'layer {l}',fontsize=9.4,color='#535d71',ha='left',va='center')
    return fig

def export(entries,stem):
    fig = figure(entries)
    title = 'Cosine similarities of steering directions from stories ('+', '.join(
        NAMES[model]+' L'+str(layer) for model,layer in (e['site'] for e in entries))+')'
    fig.savefig(HERE/(stem+'.pdf'),metadata={'Title':title})
    fig.savefig(HERE/(stem+'.png'),dpi=600,facecolor='white')
    plt.close(fig)

def main():
    entries=design()
    with (HERE/'text_cosines.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['model','layer','emotion_1','emotion_2','cosine_similarity','unit_tip_distance'])
        for e in entries:
            model,layer=e['site']
            for i,j in EDGES:
                cos=e['G'][i,j]
                writer.writerow([NAMES[model],layer,ORDER[i],ORDER[j],cos,np.sqrt(2-2*cos)])
    print('Maximum absolute difference between SmolLM3 layers:',
          np.max(abs(entries[1]['G']-entries[2]['G'])))
    export(entries[:2], 'text_cosines')
    for e in entries:
        model,layer=e['site']
        export([e],f'{model}_L{layer}')

if __name__ == '__main__':
    main()

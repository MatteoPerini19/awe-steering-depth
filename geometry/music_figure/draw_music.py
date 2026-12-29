"""Static figure for the four musical directions in Study 3. No model is run.
From this directory, run python -B draw_music.py
"""
from itertools import combinations
from pathlib import Path
import csv
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
import numpy as np

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[1] / 'study3_music'
BASENAME = 'music_cosines_L24'
EMOTIONS = ('Awe', 'Fear', 'Joy', 'Calm')
KEYS = ('awe', 'paura', 'gioia', 'calma')
EDGES = list(combinations(range(4), 2))
PURPLE, INK = '#4338a8', '#21232b'
plt.rcParams.update({'font.family':'sans-serif', 'font.sans-serif':['Helvetica Neue','Helvetica','Arial','DejaVu Sans'],
                     'font.size':9, 'pdf.fonttype':42, 'svg.fonttype':'path', 'axes.linewidth':.6})

def load():
    conf = json.loads((STUDY/'controlli/configurazione.json').read_text())
    assert conf['modello'].split()[0] == 'Qwen/Qwen2.5-Omni-3B'
    assert conf['livello'] == 24 and conf['lettura'] == 'U'
    archive = 'direzioni/vettori.npz'
    with np.load(STUDY/archive, allow_pickle=False) as data:
        X = np.stack([data['U_'+k][23] for k in KEYS]).astype(float)
    assert X.shape == (4,2048)
    norm = np.linalg.norm(X,axis=1,keepdims=True)
    assert np.max(abs(norm-1)) < 1e-6
    X /= norm
    G = X @ X.T
    saved = json.loads((STUDY/'controlli/riconoscimento.json').read_text())['U, livello 24']['coseni']
    for i,j in EDGES:
        assert abs(G[i,j]-saved[KEYS[i]][KEYS[j]]) < .005001
    return X, G

def coords(X,G):
    # An orthonormal basis of the affine span of the four tips. First two axes
    # parallel the Fear-Joy edge and the part of Calm-Awe perpendicular to it.
    unit = lambda v:v/np.linalg.norm(v)
    a,f,j,c = X
    e1 = unit(j-f)
    e3 = unit((a-c)-((a-c)@e1)*e1)
    w = a+c-f-j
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

def design(q, G, pitch=33, yaw=14, elevation=24, bearing=26, gap=.275):
    # x is horizontal, y towards the reader, z upwards. Tilt the tetrahedron
    # before projecting it and the reference grid with one orthographic camera.
    c,s = cs(pitch)
    r = q @ np.array([[1,0,0],[0,c,s],[0,-s,c]])
    c,s = cs(yaw)
    r = r @ np.array([[c,-s,0],[s,c,0],[0,0,1]])
    assert np.allclose(np.linalg.norm(r[:,None]-r[None,:],axis=2)**2,2-2*G,atol=1e-10,rtol=0)
    r[:,2] -= r[:,2].min()-gap
    ce,se = cs(elevation)
    def proj(x):
        return np.asarray(x) @ np.array([[1,0],[0,-se],[0,ce]])
    pts=proj(r)
    floor=proj(r*[1,1,0])
    cb,sb=cs(bearing)
    grid = np.array([[cb,sb,0],[-sb,cb,0],[0,0,1]])
    def gp(u,v,z=0):
        return proj(np.array([u,v,z]) @ grid)
    foot = r @ grid.T
    step=.245
    def extent(x):
        size = int(np.ceil((np.ptp(x)+.37)/step))
        return (np.arange(size+1)-size/2)*step+(x.min()+x.max())/2
    us,vs=extent(foot[:,0]),extent(foot[:,1])
    u,U,v,V=us[0],us[-1],vs[0],vs[-1]
    h = 4*step
    plane = np.array([gp(u,v),gp(U,v),gp(U,V),gp(u,V)])
    sides = np.array([gp(u,V,h),gp(u,v,h),gp(U,v,h)])
    corners = np.vstack([plane,sides,pts])
    lo = corners.min(0) - [.05,.05]
    hi = corners.max(0) + [.05,.05]
    lo[0] = min(lo[0],pts[1,0]-.365)
    hi[0] = max(hi[0],pts[2,0]+.31)
    hi[1] = max(hi[1],pts[0,1]+.23)
    W = 4.0
    H = W*(hi[1]-lo[1])/(hi[0]-lo[0])
    fig=plt.figure(figsize=(W,H))
    ax=fig.add_axes([0,0,1,1])
    ax.set_xlim(lo[0],hi[0])
    ax.set_ylim(lo[1],hi[1])
    ax.axis('off')
    unit=(hi[0]-lo[0])/(72*W)
    def line(a,b,color,lw,z,dash='-'):
        ax.plot([a[0],b[0]],[a[1],b[1]],lw=lw,ls=dash,color=color,zorder=z,solid_capstyle='round')
    def poly(data,color,z,alpha=1.):
        ax.add_patch(Polygon(data,closed=True,facecolor=color,alpha=alpha,edgecolor='none',zorder=z))
    def dot(p,radius,fill,z):
        ax.add_patch(Circle(p,radius*unit,fc=fill,ec='none',zorder=z))
    def label(p,text,fs,color,weight='normal',ha='center'):
        bg = '#f6f7fa' if text == 'Calm' else 'white'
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
    for (i,j),frac in zip(EDGES,[.49,.51,.675,.715,.49,.50]):
        mag=G[i,j]
        text=f'{mag:+.2f}'.replace('-','−')
        pos=pts[i]*(1-frac)+pts[j]*frac
        label(pos,text,9.3,PURPLE if i==0 else INK)
    offsets=[(0,14,'center'),(-11,1,'right'),(11,1,'left'),(11,-5,'left')]
    for i,(dx,dy,ha) in enumerate(offsets):
        color=PURPLE if i==0 else '#414a5a'
        dot(pts[i],6.4,'white',18)
        dot(pts[i],5.05,color,19)
        label(pts[i]+np.array([dx,dy])*unit,EMOTIONS[i],11,
              PURPLE if i==0 else INK,'bold',ha)
    return fig

def main():
    X,G = load()
    q = coords(X,G)
    with (HERE/'music_cosines_L24.csv').open('w',newline='') as f:
        out=csv.writer(f)
        out.writerow(['emotion_1','emotion_2','cosine_similarity','unit_tip_distance'])
        for i,j in EDGES:
            out.writerow([EMOTIONS[i],EMOTIONS[j],G[i,j],np.linalg.norm(q[i]-q[j])])
    fig = design(q,G)
    fig.savefig(HERE/(BASENAME+'.pdf'),metadata={'Title':'Cosine similarity of music-derived steering directions at layer 24 of Qwen2.5-Omni-3B'})
    fig.savefig(HERE/(BASENAME+'.png'),dpi=600,facecolor='white')
    plt.close(fig)
if __name__ == '__main__':
    main()

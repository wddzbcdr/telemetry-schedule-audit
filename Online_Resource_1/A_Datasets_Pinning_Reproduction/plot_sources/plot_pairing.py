from pathlib import Path
import pandas as pd,numpy as np
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/pairing_fig_cache')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2]
d=pd.read_csv(ROOT/'supplement/S6_anchor72_per_case.csv')
assert len(d)==3456 and d.case.nunique()==72
d=d[d.horizon=='short60']
pol=['rr16','hash16','balanced16','anchor16','threshold16','burst16p1','full']
labels=['Sorted','Hash','Balanced','Anchor fair','Anchor threshold','Burst 1','Full']
colors=['#888888','#7B91A9','#526475','#147D92','#D18B37','#A96E2D','#333333']
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,grid=plt.subplots(2,2,figsize=(10.8,8.0),layout='constrained');axes=grid.flat
a=d[d.minimum_pairs==3].groupby('policy').median(numeric_only=True)
x=np.arange(len(pol));w=.36
axes[0].bar(x-w/2,a.loc[pol,'finite_starved'],width=w,label='Zero joint values',color='#A5B3C4')
axes[0].bar(x+w/2,a.loc[pol,'finite_ge'],width=w,label='≥3 joint finite values',color='#147D92')
axes[0].set_xticks(x,labels,rotation=36,ha='right');axes[0].set_ylabel('Median metric count / case')
axes[0].set_title('A. Breadth and depth of acquisition',fontsize=11,fontweight='bold');axes[0].legend(frameon=False,fontsize=8)
for p,lab,col in zip(pol,labels,colors):
 g=d[d.policy==p].groupby('minimum_pairs')
 q=g.root_rank.count();r=g.root_rank.apply(lambda z:(1/z).fillna(0).mean())
 ls='--' if p in ['full','burst16p1'] else '-'
 axes[1].plot(q.index,q.values,'o',ls=ls,label=lab,color=col,lw=1.6)
 axes[2].plot(r.index,r.values,'o',ls=ls,label=lab,color=col,lw=1.6)
axes[1].set_ylabel('Root service rankable / 72');axes[1].set_title('B. Rankability vs numerical threshold',fontsize=11,fontweight='bold')
axes[2].set_ylabel('Mean reciprocal rank (absent = 0)');axes[2].set_title('C. Diagnostic rank vs threshold',fontsize=11,fontweight='bold')
for ax in [axes[1],axes[2]]:
 ax.set_xticks([3,5,10]);ax.set_xlabel('Minimum finite paired samples');ax.set_xlim(2.5,10.5)
 ax.grid(axis='y',alpha=.2)
axes[1].set_ylim(-2,76);axes[2].set_ylim(-.015,.5)
handles,lab=axes[2].get_legend_handles_labels();axes[3].axis('off');axes[3].legend(handles,lab,frameon=False,fontsize=11,loc='upper left',ncol=2);axes[3].text(.03,.42,'Same sorted anchor timestamps and cap:\nmedian 129 planned pair occurrences.\nThree-pair bound: 43 companion metrics.\nFair rotation disperses pairs; threshold\ncompletion concentrates them.\nNumerical eligibility is not reliability.',transform=axes[3].transAxes,fontsize=11,va='top')
fig.suptitle('Association audit: more paired metrics does not guarantee better ranking',fontsize=15,fontweight='bold')
for ext in ['png','pdf']: fig.savefig(ROOT/'figures'/f'Fig4.{ext}',dpi=190,bbox_inches='tight')

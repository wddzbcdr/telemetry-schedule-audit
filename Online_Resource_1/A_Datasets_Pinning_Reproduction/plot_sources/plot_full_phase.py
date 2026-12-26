from pathlib import Path
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/phase_fig_cache')
import pandas as pd,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2]
d=pd.read_csv(R/'supplement/S14_phase_paired.csv')
d=d[d.stratum=='all']
colors={'canonical':'#AA3742','carry_nozero':'#147D92','observed_only':'#596C80'}
labels={'canonical':'Carry + leading zero','carry_nozero':'Carry, no leading zero','observed_only':'Observed only'}
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,axes=plt.subplots(2,2,figsize=(10.3,6.5),layout='constrained',sharex=True)
for i,h in enumerate(['full','short60']):
 for j,k in enumerate(['fixed_rr0','same_rotation']):
  ax=axes[i,j]
  for m in colors:
   g=d[(d.horizon==h)&(d.kind==k)&(d['mode']==m)].sort_values('phase')
   assert len(g)==16
   ax.plot(g.phase,g.delta_AC1,marker='o',ms=4,color=colors[m],lw=1.3,label=labels[m])
  ax.axhline(0,color='#333',lw=.75,ls='--');ax.set_ylim(-10,5);ax.set_yticks([-10,-5,0,5]);ax.grid(axis='y',alpha=.2)
  ax.set_title(('Fixed stagger vs rotated burst' if j==0 else 'Matched stagger / burst rotation')+', '+('full' if i==0 else 'known-60s'),fontweight='bold',fontsize=10.5)
  if j==0:ax.set_ylabel('Stagger − burst correct cases / 90')
  if i==1:ax.set_xlabel('Zero-based phase r')
  ax.set_xticks(range(0,16,2))
axes[0,1].legend(frameon=False,fontsize=8,loc='lower right')
fig.suptitle('All 16 phases: initialization changes measured policy differences',fontsize=14,fontweight='bold')
for e in ['png','pdf']:fig.savefig(R/'figures'/f'SFig1_full_phase.{e}',dpi=180,bbox_inches='tight')

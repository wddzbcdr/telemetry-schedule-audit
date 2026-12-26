"""Reproduce main Fig.2 from the archived summary tables only."""
from pathlib import Path
import csv, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parents[2]
s=root/'supplement'
read=lambda p:list(csv.DictReader(open(s/p)))
cal=read('S22_calibration_summary.csv')
orig=read('S19_llm_summary.csv')
trim=read('S24_llm_complete_summary.csv')
c={(x['scope'],x['horizon'],x['mode'],x['policy']):int(x['AC1']) for x in cal}
o={(x['horizon'],x['method'],x['mode'],x['policy']):int(x['AC1']) for x in orig if x['stratum']=='all'}
t={(x['horizon'],x['method'],x['mode'],x['policy']):int(x['AC1']) for x in trim if x['stratum']=='all'}
labels=['Canonical','No initial\nzeros','Full-normal\noracle']
mods=['policy_canonical_pre','policy_nozero_pre','oracle_full_pre']
fig,ax=plt.subplots(1,2,figsize=(11.4,4.9),layout='constrained')
fig.suptitle('Conditional contrasts: calibration and terminal opportunity controls',fontweight='bold',fontsize=15)
x=np.arange(3);width=.35
for j,(scope,label,color) in enumerate([('disk_socket','DISK/SOCKET (n=90)','#087d9b'),('cpu_delay','CPU/DELAY (n=72)','#bf6f1b')]):
 vals=[c[scope,'full',m,'rr16']-c[scope,'full',m,'burst16p1'] for m in mods]
 bars=ax[0].bar(x+(j-.5)*width,vals,width,label=label,color=color)
 ax[0].bar_label(bars,labels=[f'{v:+d}' if v else '0' for v in vals],padding=3,fontsize=10)
ax[0].set_title('A. Fixed post samples per policy; common catalog',fontweight='bold',fontsize=12)
ax[0].set_xticks(x,labels)
ax[0].set_ylabel('RR16 − burst phase 1\nnet additional correct top-one cases')
ax[0].set_ylim(-10,4)
ax[0].axhline(0,c='#444',lw=.8)
ax[0].legend(loc='lower right',fontsize=9,frameon=False)
lm=['canonical','carry_nozero','observed_only']
offsets=[-.21,0,.21];markers=['o','s','D']
for k,m in enumerate(lm):
 old=o['full','nsigma',m,'rr4']-o['full','nsigma',m,'burst4p1']
 equal=t['full','nsigma',m,'rr4r0']-t['full','nsigma',m,'burst4p1']
 matching=[t['full','nsigma',m,'rr4r'+str(j)]-t['full','nsigma',m,'burst4p'+str(j)] for j in range(4)]
 ax[1].scatter(k+offsets[0],old,c='#bf6f1b',marker='o',s=65,label='Original window RR0 vs burst1' if k==0 else None,zorder=3)
 ax[1].scatter(k+offsets[1],equal,c='#087d9b',marker='s',s=65,label='Complete blocks RR0 vs burst1' if k==0 else None,zorder=3)
 ax[1].vlines(k+offsets[2],min(matching),max(matching),colors='#667085',lw=2,label='Four matched rotations, range + mean' if k==0 else None)
 ax[1].scatter(k+offsets[2],np.mean(matching),c='#667085',marker='D',s=45,zorder=3)
 ax[1].annotate(f'{old:+d}',(k+offsets[0],old),xytext=(0,6),textcoords='offset points',ha='center',fontsize=9)
 ax[1].annotate(f'{equal:+d}',(k+offsets[1],equal),xytext=(0,7),textcoords='offset points',ha='center',fontsize=9)
ax[1].set_title('B. LLM inference (n=120): endpoint and phase',fontweight='bold',fontsize=12)
ax[1].set_xticks(x,['Canonical','No initial\nzeros','Observed\nonly'])
ax[1].set_ylabel('Stagger4 − burst4\nnet additional correct target-pod cases')
ax[1].set_ylim(-13,21);ax[1].set_xlim(-.45,2.45);ax[1].axhline(0,c='#444',lw=.8)
ax[1].legend(loc='upper right',fontsize=8.8,frameon=True,facecolor='white')
for a in ax:
 a.grid(axis='y',alpha=.18);a.spines[['top','right']].set_visible(False);a.set_axisbelow(True)
fig.savefig(root/'figures/FigCalibrationLLM.png',dpi=250)
fig.savefig(root/'figures/FigCalibrationLLM.pdf',bbox_inches='tight')

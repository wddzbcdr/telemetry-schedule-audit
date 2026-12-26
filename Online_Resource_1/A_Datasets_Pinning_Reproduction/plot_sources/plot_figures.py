"""Reproducible publication working figures; derived verified public benchmark aggregates only."""
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/rca_fign_cache')
import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
ROOT=Path(__file__).resolve().parent
R=json.load(open(ROOT/'rca_summary.json')); E=json.load(open(ROOT/'emission_summary.json'))
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':170,'pdf.fonttype':42,'font.family':'DejaVu Sans'})
colors={'full':'#526475','rr16':'#147D92','burst16p1':'#D18B37','burst16p8':'#9D632A'}
labels={'full':'Full','rr16':'Stagger 16','burst16p1':'Burst phase 1','burst16p8':'Burst phase 8'}
pol=list(colors); groups=[('full','nsigma'),('short60','nsigma'),('full','baro'),('short60','baro')]
fig,axes=plt.subplots(1,2,figsize=(11.1,4.1),layout='constrained')
x=np.arange(4); wid=.18
for j,p in enumerate(pol):
 vals=[R['groups'][f'{h}|{m}|{p}'] for h,m in groups]
 bars=axes[0].bar(x+(j-1.5)*wid,[v['AC1']/90*100 for v in vals],width=wid,color=colors[p],label=labels[p])
 axes[0].bar_label(bars,labels=[str(v['AC1']) for v in vals],fontsize=8,padding=2)
 axes[1].bar(x+(j-1.5)*wid,[v['MRR'] for v in vals],width=wid,color=colors[p],label=labels[p])
for ax in axes:
 ax.set_xticks(x,['N-sigma\nfull','N-sigma\n60 s','BARO\nfull','BARO\n60 s']); ax.grid(axis='y',alpha=.17);ax.set_axisbelow(True)
axes[0].set(ylabel='Top-1 correct (%)',ylim=(0,105),title='A. True-root service accuracy (labels = cases / 90)'); axes[1].set(ylabel='Mean reciprocal rank',ylim=(0,1.04),title='B. Root ranking quality'); fig.legend(*axes[1].get_legend_handles_labels(),loc='outside lower center',ncol=4,frameon=False,fontsize=9)
fig.suptitle('Matched opportunity schedules: 90 previously unused RCAEval cases',fontsize=13,fontweight='bold');
for ext in ['png','pdf']: fig.savefig(ROOT/f'figure1-ranking.{ext}',bbox_inches='tight')
plt.close(fig)
# Grouped directional contrast. Report differences of exact correct-case counts, not independent observations.
strata=[(s,f) for s in ['ob','ss','tt'] for f in ['disk','socket']]; G=R['system_fault_groups']; mat=np.array([[G[f'{s}|{f}|{h}|{m}|rr16']['AC1']-G[f'{s}|{f}|{h}|{m}|burst16p1']['AC1'] for h,m in groups] for s,f in strata]); mx=max(1,np.abs(mat).max())
fig,ax=plt.subplots(figsize=(7.5,4.95),layout='constrained'); im=ax.imshow(mat,cmap='RdBu',norm=TwoSlopeNorm(vmin=-mx,vcenter=0,vmax=mx),aspect='auto');
for i in range(len(strata)):
 for j in range(len(groups)):
  ax.text(j,i,f'{mat[i,j]:+d}' if mat[i,j] else '0',ha='center',va='center',color='white' if abs(mat[i,j])>=.65*mx else '#222222',fontweight='bold')
ax.set_yticks(range(6),[f'{s.upper()} {f.upper()}' for s,f in strata]);ax.set_xticks(range(4),['N-sigma\nfull','N-sigma\n60 s','BARO\nfull','BARO\n60 s']);ax.set_title('Stagger minus burst phase 1: paired top-1 count contrast\n15 test cases per system × fault cell',fontweight='bold'); fig.colorbar(im,ax=ax,label='Additional correct cases (RR - burst)');
for ext in ['png','pdf']: fig.savefig(ROOT/f'figure2-grouped.{ext}',bbox_inches='tight')
plt.close(fig)
# Physical local emission: each dot actual repetition, request bytes includes application headers, scaled-time arrival bins.
fig,axes=plt.subplots(1,2,figsize=(10.5,4.6),layout='constrained'); xc=np.arange(3); systems=['ob','ss','tt'];
for j,p in enumerate(['rr16','burst16p1','burst16p8']):
 for i,s in enumerate(systems):
  subset=[v for v in E if v['case'].startswith('re2'+s+'_') and v['policy']==p]; ref=[v for v in E if v['case'].startswith('re2'+s+'_') and v['policy']=='burst16p1']; refb=np.mean([v['http'] for v in ref]);
  xx=i+(j-1)*.21; xx2=np.linspace(xx-.025,xx+.025,len(subset)); vals=[v['http']/refb for v in subset]; peak=[v['peak_actual_arrival_records'] for v in subset];
  axes[0].scatter(xx2,vals,color=colors[p],s=35,label=labels[p] if i==0 else None); axes[0].plot([xx-.06,xx+.06],[np.mean(vals)]*2,color=colors[p],lw=1.5); axes[1].scatter(xx2,peak,color=colors[p],s=35,label=labels[p] if i==0 else None);axes[1].plot([xx-.06,xx+.06],[np.mean(peak)]*2,color=colors[p],lw=1.5)
for ax in axes:
 ax.set_xticks(xc,['Online\nBoutique','Sock\nShop','Train\nTicket']);ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
axes[0].axhline(1,color='#777',lw=1,ls=':');axes[0].set(ylabel='Request bytes / phase-1 burst bytes',title='A. Actual application HTTP bytes',ylim=(.85,1.9)); axes[1].set(ylabel='Records per 10 ms actual arrival bin',title='B. Realized peak (two repeats per policy)');axes[1].set_yscale('log');axes[1].legend(frameon=False,fontsize=8,loc='upper left');
fig.suptitle('Real loopback emission: matched opportunities, different batching costs',fontsize=13,fontweight='bold');
for ext in ['png','pdf']: fig.savefig(ROOT/f'figure3-http-emission.{ext}',bbox_inches='tight')
plt.close(fig)

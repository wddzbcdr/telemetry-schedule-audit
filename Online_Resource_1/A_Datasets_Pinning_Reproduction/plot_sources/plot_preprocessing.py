import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/rca_fign_cache')
from pathlib import Path
from matplotlib.ticker import MaxNLocator
import pandas as pd
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
A=pd.read_csv(ROOT/'imputation90_summary.csv'); B=pd.read_csv(ROOT/'imputation72_summary.csv'); C=pd.read_csv(ROOT/'burn16_summary.csv')
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':170,'pdf.fonttype':42})
mode=['canonical','carry_nozero','observed_only']; ml=['Canonical\ncarry, then zero','Carry, no\ninitial zeros','Observed\nonly'];
fig,axes=plt.subplots(2,2,figsize=(10.8,7.2),layout='constrained')
for j,h in enumerate(['full','short60']):
 for i,(df,policies,n) in enumerate([(A,['rr16','burst16p1'],90),(B,['balanced16','rr16'],72)]):
  ax=axes[j,i]; colors=['#147D92','#D18B37'] if i==0 else ['#147D92','#526475']; labs=['Stagger16','Burst phase 1'] if i==0 else ['Service balanced','Sorted stagger'];x=np.arange(3+(i==1));
  series=[]
  for k,p in enumerate(policies):
   rows=df[(df.method=='nsigma')&(df.horizon==h)&(df.policy==p)&(df.stratum=='all')].set_index('mode'); vals=[int(rows.loc[m,'AC1']) for m in mode];
   if i==1: vals.append(int(C[(C.method=='nsigma')&(C.horizon==h)&(C.policy==p)&(C.stratum=='all')]['AC1_burn'].iloc[0]));
   ax.plot(x,vals,marker='o',ms=7,color=colors[k],lw=1.7,ls="--",label=labs[k]);
   series.append(vals)
  for k,vals in enumerate(series):
   for q,(xx,y) in enumerate(zip(x,vals)):
    dy=9 if y>series[1-k][q] or (y==series[1-k][q] and k==0) else -13
    ax.annotate(str(y),(xx,y),xytext=(0,dy),textcoords='offset points',ha='center',fontsize=9,color=colors[k])
  ax.yaxis.set_major_locator(MaxNLocator(integer=True,nbins=6));
  ax.set_xticks(x,ml+(['Common\nburn 16s'] if i==1 else []));ax.set_ylim((68,90) if i==0 else (52,72)); ax.set_ylabel(f'Correct top-1 cases / {n}');ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True);ax.legend(frameon=False,fontsize=8,loc='lower left');
  ax.set_title(f'{"ABCD"[2*j+i]}. {n}-case {"paired phase" if i==0 else "paired ordering"}, {"full" if h=="full" else "known 60 s"}',fontweight='bold',fontsize=11)
fig.suptitle('N-sigma: apparent scheduling advantage is sensitive to preprocessing',fontweight='bold',fontsize=14)
for e in ['png','pdf']: fig.savefig(ROOT/f'figure4-preprocessing-sensitivity.{e}',bbox_inches='tight')

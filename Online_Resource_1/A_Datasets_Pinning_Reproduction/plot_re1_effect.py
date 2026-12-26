from pathlib import Path
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent
b=pd.read_csv(R/'S44_grouped_bootstrap_grand.csv');s=pd.read_csv(R/'S44_system_sensitivity_grand.csv');f=b[(b.method=='nsigma')&(b.branch=='fixed_actual')&(b.pair=='rr16__burst16p1')];g=s[(s.method=='nsigma')&(s.branch=='fixed_actual')&(s.pair=='rr16__burst16p1')&(s.horizon=='full')&(s.region=='system_only')].set_index('system').loc[['ob','ss','tt']]
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.titlesize':10,'figure.dpi':180,'font.family':'DejaVu Sans'})
fig,ax=plt.subplots(1,2,figsize=(7.1,3.3),gridspec_kw={'width_ratios':[1.08,1]});colors=['#315c84','#b46a26'];
for i,mode in enumerate(['canonical_delta','nozero_delta']):
 vals=f[f.contrast==mode].set_index('horizon').loc[['full','short60']];y=vals.proportion_difference.to_numpy()*100;lo=vals.bootstrap_lo.to_numpy()*100;hi=vals.bootstrap_hi.to_numpy()*100;x=np.arange(2)+(i-.5)*.26;ax[0].errorbar(x,y,yerr=[y-lo,hi-y],fmt='o',color=colors[i],capsize=4,linewidth=1.7,label=['Carry + initial zero','Missing prefix retained'][i]);
ax[0].axhline(0,color='#777',lw=.8);ax[0].set_xticks([0,1],['Full window','First 60 s']);ax[0].set_ylabel('RR16 − burst phase 1 (percentage points)');ax[0].set_title('A. All 375 cases, fixed actual post data',loc='left');handles,labels=ax[0].get_legend_handles_labels();fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.5,1.02),ncol=2,fontsize=8,frameon=False)
x=np.arange(3);w=.32
for i,k in enumerate(['canonical_delta','nozero_delta']):
 ax[1].bar(x+(i-.5)*w,g[k],width=w,color=colors[i],label=['Carry + initial zero','Missing prefix retained'][i]);
 for xx,v in zip(x+(i-.5)*w,g[k]):ax[1].text(xx,v+(.7 if v>=0 else -.8),f'{int(v):+d}',ha='center',va='bottom' if v>=0 else 'top',fontsize=8)
ax[1].axhline(0,color='#777',lw=.8);ax[1].set_xticks(x,['Online\nBoutique','Sock\nShop','Train\nTicket']);ax[1].set_ylim(-35,10);ax[1].set_ylabel('Correct cases: RR16 − burst (n=125)');ax[1].set_title('B. Full-window heterogeneity',loc='left');
fig.text(.5,.01,'Fixed 4-policy × 4-representation grand candidate catalog. Intervals are grouped descriptive resamples, not field-population estimates.',ha='center',fontsize=7,color='#444');fig.tight_layout(rect=(0,.045,1,.92));fig.savefig(R/'S44_re1_effect.png',dpi=300,bbox_inches='tight',facecolor='white');fig.savefig(R/'S44_re1_effect.pdf',bbox_inches='tight',facecolor='white')

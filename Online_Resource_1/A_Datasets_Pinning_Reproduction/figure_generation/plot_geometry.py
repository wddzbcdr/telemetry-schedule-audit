from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent
s=json.load(open(R/'data'/'input_audit90_summary.json'))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(1,2,figsize=(9.2,3.7),gridspec_kw={'width_ratios':[1.1,1]})
x=np.arange(3);w=.32
for i,(policy,c,l) in enumerate([('rr16','#266c9d','RR16'),('burst16p1','#d07b2c','Burst phase 1')]):
    counts=[s[f'{g}|{policy}|canonical']['numeric_rank_deficient'] for g in ['ob','ss','tt']]
    b=ax[0].bar(x+(i-.5)*w,counts,w,color=c,label=l)
    ax[0].bar_label(b,fmt='%d',padding=2)
ax[0].set(ylim=(0,35),xticks=x,xticklabels=['Online\nBoutique','Sock\nShop','Train\nTicket'],ylabel='Numerically rank-deficient cases / 30')
fig.legend(handles=ax[0].containers,labels=['RR16','Burst phase 1'],loc='upper center',bbox_to_anchor=(0.5,0.91),ncol=2,frameon=False,fontsize=9);ax[0].set_title('A  Correlation rank deficiency',loc='left',fontweight='bold')
for i,(policy,c,l) in enumerate([('rr16','#266c9d','Stagger'),('burst16p1','#d07b2c','Synchronized')]):
    g=s[f'all|{policy}|canonical'];lo=g['distinct_dense_rows_min'];hi=g['distinct_dense_rows_max']
    ax[1].plot([lo,hi],[i,i],'-o',lw=4,color=c,markersize=7);ax[1].text((lo+hi)/2,i-.22,f'{lo}–{hi}',ha='center',color=c,fontweight='bold')
ax[1].set(xlim=(0,1510),yticks=[0,1],yticklabels=['RR16','Burst phase 1'],ylim=(1.65,-.65),xlabel='Distinct dense row vectors (of 1,440)')
ax[1].axvline(1440,ls='--',color='gray',lw=.8)
ax[1].set_title('B  Temporal repetition after carry',loc='left',fontweight='bold')
fig.suptitle('Matched opportunities do not ensure equivalent multivariate input geometry',fontsize=12,fontweight='bold')
fig.subplots_adjust(left=.09,right=.97,top=.77,bottom=.23,wspace=.6)
fig.text(.09,.035,'Canonical official preprocessing; 90 existing RE2 cases. Numerical rank uses an explicit SVD tolerance.\nIn all 30 TrainTicket burst cases, distinct-row count alone guarantees rank deficiency; not graph accuracy.',fontsize=8.3)
fig.savefig(R/'Figure_5_input_geometry_optional.pdf',bbox_inches='tight');fig.savefig(R/'Figure_5_input_geometry_optional.png',dpi=240,bbox_inches='tight')

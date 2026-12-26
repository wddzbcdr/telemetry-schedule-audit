import pathlib,csv,sys,os
os.environ.setdefault('MPLCONFIGDIR','/tmp/research_matplot')
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
root=pathlib.Path(sys.argv[1]);cal=list(csv.DictReader(open(root/'rca_calibration_oracle162_v1/between_masks.csv')));warm=list(csv.DictReader(open(root/'rca_warm_state162_v1/paired_policy_summary.csv')))
def a(scope,mode):return int(next(r['delta_AC1'] for r in cal if r['scope']==scope and r['horizon']=='full' and r['mode']==mode and r['comparison']=='rr16_vs_burst16p1'))
def w(scope,pa,pb,state,horizon):return int(next(r['delta_AC1'] for r in warm if r['scope']==scope and r['a_policy']==pa and r['b_policy']==pb and r['state']==state and r['horizon']==horizon and r['mode']=='canonical' and r['eligibility']=='all_common_'))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(1,2,figsize=(9.1,4.0),gridspec_kw={'width_ratios':[1,1.15]});colors=['#2b6ca3','#c45a10','#4e7b55'];modes=['policy_canonical_pre','oracle_full_pre','policy_nozero_pre'];labels=['Policy\ncanonical','Common dense\nnormal oracle','Policy fit\nwithout zero']
x=np.arange(3);bw=.31
for i,(scope,n,name) in enumerate([('disk_socket',90,'90 DISK/SOCKET'),('cpu_delay',72,'72 CPU/DELAY')]):
 v=[a(scope,m) for m in modes]
 b=ax[0].bar(x+(i-.5)*bw,v,bw,color=colors[i],label=name)
 for j,bj in enumerate(b):ax[0].text(bj.get_x()+bj.get_width()/2,v[j]+(.3 if v[j]>=0 else -.3),f'{v[j]:+d}',ha='center',va='bottom' if v[j]>=0 else 'top',fontsize=9)
ax[0].axhline(0,color='black',lw=.8);ax[0].set_xticks(x,labels);ax[0].set_ylabel('Paired correct-case count difference');ax[0].set_title('A. Fixed actual post data within policy\nRR16 minus phase 1, full windows',loc='left',weight='bold');ax[0].set_ylim(-11,4);ax[0].legend(frameon=False,fontsize=8,loc='upper left');ax[0].grid(axis='y',alpha=.2)
contr=[('disk_socket','rr16','burst16p1','90: RR–phase 1'),('cpu_delay','rr16','burst16p1','72: RR–phase 1'),('cpu_delay','balanced16','rr16','72: balanced–RR')]
ys=np.arange(3)
for j,(scope,pa,pb,name) in enumerate(contr):
 cold=w(scope,pa,pb,'cold','full');hot=w(scope,pa,pb,'warm','full')
 ax[1].plot([cold,hot],[j,j],color='#777',lw=2,zorder=1);ax[1].scatter(cold,j,c=colors[0],s=65,zorder=2,label='Cold reset' if j==0 else None);ax[1].scatter(hot,j,c=colors[1],s=65,zorder=2,label='Legal pre-roll' if j==0 else None)
 ax[1].text(cold,j-.22,f'{cold:+d}',ha='center',color=colors[0],weight='bold');ax[1].text(hot,j+.28,f'{hot:+d}',ha='center',color=colors[1],weight='bold')
ax[1].set_yticks(ys,[c[-1] for c in contr]);ax[1].set_ylim(2.5,-.5);ax[1].axvline(0,color='black',lw=.8,ls='--');ax[1].set_xlim(-14,17);ax[1].set_xlabel('Paired correct-case count difference');ax[1].set_title('B. Fixed scored window / selected data\nCommon catalog after state reset vs pre-roll',loc='left',weight='bold');ax[1].legend(frameon=False,fontsize=8,loc='upper right');ax[1].grid(axis='x',alpha=.2)
fig.subplots_adjust(left=.10,right=.98,top=.80,bottom=.27,wspace=.64)
fig.text(.10,.045,'A: dense-normal calibration is an explanatory oracle, not a deployable reduced-budget policy.\nB: source observations are identical; some reconstructed post representations still differ. Each count is paired within a fixed cohort.',fontsize=8.5,color='#333333')
p=pathlib.Path(sys.argv[2]);fig.savefig(p.with_suffix('.png'),dpi=300,bbox_inches='tight');fig.savefig(p.with_suffix('.pdf'),bbox_inches='tight')
print('Calibration contrasts',[[a(q,m) for m in modes] for q in ['disk_socket','cpu_delay']]);print('warm contrasts',[[w(q,a,b,t,'full') for t in ['cold','warm']] for q,a,b,_ in contr])

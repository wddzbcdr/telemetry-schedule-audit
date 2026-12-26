import json,pathlib,sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
src=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);x=json.loads(src.read_text());v=x['variance_x_score'];
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':10})
fig,ax=plt.subplots(1,2,figsize=(10,4.5),gridspec_kw={'width_ratios':[1,1.05]})
q=np.linspace(.01,.5,160);r=1-q
for ratio,c in [(0,'#6b7280'),(.75,'#3182bd'),(1.5,'#d95f02'),(4,'#7f3b08')]:
 y=r+r*q*ratio**2
 ax[0].plot(q,y,lw=2,label=fr'$|\mu|/\sigma={ratio:g}$',color=c)
ax[0].axhline(1,color='black',lw=1,ls='--');ax[0].set_xlabel('Unobserved prefix fraction');ax[0].set_ylabel('Variance ratio, zero-filled / no-zero');ax[0].set_title('A. Exact moment identity\n(theoretical illustration)',loc='left',weight='bold',fontsize=11);ax[0].legend(frameon=False,fontsize=9,loc='upper left');ax[0].grid(axis='y',alpha=.18)
labels=['Variance increased','Variance decreased'];cats=[('increase','decrease'),('decrease','increase')];inc=[v['increase|increase'],v['decrease|increase']];dec=[v['increase|decrease'],0];total=np.array(inc)+np.array(dec);lo=np.array(dec)/total*100;hi=np.array(inc)/total*100
bars=ax[1].barh(labels,lo,color='#3182bd',label='Actual max score decreased');ax[1].barh(labels,hi,left=lo,color='#d95f02',label='Actual max score increased');
for i,(a,b) in enumerate(zip(dec,inc)):
 if a:ax[1].text(lo[i]/2,i,f'{a:,}',ha='center',va='center',color='white',fontweight='bold',fontsize=9)
 if b:
  if hi[i]<15: ax[1].annotate(f'{b:,}',xy=(lo[i]+hi[i]/2,i),xytext=(lo[i]+hi[i]/2,i-.42),ha='center',va='center',color='#222222',fontsize=8,fontweight='bold',arrowprops=dict(arrowstyle='-',color='#222222',lw=.8))
  else: ax[1].text(lo[i]+hi[i]/2,i,f'{b:,}',ha='center',va='center',color='white',fontweight='bold',fontsize=9)
ax[1].set_ylim(1.5,-.7);ax[1].set_xlim(0,100);ax[1].set_xlabel('Share within variance direction (%)');ax[1].set_title('B. Actual fixed-post score direction\n(67,722 case-policy-metric records)',loc='left',weight='bold',fontsize=11);ax[1].legend(frameon=False,fontsize=8,loc='lower center',bbox_to_anchor=(.5,-.35),ncol=1);ax[1].grid(axis='x',alpha=.18)
fig.subplots_adjust(left=.10,right=.98,top=.82,bottom=.29,wspace=.57)
fig.text(.10,.045,'A: illustration for nonzero true SD; B: shared candidate catalog with positive missing prefixes.\nActual scores retain the near-constant numerical guard. Records reuse cases, policies and metrics; not independent incidents.',fontsize=9,color='#333333')
fig.savefig(out.with_suffix('.png'),dpi=300,bbox_inches='tight');fig.savefig(out.with_suffix('.pdf'),bbox_inches='tight')

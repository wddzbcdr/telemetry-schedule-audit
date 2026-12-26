"""Deterministic, data-derived mechanism illustration. Selected failure, not population evidence."""
from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
R=Path(__file__).resolve().parent
case='re2tt_ts-route-service_socket_3'
source=R/'source'/case
a=pd.read_parquet(source/'metrics.parquet').set_index('time')
a=a.reindex(range(int(a.index.min()),int(a.index.max())+1))
t=np.arange(len(a)); k=len(a.columns); c=k//16; order=np.argsort(a.columns.to_numpy(),kind='stable')
rr=np.zeros((len(a),k),bool);rr[t[:,None],order[(t[:,None]*c+np.arange(c))%k]]=True
burst=np.zeros_like(rr); bt=t[t%16==1];burst[bt[:,None],order[((bt//16)[:,None]*16*c+np.arange(16*c))%k]]=True
n=len(t)//16*16;assert np.array_equal(rr[:n].reshape(-1,16,k).sum(1),burst[:n].reshape(-1,16,k).sum(1))
tab=pd.read_csv(R/'data/metric_peaks.csv')
sub=tab[(tab.case==case)&(tab.policy=='rr16')]
target=sub[sub.is_policy_best_target].iloc[0]; other=sub[sub.is_policy_best_other].iloc[0]
j=a.columns.get_loc(target.metric); values=a.iloc[:,j].to_numpy(); selected=rr[:,j]&np.isfinite(values)
carry=pd.Series(np.where(selected,values,np.nan)).ffill();zero=carry.fillna(0)
inject=int((source/'inject_time.txt').read_text())-int(a.index.min())
assert np.isclose(zero.iloc[:inject].std(ddof=0),target.normal_dense_scale)
assert np.isclose(carry.iloc[:inject].std(ddof=0),target.normal_no_leading_scale)
assert np.isclose(np.max(values[inject:][selected[inject:]]),target.post_observed_max)
first=int(np.flatnonzero(selected)[0]);assert first==11
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig=plt.figure(figsize=(6.5,4.8)); g=fig.add_gridspec(2,2,height_ratios=[1,1.12],width_ratios=[1.05,1.3]); ax=[fig.add_subplot(g[0,0]),fig.add_subplot(g[0,1]),fig.add_subplot(g[1,:])]
# A: representative two first steps' group is selected schedule, not arbitrary synthetic scores
# show target and one early selected key, using actual masks
j2=order[0]
for yi,(name,mask) in enumerate([('Stagger: early key',rr[:,j2]),('Stagger: target',rr[:,j]),('Burst: early key',burst[:,j2]),('Burst: target',burst[:,j])]):
    ax[0].scatter(np.where(mask[:16])[0],np.full(mask[:16].sum(),yi),s=35,marker='s',color='#226b9d' if yi<2 else '#d47a26')
ax[0].set(yticks=range(4),yticklabels=['Stagger: early key','Stagger: target','Burst: early key','Burst: target'],xticks=[0,4,8,12,15],xlabel='Native step within first block',xlim=(-.6,15.6),ylim=(3.6,-.6))
ax[0].grid(axis='x',alpha=.2); ax[0].set_title('A   Matched opportunities',loc='left',fontweight='bold')

# B: first observed real target values, no data until first observation
x=np.arange(33);ax[1].step(x,zero.iloc[:33]*1000,where='post',color='#b64739',lw=2,label='Carry + initial zero')
ax[1].step(x,carry.iloc[:33]*1000,where='post',color='#226b9d',lw=2,ls='--',label='Carry, prefix missing')
obs=x[selected[:33]]; ax[1].scatter(obs,values[obs]*1000,color='#173a55',zorder=4,s=34,label='Actual acquisition')
ax[1].axvspan(0,first,alpha=.12,color='#b64739');ax[1].annotate('11 missing\nsteps',xy=(4.8,.28),ha='center',fontsize=7.6)
ax[1].set(xlabel='Seconds since trace start',ylabel='Target latency (ms)',xlim=(0,32),ylim=(-.08,3.75));ax[1].set_title('B   Initialization changes baseline',loc='left',fontweight='bold')
ax[1].legend(fontsize=6.5,frameon=False,loc='lower right')

# C scores actual on identical RR acquisition data
x=np.arange(2);w=.34
yv=[target.peak_score,target.post_score_no_leading_zero]; ov=[other.peak_score,other.post_score_no_leading_zero]
ax[2].plot(x-.07,yv,'o-',lw=1.4,ms=8,label='Target service',color='#226b9d')
ax[2].plot(x+.07,ov,'s--',lw=1.4,ms=7,label='Competing service',color='#d47a26')
ax[2].set_yscale('log');ax[2].set_ylim(80,3500);ax[2].set_xticks(x,['Initial zero','Prefix missing']);ax[2].set_ylabel('Signed max score (log scale)');ax[2].set_title('C   Same post maximum, rank flips',loc='left',fontweight='bold')
for xx,yy in [(x-.07,yv),(x+.07,ov)]:
    for xi,yi in zip(xx,yy):ax[2].text(xi,yi*1.12,f'{yi:.0f}',ha='center',fontsize=9)
ax[2].set_xlim(-.35,1.35)
ax[2].legend(fontsize=8,frameon=False,loc='upper left')

fig.subplots_adjust(left=.17,right=.98,bottom=.11,top=.88,wspace=.48,hspace=.65)
fig.suptitle('Trace-boundary initialization and diagnosis',fontsize=12,weight='bold',y=.99)
fig.savefig(R/'Figure_1.pdf',bbox_inches='tight')
fig.savefig(R/'Figure_1.png',dpi=300,bbox_inches='tight')
print(case,target.metric,first,'SD',target.normal_dense_scale,target.normal_no_leading_scale,'post',target.post_observed_max)

"""Figure 6. Run: python plot_phases.py OUTPUT_DIRECTORY. Source: results/phases.csv."""
from pathlib import Path
import csv,sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
plt.rcParams.update({'pdf.fonttype':42,'font.family':'DejaVu Sans','font.size':9.5,'axes.unicode_minus':True})
src=Path(__file__).resolve().parent/'results'/'phases.csv'
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
with src.open() as f:data=list(csv.DictReader(f))
fig,axs=plt.subplots(2,1,figsize=(7.7,4.12),sharex=True)
fig.subplots_adjust(left=.106,right=.985,top=.828,bottom=.181,hspace=.53)
palette=['#155783','#B04826']
for i,(ax,co,lbl) in enumerate(zip(axs,['re2','eadro_sn'],['a   RE2 memory and packet loss (90 cases)','b   SocialNetwork (36 cases)'])):
    ax.set_title(lbl,loc='left',fontsize=10,fontweight='bold',pad=4)
    ax.set(xlim=(-.6,15.6),ylim=(-22,22),yticks=[-20,-10,0,10,20],xticks=range(16))
    ax.set_axisbelow(True);ax.grid(axis='y',lw=.5,color='#d3dce4')
    ax.axhspan(-5,5,color='#e1efe5',zorder=0);ax.axhline(0,lw=.7,color='#647770')
    for j,(rep,m) in enumerate(zip(['zero','nozero'],['o','D'])):
        v={int(r['rotation']):float(r['pp']) for r in data if r['cohort']==co and r['receiver']=='ample' and r['initial']==rep}
        if set(v)!=set(range(16)):raise ValueError('Missing phase')
        ax.scatter([k+(.10 if j else -.10) for k in v],list(v.values()),s=22 if not j else 19,marker=m,edgecolors=palette[j],facecolors='white' if j else palette[j],linewidths=1.15,zorder=4)
    for edge in ['top','right','left']:ax.spines[edge].set_visible(False)
    ax.spines['bottom'].set_color('#A1B1BD');ax.tick_params(axis='both',length=2,pad=3)
fig.text(.017,.503,'A − B (percentage points)',rotation=90,va='center',fontsize=10)
axs[1].set_xlabel('Global rotation r',fontsize=10)
fig.legend(handles=[Line2D([],[],marker='o',color=palette[0],linestyle='',label='Initial zeros'),Line2D([],[],marker='D',color=palette[1],mfc='white',linestyle='',label='Initial gaps left missing'),Patch(facecolor='#e1efe5',label='±5 points')],loc='upper center',ncol=3,frameon=False,bbox_to_anchor=(.53,1.00),handletextpad=.4)
fig.savefig(out/'Figure_6.pdf',metadata={'CreationDate':None,'ModDate':None,'Title':'Phase-specific contrasts under complete delivery'})
fig.savefig(out/'Figure_6.png',dpi=300)

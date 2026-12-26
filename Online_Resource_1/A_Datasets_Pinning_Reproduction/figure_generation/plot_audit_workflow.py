from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
R=Path(__file__).resolve().parent
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(8.5,7.6));ax.set(xlim=(0,10),ylim=(0,10));ax.axis('off')
def box(x,y,w,h,title,body,c='#eff5fa',e='#2f5f83',titlefs=11,bodyfs=9.4):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.035,rounding_size=0.095',facecolor=c,edgecolor=e,linewidth=1.15))
    ax.text(x+w/2,y+h-.20,title,ha='center',va='top',fontsize=titlefs,fontweight='bold',color='#17384c')
    ax.text(x+w/2,y+h-.53,body,ha='center',va='top',fontsize=bodyfs,color='#24323b',linespacing=1.27)
def ar(x,y,x2,y2):ax.add_patch(FancyArrowPatch((x,y),(x2,y2),arrowstyle='-|>',mutation_scale=13,lw=1.2,color='#596b73'))
ax.text(5,9.68,'Paired audit for telemetry-policy evaluation',ha='center',fontsize=15.5,fontweight='bold',color='#193748')
box(.45,8.28,9.1,1.0,'1  Freeze the evaluation question','Pinned traces, case labels, key catalog, scoring horizon, phase and practical margin')
ar(5,8.26,5,8.05)
box(.45,6.93,9.1,1.1,'2  Verify paired acquisition support','Match complete-block key opportunities; record finite observations, per-bin peak,\nsource availability, deadlines and physical grouping separately')
ar(5,6.91,5,6.70)
box(.45,5.26,9.1,1.42,'3  Cross initialization controls within each fixed policy','Canonical carry + zero; carry with missing prefix; observed-only (if supported);\nlegal pre-roll on identical scored window. For calibration isolation, use a common\neligible catalog and fixed actual post observations; report candidate attrition.')
ar(5,5.24,5,5.03)
box(.45,3.79,9.1,1.22,'4  Run supported rankers and retain all outcomes','Report paired gains/losses, ranks, failures, empty results and group uncertainty;\nstate unsupported missing-value inputs explicitly. Do not substitute fallback ranks.')
ar(5,3.77,5,3.54)
box(.45,2.36,9.1,1.16,'5  Evaluate prespecified decision gate','Do support checks pass, and do paired uncertainty intervals clear the\npredefined practical margin in the same direction across required controls?')
ar(5,2.34,2.70,1.74);ar(5,2.34,7.30,1.74)
box(.45,.37,4.5,1.34,'YES: consistent advantage','Report a conditional advantage only\nfor the tested methods, cases and controls.\nIndependently validate physical cost.',c='#e7f3ec',e='#3c7859',titlefs=10.6,bodyfs=9)
box(5.05,.37,4.5,1.34,'NO / INCOMPLETE: qualify','Report reversal, sensitivity, insufficient\nsupport or inconclusive comparison.\nDo not select a universally superior policy.',c='#fff1e5',e='#a86a36',titlefs=10.6,bodyfs=9)
fig.subplots_adjust(left=.04,right=.96,top=.98,bottom=.03)
fig.savefig(R/'Figure_2_paired_audit_workflow.pdf',bbox_inches='tight')
fig.savefig(R/'Figure_2_paired_audit_workflow.png',dpi=240,bbox_inches='tight')

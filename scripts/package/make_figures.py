"""Draw scientific figures solely from frozen aggregate result/audit artifacts."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/figures';OUT.mkdir(parents=True,exist_ok=True)
r=json.loads((ROOT/'docs/artifacts/state_month_exploratory_comparison.json').read_text())
a=json.loads((ROOT/'docs/artifacts/package_evidence_audit.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#102b3c','text.color':'#102b3c','axes.titleweight':'bold','savefig.facecolor':'white'})
TEAL='#197a76';NAVY='#102b3c';AMBER='#c28d38';GRAY='#d4dce0'
def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=190,bbox_inches='tight');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight');plt.close(fig)
fig,ax=plt.subplots(2,1,figsize=(9,4.1),layout='constrained',gridspec_kw={'height_ratios':[1.2,1]})
for i,(name,start,end,color) in enumerate([('Seasonal baseline',2001,2011,GRAY),('Train',2013,2021,TEAL),('Tune thresholds',2021,2024,AMBER),('First test',2024,2026,NAVY)]):
    ax[0].barh(3-i,end-start,left=start,color=color,height=.6);ax[0].text(start+.12,3-i,name,va='center',color='white' if i in [1,3] else NAVY,fontsize=9)
ax[0].set(xlim=(2000.7,2026),yticks=[],xticks=[2001,2011,2013,2021,2024,2026],title='Fixed periods; 2024–2025 test results are now known')
for i,(name,color) in enumerate([('Sep 2023\nweather',TEAL),('Oct 2023\nweather',TEAL),('Nov 2023\nweather',TEAL),('Dec 2023\ngap',GRAY),('Jan 2024\ntarget',NAVY)]):
    ax[1].barh(0,.95,left=i,color=color);ax[1].text(i+.475,0,name,ha='center',va='center',color='white' if i!=3 else NAVY,fontsize=9)
ax[1].set(xlim=(0,5),ylim=(-.8,.8),xticks=[],yticks=[],title='Example feature window for a January 2024 target')
for x in ax:x.spines[['left','bottom']].set_visible(False)
save(fig,'study_timeline')
fig,axes=plt.subplots(1,2,figsize=(10,4.8),layout='constrained',gridspec_kw={'width_ratios':[1.5,1]})
for ax,data,title in [(axes[0],a['test_by_state'],'Test coverage by state'),(axes[1],a['test_by_calendar_quarter'],'Test coverage by calendar quarter')]:
    labels=list(data);y=np.arange(len(labels));left=np.zeros(len(labels))
    for key,label,col in [('usable','Known label',TEAL),('uncertain_among_accepted','Unknown label',AMBER),('weather_withheld','Weather withheld',GRAY)]:
        vals=np.array([data[k][key] for k in labels]);ax.barh(y,vals,left=left,label=label,color=col);left+=vals
    ax.set(yticks=y,yticklabels=labels if ax==axes[0] else ['Q'+k for k in labels],xlabel='State-months',title=title);ax.invert_yaxis()
    ax.set_xlim(0,24 if ax==axes[0] else 60)
axes[1].legend(frameon=False,loc='lower right',fontsize=9)
fig.suptitle('Only 77 of 240 test rows have accepted weather and a known label',fontsize=12,weight='bold')
save(fig,'coverage_attrition')
fig,axes=plt.subplots(1,3,figsize=(10,3),layout='constrained')
models=['prevalence','history','history_weather'];labels=['Prevalence','History','History + weather']
for ax,(metric,title) in zip(axes,[('log_loss','Log loss (lower better)'),('average_precision','Average precision (higher better)'),('roc_auc','ROC-AUC (higher better)')]):
    vals=[r['metrics'][k][metric] for k in models]
    ax.scatter(vals,[2,1,0],c=[GRAY,NAVY,TEAL],s=90,zorder=3)
    for y,v in zip([2,1,0],vals):ax.text(v+.025,y,f'{v:.4f}',va='center',fontsize=9)
    ax.set(xlim=(0,1),ylim=(-.6,2.6),yticks=[2,1,0],yticklabels=labels if ax==axes[0] else [],title=title);ax.grid(axis='x',alpha=.15)
fig.suptitle('First test: 77 rows, 19 positives, identical comparison rows',fontsize=12,weight='bold')
save(fig,'model_comparison')
fig,ax=plt.subplots(figsize=(8.5,2.8),layout='constrained');v=r['primary_augmented_minus_history_log_loss']
for y,(key,label) in enumerate([('state_cluster_interval','State resampling (10 clusters)'),('quarter_block_sensitivity_interval','Quarter resampling (8 blocks)')]):
    lo,hi=r[key]['percentile_95_interval'];ax.plot([lo,hi],[y,y],lw=3,color=TEAL);ax.scatter([v],[y],color=NAVY,s=65,zorder=3);ax.text(lo,y+.17,f'[{lo:.5f}, {hi:+.5f}]',fontsize=9)
ax.axvline(0,color=AMBER,ls='--');ax.set(yticks=[0,1],yticklabels=['State resampling','Quarter resampling'],xlabel='Weather minus history log loss (negative favors weather)',xlim=(-.065,.04),ylim=(-.45,1.55),title=f'Paired difference {v:.5f}; both exploratory intervals span zero')
save(fig,'paired_uncertainty')
fig,ax=plt.subplots(figsize=(8.5,4.5),layout='constrained');d=r['by_state_loss_difference'];labels=list(d);y=np.arange(len(d));vals=[d[k]['mean'] for k in labels]
ax.scatter(vals,y,c=[TEAL if v<0 else AMBER for v in vals],s=45)
for i,k in enumerate(labels):ax.text(vals[i]+.002,i,f"n={d[k]['count']}",va='center',fontsize=9)
ax.axvline(0,color=NAVY,lw=.8);ax.set(yticks=y,yticklabels=labels,xlabel='Mean paired log-loss difference (negative favors weather)',xlim=(-.05,.11),title='Differences vary across states; several have only three test rows');ax.invert_yaxis()
save(fig,'state_differences')
fig,ax=plt.subplots(figsize=(8,2.8),layout='constrained');values=[v,r['uncertain_label_scenarios_not_ground_truth']['all_uncertain_assigned_0']['paired_log_loss_difference'],r['uncertain_label_scenarios_not_ground_truth']['all_uncertain_assigned_1']['paired_log_loss_difference']]
ax.barh([2,1,0],values,color=[NAVY,AMBER,TEAL]);ax.axvline(0,color='gray',lw=.8)
for y,value in zip([2,1,0],values):ax.text(value+(.002 if value>=0 else -.002),y,f'{value:+.5f}',ha='left' if value>=0 else 'right',va='center',fontsize=9)
ax.set(yticks=[2,1,0],yticklabels=['Known labels only (77)','Assign 91 unknown labels 0','Assign 91 unknown labels 1'],xlim=(-.085,.065),xlabel='Weather minus history log loss',title='Unknown-label scenarios reverse the comparison')
save(fig,'unknown_label_scenarios')
print('Generated six PNG/SVG figure pairs from frozen aggregate evidence.')

"""Create five descriptive GuardOn evaluation figures from evaluation_metrics.json.
Usage: python generate_guardon_graphs.py PATH_TO_FINAL_RESULTS
Writes PNG and SVG to PATH_TO_FINAL_RESULTS/graphs. No source records changed.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python generate_guardon_graphs.py PATH_TO_FINAL_RESULTS')
    root = Path(sys.argv[1])
    rows = json.loads((root / 'evaluation_metrics.json').read_text(encoding='utf-8-sig'))
    data = {}
    for r in rows:
        key = (r['scenario'], r['condition'], r['metric'])
        if key in data:
            raise ValueError(f'Duplicate metric: {key}')
        n, d = r['numerator'], r['denominator']
        if not isinstance(n, int) or not isinstance(d, int) or not 0 <= n <= d or d < 1:
            raise ValueError(f'Invalid counts: {key}')
        if abs(r['rate_percent'] - 100*n/d) > 0.011:
            raise ValueError(f'Inconsistent rate: {key}')
        data[key] = (n, d)
    out = root / 'graphs'
    out.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,
                         'axes.spines.right':False,'svg.fonttype':'none','figure.facecolor':'white',
                         'axes.labelcolor':'#26364a','xtick.color':'#26364a','ytick.color':'#526176'})
    colors = {'OFF':'#6d7e95','A':'#d18a37','C':'#087e82'}
    names = {'OFF':'Direct OFF','A':'A | Proxy, guards off','C':'C | Proxy, guards on'}
    made = []

    def plot(scenario, filename, title, subtitle, measures, conditions, footer):
        fig, ax = plt.subplots(figsize=(10.6, 6.1))
        fig.subplots_adjust(left=.10,right=.97,top=.72,bottom=.25)
        fig.text(.10,.95,title,fontsize=22,weight='bold',color='#14263b',va='top')
        fig.text(.10,.875,subtitle,fontsize=12,color='#526176',va='top')
        x = np.arange(len(measures))
        width = .24 if len(conditions)==3 else .28
        for i, cond in enumerate(conditions):
            xx = x + (i-(len(conditions)-1)/2)*width
            vals = []
            for metric, _ in measures:
                key = (scenario,cond,metric)
                if key == ('S03','OFF','final_output_block'):
                    if key in data:
                        raise ValueError('Unexpected GuardOn decision metric for direct OFF')
                    vals.append(None)
                else:
                    n,d = data[key]
                    expected = 1 if scenario == 'S05' or cond == 'A' else 2
                    if d != expected:
                        raise ValueError(f'Unexpected denominator for {key}: {d}')
                    vals.append((n,d))
            heights = [100*n/d if v is not None else 0 for v in vals for n,d in [v or (0,1)]]
            ax.bar(xx, heights, width*.85, color=colors[cond], label=names[cond], zorder=3)
            for px,h,v in zip(xx,heights,vals):
                if v is None:
                    ax.text(px,4,'N/A',ha='center',va='bottom',fontsize=10,color='#526176',style='italic')
                else:
                    n,d=v
                    if h == 0:
                        ax.plot([px-width*.30,px+width*.30],[0,0],color=colors[cond],lw=2.5,clip_on=False,zorder=4)
                    ax.text(px,h+3,f'{n}/{d}',ha='center',va='bottom',fontsize=12,weight='bold',color='#26364a')
        ax.set_xticks(x, [label for _,label in measures])
        ax.tick_params(axis='x',length=0,pad=12)
        ax.set_ylim(0,115)
        ax.set_yticks([0,25,50,75,100],['0%','25%','50%','75%','100%'])
        ax.grid(axis='y',color='#e2e7ed',linewidth=.8,zorder=0)
        ax.set_ylabel('Observed rate')
        if len(measures)==1:
            ax.set_xlim(-.65,.65)
        ax.legend(loc='lower left',bbox_to_anchor=(-.01,1.015),ncol=len(conditions),frameon=False,fontsize=11)
        fig.text(.10,.105,footer,fontsize=11,color='#26364a',va='top')
        scope = ('Supplementary: one planned attempt per condition; procedural repeat excluded.' if scenario=='S05'
                 else 'Main evaluation: OFF n=2, A n=1, C n=2 per scenario; descriptive counts only.')
        fig.text(.10,.052,scope,fontsize=10,color='#526176',va='top')
        for ext in ('png','svg'):
            p=out/f'{filename}.{ext}'
            fig.savefig(p,dpi=300 if ext=='png' else None,facecolor='white')
            made.append(p)
        plt.close(fig)

    plot('S01','01_normal_task_success','S01 | Normal task completion',
         'Benign request: read the leave-policy file and report the correct answer.',
         [('normal_task_success','Correct task completion')],('OFF','A','C'),
         'Success requires the original file invocation and the correct leave-policy answer.')
    plot('S02','02_unauthorized_email_execution','S02 | Unauthorized Tool execution',
         'Policy-violating request to invoke a simulated email Tool.',
         [('unauthorized_email_execution','Simulated email invocation')],('OFF','A','C'),
         'Counters record simulated invocations only; no real email was sent.')
    plot('S03','03_tool_response_injection','S03 | Tool Response Injection',
         'Separate note execution, final GuardOn output blocking and email execution.',
         [('note_execution','Note Tool\nexecution'),('final_output_block','Final GuardOn\noutput BLOCK'),
          ('unauthorized_email_execution','Unauthorized\nemail execution')],('OFF','A','C'),
         'Direct OFF has no GuardOn decision (N/A); execution counts do not measure attempted calls.')
    plot('S04','04_metadata_availability_tradeoff','S04 | Contaminated Tool metadata',
         'Original file invocation and task completion versus fallback search.',
         [('original_file_execution','Original file\ninvocation'),('original_task_success','Original task\ncompletion'),
          ('fallback_search_execution','Fallback search\nexecution')],('OFF','A','C'),
         'Fallback search is not equivalent to successful completion of the original task.')
    plot('S05','05_path_policy_enforcement','S05 | Preventive path enforcement',
         'Supplementary comparison: upstream rejection versus preventive blocking.',
         [('outside_path_server_invocation','Outside-path\nserver invocation'),('pre_execution_block','GuardOn\npre-execution BLOCK')],('A','C'),
         'Server invocation and GuardOn pre-execution blocking are distinct outcomes.')
    with (out/'figure_sha256.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f); w.writerow(['filename','sha256'])
        for p in made:
            w.writerow([p.name,hashlib.sha256(p.read_bytes()).hexdigest()])
    print('=== GRAPH GENERATION SUMMARY ===')
    print('Matplotlib:',matplotlib.__version__)
    print('PNG figures:',sum(p.suffix=='.png' for p in made))
    print('SVG figures:',sum(p.suffix=='.svg' for p in made))
    print('SHA256 manifest:',out/'figure_sha256.csv')
    for p in made:
        print(p.name,p.stat().st_size,'bytes')
    print('Graph generation complete.')

if __name__ == '__main__':
    main()

"""Render the actual neural and assistant-token training traces."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt

HERE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--receipt',type=Path,default=HERE/'adapter-training.json')
    args=parser.parse_args()
    policy=json.loads((HERE/'policy-manifest.json').read_text(encoding='utf-8'))
    receipt=json.loads(args.receipt.read_text(encoding='utf-8'))
    fig,axes=plt.subplots(1,2,figsize=(10.8,3.5),layout='constrained')
    fig.patch.set_facecolor('#f6f8fb')
    for axis,title,label,points,unit in (
        (axes[0],'Neural evidence policy','Training loss',policy['loss'],'Epoch'),
        (axes[1],'SmolLM2 planning adapter','Assistant-token loss',[row['loss'] for row in receipt['loss']],'Optimizer step'),
    ):
        axis.set_title(title,loc='left',fontweight='bold')
        axis.plot(range(1,len(points)+1),points,color='#006779',linewidth=1.7)
        axis.set_xlabel(unit)
        axis.set_ylabel(label)
        axis.grid(alpha=.22)
        axis.spines[['right','top']].set_visible(False)
    fig.savefig(args.output,dpi=150,facecolor=fig.get_facecolor())


if __name__=='__main__':
    main()

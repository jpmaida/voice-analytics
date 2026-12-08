import matplotlib.pyplot as plt


def timeline(branches,path):
    fig,ax=plt.subplots(figsize=(12, max(2.5,1.5*len(branches))))
    for i,(name,asr) in enumerate(branches.items()):
        for w in asr['words']:
            s,e=w['start'],w['end']
            if 0<=s<e<=asr['duration_seconds']+1e-6:
                ax.barh(i,e-s,left=s,height=.55,alpha=.65)
                ax.text((s+e)/2,i,w['word'].strip(),ha='center',va='center',fontsize=8,rotation=30)
    ax.set_yticks(range(len(branches)),list(branches)); ax.set_xlabel('Seconds'); ax.set_xlim(0,max(b['duration_seconds'] for b in branches.values())); ax.set_title('Estimated ASR word timestamps'); fig.tight_layout(); fig.savefig(path,dpi=150); plt.close(fig)
    return str(path.resolve())

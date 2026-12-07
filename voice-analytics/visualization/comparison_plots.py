from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def create_comparison_plots(report, output_dir):
    out=Path(output_dir); paths=[]
    branches=[(k,report[k]) for k in ('original','enhanced') if report[k] is not None]
    def save(fig,name):
        path=out/name; fig.tight_layout(); fig.savefig(path,dpi=140); plt.close(fig); paths.append(str(path))
    fig,ax=plt.subplots(figsize=(12,4))
    labels=[]
    for name,b in branches:
        for method,data in [('RMS',b['timing']),('Silero',b['neural_vad'])]:
            i=len(labels); labels.append(f'{name} {method}')
            for key,color in [('speech_segments','tab:green'),('unclassified_segments','tab:orange'),('pause_segments','tab:gray'),('non_speech_segments','tab:gray')]:
                ax.broken_barh([(s['start_seconds'],s['duration_seconds']) for s in data.get(key,[])],(i-.35,.7),facecolors=color)
    ax.set_yticks(range(len(labels)),labels); ax.invert_yaxis(); ax.set_xlabel('Seconds'); ax.set_title('VAD: green speech, gray inactive, orange unclassified (no padding)'); save(fig,'vad_comparison.png')
    fig,ax=plt.subplots(figsize=(10,4))
    for name,b in branches:
        e=b['acoustic']['pitch_sensitivity']['experiments']; ax.plot([x['threshold'] for x in e],[100*x['fraction_voiced'] for x in e],marker='o',label=name)
    ax.set(xlabel='Voicing probability threshold',ylabel='Accepted / voiced estimates (%)',ylim=(0,105)); ax.legend(); save(fig,'pitch_sensitivity.png')
    fig,axes=plt.subplots(len(branches),1,figsize=(12,3*len(branches)),squeeze=False)
    for ax,(name,b) in zip(axes[:,0],branches):
        a=b['acoustic']; threshold=a['pitch_reliability']['threshold']; c=[x for x in a['pitch_sensitivity']['contour'] if x['voiced'] and x['f0_hz'] is not None]
        for accepted in (False,True):
            rows=[x for x in c if ((x['voiced_probability'] is not None and x['voiced_probability']>=threshold)==accepted)]
            ax.scatter([x['time_seconds'] for x in rows],[x['f0_hz'] for x in rows],s=8,label='Accepted' if accepted else 'Rejected')
        ax.set(title=name,xlabel='Seconds',ylabel='F0 (Hz)'); ax.legend()
    save(fig,'pitch_contour.png'); return paths

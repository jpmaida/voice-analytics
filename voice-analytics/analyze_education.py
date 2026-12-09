import argparse,json
from pathlib import Path
from educational.engine import build

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--asr',required=True); p.add_argument('--mfa',required=True); p.add_argument('--g2p'); p.add_argument('--audio',required=True); p.add_argument('--output',required=True)
    a=p.parse_args(); result=build(a.asr,a.mfa,a.audio,a.g2p); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    (out/'educational_report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print(out/'educational_report.json')

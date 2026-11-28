"""Executed fixture diagnostics, NOT independent validation or hiring predictions."""
import csv, hashlib, json, platform
from pathlib import Path
from matcher import extract, rank
ROOT=Path(__file__).resolve().parent

def main():
    resumes=json.loads((ROOT/'data/resumes.json').read_text())
    jobs=json.loads((ROOT/'data/postings.json').read_text()); byid={j['id']:j for j in jobs}
    test=[r for r in resumes if r['split']=='test']; out={}; details=[]
    for mode in ['literal','aliases']:
        tp=fp=fn=0; p3=[]
        for r in test:
            pred=extract(r['text'],mode); gold=set(r['expected_skills'])
            tp+=len(pred & gold); fp+=len(pred-gold); fn+=len(gold-pred)
            ranks=rank(r['text'],jobs,mode)
            proxy=sum(byid[q['posting_id']]['domain']==r['domain'] for q in ranks)/3
            p3.append(proxy)
            details.append({'resume_id':r['id'],'mode':mode,'domain_proxy_p_at_3':proxy,
                            'ranked_ids':'|'.join(q['posting_id'] for q in ranks),
                            'missed_skills':'|'.join(sorted(gold-pred))})
        precision=tp/(tp+fp) if tp+fp else 0; recall=tp/(tp+fn) if tp+fn else 0
        out[mode]={'tp':tp,'fp':fp,'fn':fn,'micro_precision':precision,'micro_recall':recall,
                   'micro_f1':2*precision*recall/(precision+recall) if precision+recall else 0,
                   'domain_proxy_p_at_3':sum(p3)/len(p3)}
    sample=next(r for r in test if r['id']=='R007')
    report={'dataset':{'resumes':len(resumes),'unique_resume_texts':len({r['text'] for r in resumes}),
                      'development':len(resumes)-len(test),'test':len(test),'mock_postings':len(jobs)},
            'python':platform.python_version(),'metrics':out,
            'sample':{'resume':sample,'literal':rank(sample['text'],jobs),'aliases':rank(sample['text'],jobs,'aliases')},
            'caveat':'Synthetic generator labels and shared vocabulary create circularity. Domain proxy is not human relevance. No independent held-out real-world evaluation.',
            'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'data').glob('*.json')}}
    (ROOT/'results').mkdir(exist_ok=True)
    (ROOT/'results/metrics.json').write_text(json.dumps(report,indent=2)+'\n')
    with (ROOT/'results/per_resume.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=details[0]); w.writeheader(); w.writerows(details)
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()

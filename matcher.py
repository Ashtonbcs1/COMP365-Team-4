"""Deterministic keyword baseline and alias-normalized variant. No learned model."""
import argparse, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
VOCAB=json.loads((ROOT/'data/vocabulary.json').read_text())
def contains(text,phrase):
    return re.search(r'(?<!\w)'+re.escape(phrase)+r'(?!\w)',text,re.I) is not None

def extract(text,mode='literal'):
    if mode not in {'literal','aliases'}: raise ValueError('Unknown mode')
    return {skill for skill,aliases in VOCAB.items()
            if any(contains(text,p) for p in ([skill] if mode=='literal' else [skill]+aliases))}

def rank(text,postings,mode='literal',top_k=3):
    found=extract(text,mode); rows=[]
    for job in postings:
        required=extract(job['text'],mode)
        overlap=found & required
        rows.append({'posting_id':job['id'],'title':job['title'],
                     'score':len(overlap)/len(required) if required else 0.0,
                     'matched_skills':sorted(overlap),'missing_skills':sorted(required-found)})
    return sorted(rows,key=lambda r:(-r['score'],r['posting_id']))[:top_k]

def main():
    p=argparse.ArgumentParser(description='Rank postings by skill coverage; scores are not hiring probabilities.')
    p.add_argument('--resume-id',default='R007'); p.add_argument('--resume-file',type=Path)
    p.add_argument('--postings',type=Path,default=ROOT/'data/postings.json')
    p.add_argument('--mode',choices=['literal','aliases'],default='literal')
    a=p.parse_args(); jobs=json.loads(a.postings.read_text())
    if a.resume_file: text=a.resume_file.read_text()
    else:
        candidates=json.loads((ROOT/'data/resumes.json').read_text())
        matches=[r for r in candidates if r['id']==a.resume_id]
        if not matches: p.error('Unknown resume id')
        text=matches[0]['text']
    print(json.dumps({'mode':a.mode,'rankings':rank(text,jobs,a.mode)},indent=2))
if __name__=='__main__': main()

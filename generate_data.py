"""Create reproducible SYNTHETIC fixtures, not real applicants or live vacancies."""
import json, random
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DOMAINS={
 'software':['python','java','git','sql','javascript','html','css','testing'],
 'data':['python','sql','excel','statistics','tableau','pandas','machine learning','data visualization'],
 'cybersecurity':['python','linux','networking','security','wireshark','incident response','git','testing'],
 'business':['excel','communication','project management','accounting','marketing','data visualization','statistics','sql'],
 'mechanical':['cad','solidworks','matlab','manufacturing','thermodynamics','testing','project management','excel']}
ALIASES={'python':['Python'],'java':['Java'],'git':['Git','version control with Git'],'sql':['SQL','Structured Query Language'], 'javascript':['JavaScript','JS'], 'html':['HTML'],'css':['CSS'],'testing':['testing','quality assurance'], 'excel':['Excel','Microsoft Excel'],'statistics':['statistics','statistical analysis'],'tableau':['Tableau'],'pandas':['pandas'],'machine learning':['machine learning','ML'],'data visualization':['data visualization','visual analytics'], 'linux':['Linux'],'networking':['networking','computer networks'],'security':['security','information protection'],'wireshark':['Wireshark'],'incident response':['incident response','incident handling'],'communication':['communication','presentations'],'project management':['project management','project coordination'],'accounting':['accounting','bookkeeping'],'marketing':['marketing','market research'],'cad':['CAD','computer-aided design'],'solidworks':['SolidWorks'],'matlab':['MATLAB'],'manufacturing':['manufacturing','production processes'],'thermodynamics':['thermodynamics','thermal science']}
rng=random.Random(365)
resumes=[]; jobs=[]
projects=['campus resource tracker','student club dashboard','coursework prototype','community service tool','capstone design study','laboratory analysis','team planning exercise','independent portfolio project','workshop demonstration','research practice exercise']
for domain, skills in DOMAINS.items():
 for j in range(10):
  chosen=rng.sample(skills,4+j%3)
  # Deliberately include vocabulary outside the extractor for realistic coverage gaps.
  if j%3==0: chosen.append('time management')
  terms=[rng.choice(ALIASES.get(s,[s])) for s in chosen]
  text=f'Synthetic student profile {domain}-{j+1:02d}. Education: undergraduate coursework. Project: {projects[j]}. Applied '+', '.join(terms)+f'. Completed {2+j} deliverables and documented the project workflow.'
  resumes.append({'id':f'R{len(resumes)+1:03d}','domain':domain,'split':'development' if j<6 else 'test','text':text,'expected_skills':chosen,'source':'synthetic fixture authored for checkpoint; no real person','label_method':'generator-authored skill list and domain; not independent human labels'})
 for j in range(4):
  chosen=[skills[(j+k)%len(skills)] for k in range(5)]
  jobs.append({'id':f'J{len(jobs)+1:03d}','domain':domain,'title':f'Synthetic {domain.title()} Internship {j+1}', 'text':'Educational mock posting. Desired skills: '+', '.join(chosen)+'. Student project experience welcome.', 'expected_skills':chosen,'source':'synthetic mock posting; not an employer or current vacancy'})
(ROOT/'data').mkdir(exist_ok=True)
for n,rows in [('resumes',resumes),('postings',jobs),('vocabulary',ALIASES)]:
 (ROOT/'data'/f'{n}.json').write_text(json.dumps(rows,indent=2)+'\n')
print(f'Generated {len(resumes)} unique synthetic resumes and {len(jobs)} mock postings.')
if __name__=='__main__': pass

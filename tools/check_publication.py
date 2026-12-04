"""Offline publication checks: packaged totals, links, provenance and privacy patterns.

This is a release check, not a proof replay or a guarantee of absence of secrets.
It inspects tracked and non-ignored publishable files, including PDF text/metadata.
"""
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'docs/evidence/review'


def read(name):return json.loads((E/name).read_text(encoding='utf-8'))


def main():
    failures=[]
    d=read('phase19_comparison.json')
    f,g,u=[d['runs'][name]['result'] for name in ['p19v2_fixed','p19v2_grown','p19v2_unfiltered']]
    assert all(r['sample']==500 and len(r['rounds'])==5 for r in [f,g,u])
    assert [r['solved'] for r in [f,g,u]]==[413,416,416]
    assert [r['candidates_checked'] for r in [f,g,u]]==[38791,35121,35759]
    for r in [f,g,u]:
        assert sum(x['jobs'] for x in r['rounds'])==r['candidates_checked']
        assert len(set(r['solved_ids']))==r['solved']
    assert g['solved']-f['solved']==d['G85']['extra_solves']==3
    assert d['G85']['threshold_extra_solves']==5 and d['G85']['status']=='FAIL'
    assert abs(g['candidates_checked']/u['candidates_checked']-d['G86']['cost_ratio'])<1e-12
    assert d['G86']['threshold_cost_ratio']==0.8 and d['G86']['status']=='FAIL'
    assert d['seed80']['status']=='INCONCLUSIVE' and d['seed80']['final'] is None
    assert d['seed80']['completed_rounds']==4 and d['seed80']['expected_rounds']==5
    assert d['seed80']['overlap_with_seed79_half1']==34
    for name,num,den in [('p19v2_grown_g82_report.json',4710,4870),('p19v2_seed80_g82_report.json',3946,4117)]:
        a=read(name)
        assert a['verified']==num and a['denominator']==den
        assert abs(a['verified_rate']-num/den)<1e-12 and a['status']=='PASS'
    for name,record in read('source_provenance.json')['files'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==record['published_sha256'],name
    t=read('test_summary.json')['tests']
    assert sum(x['name'].startswith('legacy_') and x['status']=='PASS' for x in t)==18
    assert all(x['status']=='PASS' for x in t)
    release=read('release_validation.json')
    for key,name in [('markdown_sha256','Architecture_and_Evidence.md'),('pdf_sha256','Architecture_and_Evidence.pdf')]:
        assert hashlib.sha256((ROOT/'paper'/name).read_bytes()).hexdigest()==release['paper'][key],name

    raw=subprocess.check_output(['git','ls-files','-z','--cached','--others','--exclude-standard'],cwd=ROOT)
    names=sorted(set(raw.decode().split('\0'))-{''})
    patterns={
        'personal_windows_path':r'(?i)\b[A-Z]:[\\/]+(?:Users|Work|Projects|Documents and Settings)[\\/]',
        'personal_unix_path':r'/(?:Users|home)/[A-Za-z0-9_.-]+/',
        'private_key':r'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----',
        'github_token':r'\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{30,})\b',
        'cloud_access_key':r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
        'api_secret':r'\b(?:sk-proj-|sk-live-|sk_live_)[A-Za-z0-9_-]{20,}\b',
        'modal_credential':r'\b(?:ak|as)-[A-Za-z0-9]{24,}\b',
        'operational_id':r'\b(?:fc|ap|ta|co)-[A-Za-z0-9]{16,}\b',
        'credential_url':r'https?://[^\s/@:]+:[^\s/@]+@',
    }
    pdfs=0
    for name in names:
        p=ROOT/name
        if not p.is_file():continue
        if p.name.startswith('.env') or p.suffix in ('.pem','.key'):
            failures.append({'file':name,'rule':'credential_filename'})
        content=p.read_bytes().decode('utf-8',errors='ignore')
        if p.suffix=='.pdf':
            from pypdf import PdfReader
            reader=PdfReader(p);pdfs+=1
            content='\n'.join(page.extract_text() or '' for page in reader.pages)+'\n'+str(reader.metadata)
            for page in reader.pages:
                for annotation in page.get('/Annots',[]):content+='\n'+str(annotation.get_object())
            assert not reader.trailer['/Root'].get('/OpenAction'),name
            assert not reader.trailer['/Root'].get('/Names',{}).get('/EmbeddedFiles'),name
        for label,pattern in patterns.items():
            if re.search(pattern,content):failures.append({'file':name,'rule':label})
        if p.suffix=='.py':
            try:ast.parse(p.read_text(encoding='utf-8-sig'))
            except SyntaxError:failures.append({'file':name,'rule':'python_syntax'})
        if p.suffix=='.json':
            try:json.loads(p.read_text(encoding='utf-8-sig'))
            except (UnicodeError,ValueError):failures.append({'file':name,'rule':'json_parse'})
    for name in ['README.md','paper/Architecture_and_Evidence.md','olympiad/README.md','docs/evidence/README.md','docs/figure_design.md']:
        p=ROOT/name
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
            if re.match(r'\w+://|mailto:|#',target):continue
            q=(p.parent/unquote(target.split('#')[0])).resolve()
            if not q.exists():failures.append({'file':name,'rule':'broken_link','target':target})
    report={'status':'PASS' if not failures else 'FAIL','files_checked':len(names),'pdfs_checked':pdfs,
            'checks':['aggregate arithmetic and fixed criteria','reviewed/published source provenance',
                      'Python/JSON syntax','selected Markdown links','privacy/credential patterns including PDF text and metadata'],
            'limits':'Pattern scan of the publishable working tree; no Git history rewrite, cloud re-run or theorem replay.',
            'findings':failures}
    print(json.dumps(report,indent=2))
    out=ROOT/'tmp/publication';out.mkdir(parents=True,exist_ok=True)
    (out/'release_check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if failures:raise SystemExit(1)


if __name__=='__main__':main()

"""Read-only evidence checks and independent audit of the exported P10 brief."""
import csv
from hashlib import sha256
from io import BytesIO
import json
from math import sqrt
from pathlib import Path
from statistics import fmean, stdev
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EXP = ROOT/'research/uplift'
QA = ROOT/'quality/uplift_confirmation'
DEMO = ROOT/'docs/impact/examples'
NOTICE = 'Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận'
NAMES = ('none','risk','ratio','T','R')
SCENES = ('future','shock','null')
read = lambda path: json.loads(path.read_bytes())


def close(x,y,err=1e-6):
    assert abs(x-y)<err,(x,y)


def evidence():
    check = read(QA/'results.json')
    summary = read(EXP/'confirmation.json')
    replay = (ROOT/'quality/impact/REPLAY.md').read_text(encoding='utf8')
    assert check['notice']==summary['notice']==NOTICE
    assert check['cohort']==summary['n']==100 and check['sign']=='negative'
    for ext,code in check['outputs_sha256_lf'].items():
        raw=(EXP/('confirmation'+ext)).read_bytes().replace(b'\r\n',b'\n')
        assert sha256(raw).hexdigest()==code and code in replay
    assert all(token in replay for token in ('3.10.7','3.13.17','two_fields_policy','10⁻¹²'))
    assert all((ROOT/file).is_file() for file in (
        'research/uplift/PROTOCOL.md','research/uplift/allocate.py','research/uplift/learn.py',
        'research/uplift/off_policy.py','quality/uplift_confirmation/README.md',
        'docs/impact/index.html','docs/impact/app.js','docs/impact/solver.js','docs/mark.svg'))
    raw = {}
    with (EXP/'confirmation.csv').open(encoding='utf8',newline='') as f:
        for r in csv.DictReader(f):
            scene,d=r['environment'],r['method']
            key=(r['seed'],scene,d)
            assert key not in raw and r['notice']==NOTICE and scene in SCENES and d in NAMES
            rec = {k:float(r[k]) for k in ('n online assisted contacts score_k cost_k budget_k '
                    'expected_durable ipw_k aipw_k realized_k harmed log_fee_k').split()}
            assert rec['online']+rec['assisted']==rec['contacts']<=rec['n']
            assert 4*rec['online']+12*rec['assisted']==rec['cost_k']<=rec['budget_k']==3072
            assert rec['cost_k']==(0 if d=='none' else 3072)
            if scene=='null':
                assert rec['score_k']==-rec['cost_k']
            if scene=='shock' and d in ('T','R'):
                assert rec['score_k']<0
            raw[key]=rec
    ids=list(dict.fromkeys(k[0] for k in raw))
    assert len(raw)==1500 and len(ids)==100 and all(int(s) not in range(8801,8833) for s in ids)
    matrix=[[0]*3 for _ in range(3)]
    records=(EXP/'confirmation.jsonl').read_bytes().splitlines()
    assert len(records)==100
    for seed,line in zip(ids,records):
        data=json.loads(line)
        assert data['notice']==NOTICE and seed==str(data['seed'])
        a=data['actions']
        for name in NAMES:
            for sc in SCENES:
                item=raw[seed,sc,name]
                assert len(a[name])==item['n'] and a[name].count('1')==item['online']
                assert a[name].count('2')==item['assisted']
        for x,y in zip(a['T'],a['R']):
            matrix[int(x)][int(y)]+=1
    assert matrix==check['policy_counts_T_rows_R_columns']
    total=sum(map(sum,matrix))
    changed=total-sum(matrix[i][i] for i in range(3))
    assert (total,changed)==(132557,5904)
    means={sc:{d:{k:fmean(raw[i,sc,d][k] for i in ids) for k in rec} for d in NAMES}
           for sc in SCENES}
    for sc in SCENES:
        for d in NAMES:
            for k in ('score_k','expected_durable','harmed','contacts','assisted'):
                close(means[sc][d][k],check['regimes'][sc]['methods'][d][k])
    measures={}
    future=check['regimes']['future']
    for k in ('score_k','ipw_k','aipw_k','realized_k'):
        dif=[raw[i,'future','R'][k]-raw[i,'future','T'][k] for i in ids]
        mu=fmean(dif)
        delta=1.9842169515086827*stdev(dif)/10
        info=dict(mean=mu,low=mu-delta,high=mu+delta)
        if k=='score_k':
            actual=dif
            info.update(wins=sum(x>1e-8 for x in dif),losses=sum(x< -1e-8 for x in dif))
            baseline=check['primary']
        elif k=='realized_k':
            baseline=future['realized']
        else:
            baseline=future['pilot_estimates'][k[:-2]]
            info.update(opposite_sign=sum(a*b<0 for a,b in zip(actual,dif)))
            info['rmse']=sqrt(fmean((a-b)**2 for a,b in zip(actual,dif)))
            close(info['rmse'],baseline['error']['rmse'])
        for field,v in info.items():
            if field!='rmse':
                close(v,baseline[field])
        measures[k]=info
    hist=[sum(l<=v<h for v in actual) for l,h in
          [(-1e6,-200),(-200,-100),(-100,0),(0,100),(100,1e6)]]
    assert sum(hist)==100 and sum(hist[:3])==70
    sample=read(DEMO/'8801.json')
    outcomes=read(DEMO/'8801-outcomes.json')
    dev=json.loads((EXP/'development.jsonl').read_bytes().splitlines()[0])
    assert sample['seed']==outcomes['seed']==dev['seed']==8801
    assert sample['notice']==outcomes['notice']==dev['notice']==NOTICE
    rows=sample['rows']
    assert len(rows)==len(outcomes['rows'])==1336 and sample['budget']==3072000
    demo={}
    for name in NAMES:
        act=dev['actions'][name]
        assert len(act)==len(rows)
        fee=act.count('1')*4000+act.count('2')*12000
        projection=sum(r['r' if name=='R' else 't'][int(a)-1] for r,a in zip(rows,act) if a!='0')
        if name in ('T','R'):
            assert projection==dev['opt_vnd'][name]
        score={}
        for s in SCENES:
            gross=0.
            for row,truth,a in zip(rows,outcomes['rows'],act):
                assert row['id']==truth['id']
                gross+=row['margin']*(truth[s][int(a)]-truth[s][0])
            score[s]=(gross-fee)/1000
            close(score[s],dev['environments'][s]['methods'][name]['score_k'])
        demo[name]=dict(cost=fee,projection=projection,online=act.count('1'),
                        assisted=act.count('2'),score=score)
    pair=[]
    for r in [min(rows,key=lambda z:z['T'][0]),max(rows,key=lambda z:z['t'][0])]:
        p0,p1,_=r['T']
        assert abs(r['margin']*(p1-p0)-4000-r['t'][0])<=.50001
        pair.append(dict(risk=100*(1-p0),lift=100*(p1-p0),net=r['t'][0],
                         action=int(dev['actions']['T'][rows.index(r)])))
    assert [r['action'] for r in pair]==[0,1]
    return dict(notice=NOTICE,m=means,measures=measures,hist=hist,matrix=matrix,total=total,
                changed=changed,pair=pair,demo=demo,n=len(rows),
                log_fee=means['future']['T']['log_fee_k'],calibration=future['calibration'])


def vi(x,dec=0):
    return format(x,',.'+str(dec)+'f').translate(str.maketrans('.,-',',.−'))


def audit(file, manifest=None):
    proof=evidence()
    text={}
    tables={}
    cues=0
    notes={}
    def strings(node):
        return [p.text or '' for p in node.findall('.//{*}t')]
    with ZipFile(file) as z:
        assert z.testzip() is None
        assert len([n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')])==16
        size=ET.fromstring(z.read('ppt/presentation.xml')).find('{*}sldSz')
        assert (int(size.get('cx')),int(size.get('cy')))==(12192000,6858000)
        assert not any(b'TargetMode="External"' in z.read(k) for k in z.namelist() if k.endswith('.rels'))
        for i in range(1,17):
            node=ET.fromstring(z.read(f'ppt/slides/slide{i}.xml'))
            text[i]=' '.join(strings(node))
            assert text[i].count(NOTICE)==1
            assert i==1 or 'Nguồn từ' in text[i]
            pages=ET.fromstring(z.read(f'ppt/notesSlides/notesSlide{i}.xml'))
            body,=[sp for sp in pages.findall('.//{*}sp') if sp.find('.//{*}ph[@type="body"]') is not None]
            paras=body.findall('.//{*}txBody/{*}p')
            lines=[''.join(strings(q)) for q in paras]
            j=lines.index('Sources')
            assert lines[0]=='Notes' and lines[j-2:j]==['',''] and j>=6 and len(lines)==j+3
            assert all(paras[h].find('.//{*}rPr').get('b')=='1' for h in [0,j])
            for h in [*range(1,j-2),*range(j+1,len(lines))]:
                assert paras[h].find('.//{*}buChar') is not None and lines[h]
            cues+=j-3
            notes[i]=' '.join(lines)
            if manifest:
                spec=manifest['content'][i-1]
                assert lines==['Notes',*spec['cues'],'','','Sources',*spec['sources']],i
                for key in ('title','subtitle','source'):
                    if key in spec:
                        assert ' '.join(spec[key].split()) in ' '.join(text[i].split()),(i,key)
            for token in ('Ubuntu','C:/','D:/','C:\\','D:\\','@','Users/'):
                assert token not in text[i]+notes[i]
            tbl=node.findall('.//{*}tbl')
            if tbl:
                assert len(tbl)==1
                tables[i]=[[''.join(strings(cell)) for cell in tr.findall('{*}tc')] for tr in tbl[0].findall('{*}tr')]
            assert len(node.findall('.//{*}chart'))==int(i in [9,10,13])
        assert list(tables)==[3,4,5,7,8,11,12,14,15]
        if manifest:
            assert tables=={q['page']:q['values'] for q in manifest['checks']}
        assert all(vi(proof['demo']['T']['score']['future'],2) not in text[i]+notes[i] for i in range(1,8))
        for i,k in enumerate(NAMES,1):
            sample=proof['demo'][k]
            assert tables[7][i][1:]==[vi(sample[f]) for f in ('online','assisted','cost','projection')]
            assert tables[8][i][1:]==[vi(sample['score'][s],2) for s in SCENES]
            assert tables[14][i][1:]==[vi(proof['m'][s][k]['score_k'],2) for s in SCENES]
        for j,row in enumerate(proof['matrix'],1):
            assert tables[11][j][1:]==[vi(x) for x in row+[sum(row)]]
        for j,k in enumerate(('score_k','ipw_k','aipw_k'),1):
            info=proof['measures'][k]
            assert tables[12][j][1]==vi(info['mean'],2)
            assert all(vi(info[f],2) in tables[12][j][2] for f in ('low','high'))
        for page,values in {2:['−66,85','70 / 100','−94,41','−39,30'],3:['4.000','12.000','768','256'],
                            4:['92,62%','36,67%','47.430','−8.000'],5:['1.325,57','32.768'],
                            9:['−1.229,85'],10:['10.547,79','10.480,93','−66,85'],11:['5.904','132.557'],
                            12:['6.633,64'],13:['29,15%','47','46'],15:['3.10.7','3.13.17','10⁻¹²']}.items():
            assert all(v in text[page] for v in values),page
        expected=[[round(proof['m']['future'][k]['expected_durable'],2) for k in ('risk','T','R')],
                  proof['hist'],[round(proof['measures'][k]['rmse']) for k in ('ipw_k','aipw_k')]]
        assert len([n for n in z.namelist() if n.endswith('.xlsx')])==3
        for i,series in enumerate(expected,1):
            chart=ET.fromstring(z.read(f'ppt/slides/charts/chart{i}.xml'))
            assert [float(v.text) for v in chart.findall('.//{*}val/{*}numRef/{*}numCache/{*}pt/{*}v')]==series
            cats=[p.text for p in chart.findall('.//{*}cat/{*}strRef/{*}strCache/{*}pt/{*}v')]
            book='ppt/slides/charts/embeddings/package'+('' if i==1 else str(i))+'.xlsx'
            with ZipFile(BytesIO(z.read(book))) as pkg:
                ss=strings(ET.fromstring(pkg.read('xl/sharedStrings.xml')))
                sheet=ET.fromstring(pkg.read('xl/worksheets/sheet1.xml'))
                cells={}
                for cell in sheet.findall('.//{*}c'):
                    value=cell.findtext('{*}v')
                    if value is not None:
                        cells[cell.get('r')]=ss[int(value)] if cell.get('t')=='s' else value
                assert [float(cells['B'+str(k+2)]) for k in range(len(series))]==series
                assert [cells['A'+str(k+2)] for k in range(len(series))]==cats
                assert NOTICE in cells['A'+str(len(series)+3)]
    return dict(notice=NOTICE,verified=True,sha256=sha256(file.read_bytes()).hexdigest(),
                slides=16,tables=len(tables),charts=3,workbooks=3,notes=16,cues=cues,
                paired_batches=100,rows=1500,demo=8801)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError("Run without -O")
    if sys.argv[1:]==['--data']:
        print(json.dumps(evidence()))
    else:
        path=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'Impact_Brief.pptx'
        spec=read(Path(sys.argv[2])) if len(sys.argv)>2 else None
        print(json.dumps(audit(path,spec),ensure_ascii=False,indent=2))

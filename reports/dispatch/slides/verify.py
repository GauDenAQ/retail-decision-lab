"""Numerical replay and read-only checks of Dispatch_Brief.pptx. Run without -O."""
from collections import Counter, defaultdict
from csv import DictReader
from hashlib import sha256
from io import BytesIO
import json
from math import sqrt
from pathlib import Path
import statistics
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / 'dispatch/evidence'
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PHASES = ['absence', 'withdrawals', 'contraction', 'combined']
NAMES = ['protect','value','incremental','density','rebuild','candidate']
PIN = 'f365a626ca657dd97f73e74cc9595f5c85073f6903c8eb61604286c2a2baea99'
read = lambda p: json.loads(p.read_bytes())
mean = statistics.fmean


def evidence():
    from scipy.stats import t
    demo = ROOT / 'docs/desk/examples'
    s = read(demo/'3701-combined.json')
    final = read(demo/'3701-combined-outcomes.json')
    summary = read(SOURCE/'summary.json')
    assert s['notice']==summary['notice']==NOTICE and s['code']==summary['code']
    old = {r[0]:r for r in s['original']['rows']}
    blocked = set(s['change']['blocked'])
    # Regenerate consent from the same synthetic population. The block list
    # samples the full population independently of consent and of the old plan.
    sys.path.insert(0, str(ROOT))
    try:
        from dispatch.market import change_set, eligible
    finally:
        sys.path.pop(0)
    _, source = eligible(3701)
    consent = {i for i, value in enumerate(source['consent']) if value}
    changes = [change_set(phase,s['n'],3701) for phase in PHASES]
    assert changes[-1] == s['change']
    assert [len(c['blocked']) for c in changes] == [0,100,0,60]
    assert [c['pct'] for c in changes] == [100,100,75,80]
    assert changes[0]['absent'] == changes[-1]['absent'] and blocked <= set(changes[1]['blocked'])
    assert len(old) == len(s['original']['rows']) == 335 and old.keys() <= consent
    assert len(source['consent']) == s['n'] and all(0 <= i < s['n'] for i in blocked)
    counts = dict(total=len(blocked), consent=len(blocked & consent),
                  no_consent=len(blocked-consent), scheduled=len(old.keys() & blocked),
                  outside=len(blocked-old.keys()), outside_consent=len((blocked-old.keys()) & consent))
    assert counts == dict(total=60, consent=52, no_consent=8, scheduled=16,
                          outside=44, outside_consent=36)
    assert len(old.keys()-blocked) == 319 and s['original']['loads'][6] == 40
    assert s['change']['absent']==[6] and s['n']==1000 and s['original_budget']==1650000
    assert s['budget']==1320000 and s['penalties']==[600,200,50]
    assert old[6][3:6]==[0,1,16] and old[91][3:6]==[0,6,20]
    for key,p in s['plans'].items():
        cur = {r[0]:r for r in p['rows']}
        assert len(cur)==len(p['rows'])==p['contacts'] and cur.keys() <= consent - blocked
        c=Counter()
        loads=[0]*8
        usage=[0]*3
        for i,r in cur.items():
            usage[r[3]]+=1
            if r[3]==0:
                person=s['staff'][r[4]]
                assert person['region']==r[2] and r[1] in person['skills']
                loads[r[4]]+=r[5]
            else:
                assert r[4] is None and not r[5]
            assert r[1]!=2 or r[3]==0
            if i not in old:
                c['added']+=1
            elif old[i][1:4]!=r[1:4]:
                c['changed']+=1
            elif old[i][4]!=r[4]:
                c['moved']+=1
            else:
                c['kept']+=1
        c['dropped']=len(old.keys()-blocked-cur.keys())
        c['withdrawn']=len(old.keys() & blocked)
        assert {k:c[k] for k in p['changes']}==p['changes']
        assert loads==p['loads'] and all(a<=b['minutes'] for a,b in zip(loads,s['staff']))
        assert usage==p['usage'] and all(a<=b for a,b in zip(usage,s['capacity']))
        assert sum(r[-1] for r in cur.values())==p['reserve']<=s['budget']
        assert sum(r[-2] for r in cur.values())==p['gain']
        assert p['friction']==600*c['dropped']+200*c['changed']+50*c['moved']
        assert p['score']==p['gain']-p['friction']
        q=final[key]
        assert q['realized']==q['gross']-q['spend']-p['friction']
        if key=='candidate':
            assert cur[6][3:6]==[1,None,0] and cur[91][3:6]==[0,2,20]
    cand,ref=(s['plans'][k] for k in ('candidate','rebuild'))
    assert s['reference']==max(NAMES[:-1],key=lambda k:s['plans'][k]['score'])=='rebuild'
    assert s['recommendation']=='candidate' and cand['score']-ref['score']==8422
    assert final['candidate']['realized']-final['rebuild']['realized']==-7277
    assert s['ceiling']-cand['score']==48 and cand['contacts']==322
    assert s['budget']-cand['reserve']==54 and cand['friction']==1900
    assert 310+6+2+4==322 and 310+6+2+16+1==335
    # Tiny teaching example in CONTRACT and ALGORITHM.
    assert 3100-200+5000==7900==-600+1900+max(4800+600-1900,3100+600-200)+5000-1900
    assert 3000+700<=5000<3000+3000
    tab=SOURCE/'observations.csv'
    assert sha256(tab.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==PIN==summary['table_sha256']
    seeds=read(SOURCE/'seeds.json')
    assert len(set(seeds))==len(seeds)==100 and 3701 not in seeds
    groups=defaultdict(dict)
    with tab.open(encoding='utf8',newline='') as f:
        for row in DictReader(f):
            i,sc,k=int(row['seed']),row['scenario'],row['method']
            assert i in seeds and sc in PHASES and k in NAMES and k not in groups[i,sc]
            v={c:int(row[c]) for c in 'friction contacts gross realized spend reserve gain score bound dropped moved changed kept added'.split()}
            assert v['score']==v['gain']-v['friction']<=v['bound']
            assert v['realized']==v['gross']-v['spend']-v['friction']
            assert v['friction']==600*v['dropped']+50*v['moved']+200*v['changed']
            assert 0<=v['spend']<=v['reserve'] and v['contacts']==sum(v[c] for c in ['added','kept','moved','changed'])
            groups[i,sc][k]=dict(v,reference=row['reference'],recommendation=row['recommendation'])
    assert len(groups)==400 and all(set(g)==set(NAMES) for g in groups.values())
    by_seed=defaultdict(list)
    refs=Counter()
    results=[]
    stats=summary['statistics']
    for sc in PHASES:
        rows=[]
        for i in seeds:
            g=groups[i,sc]
            k=max(NAMES[:-1],key=lambda n:g[n]['score'])
            refs[k]+=1
            a,b=g['candidate'],g[k]
            assert all(z['reference']==k and z['recommendation']==('candidate' if a['score']>b['score'] else k)
                       for z in g.values())
            d={f:a[f]-b[f] for f in ['score','realized','friction','gross','spend']}
            d['gap']=a['bound']-a['score']
            rows.append(d)
            by_seed[i].append(d['realized'])
            if (sc,i) in [('contraction',1076052039),('combined',1475142021)]:
                assert [d[f] for f in ['score','gross','spend','friction','realized']]==(
                    [30518,-63797,200989,-53900,-210886] if sc=='contraction'
                    else [15784,92020,-71601,-26400,190021])
        w=stats['scenarios'][sc]
        r=dict(plan=mean(z['score'] for z in rows),net=mean(z['realized'] for z in rows),
               free=mean(z['realized']+z['friction'] for z in rows),
               double=mean(z['realized']-z['friction'] for z in rows),
               reached=sum(not z['gap'] for z in rows),
               reversals=sum(z['score']>0>z['realized'] for z in rows),
               wins=sum(z['realized']>0 for z in rows),ties=sum(z['realized']==0 for z in rows))
        assert list(r.values())==[w['plan']['mean'],w['delta']['mean'],w['free'],w['double'],
            w['reached'],len(w['reversed']),w['delta']['wins'],w['delta']['ties']]
        results.append(r)
    assert refs=={'protect':43,'rebuild':357}
    assert sum(r['reversals'] for r in results)==138 and sum(r['reached'] for r in results)==5
    D=[mean(by_seed[i]) for i in seeds]
    width=float(t.ppf(.975,99))*statistics.stdev(D)/sqrt(len(D))
    p=stats['primary']
    assert abs(p['mean']-mean(D))<1e-9
    assert all(abs(x-y)<1e-7 for x,y in zip(p['ci95'],[mean(D)-width,mean(D)+width]))
    assert abs(2*t.sf(abs(mean(D))*10/statistics.stdev(D),99)-p['p_two_sided'])<1e-12
    assert sum(x>0 for x in D)==70 and sum(x<0 for x in D)==30
    assert statistics.median(D)==p['median'] and abs(statistics.quantiles(D,n=10,method='inclusive')[0]-p['p10'])<1e-7
    free=mean(r['free'] for r in results)
    saved=mean(D)-free
    assert round(-100*free/saved,2)==33.73 and round(saved,2)==10556.88
    hist=[sum(lo<=v<hi for v in D) for lo,hi in [(-1e9,-20000),(-20000,0),(0,20000),(20000,40000),(40000,1e9)]]
    assert sum(hist)==100
    for doc,tokens in [('quality/dispatch_stats/README.md',['3.360,61','10.666,45','6.141,67','7.641,02']),
                       ('quality/replan/README.md',['116 kiểm thử','192 lịch']),
                       ('dispatch/ALGORITHM.md',['1.417.662','1.417.822','1.417.870','1.603','397']),
                       ('dispatch/evidence/REPORT.md',['6.995,57','3.274,73','10.716,41','138/400'])]:
        txt=(ROOT/doc).read_text(encoding='utf8')
        assert all(x in txt for x in tokens),doc
    return dict(notice=NOTICE,blocked=counts,primary=p,scenarios=results,hist=hist,free=free,saved=saved,
                double=mean(r['double'] for r in results),plans={k:{f:z for f,z in v.items() if f!='rows'}
                for k,v in s['plans'].items()},final=final)



def vi(n,d=0,sign=False):
    return format(n, ('+' if sign else '')+',.'+str(d)+'f').translate(str.maketrans('.,-',',.−'))


def check_wording(s, where):
    # A generated block is not evidence of a change of mind by a customer.
    lowered = " ".join(s.lower().split())
    for term in ("rút đồng ý", "rút quyền", "rút lại", "rút sự đồng ý", "thu hồi quyền"):
        assert term not in lowered, (where, term)


def audit_file(path,data,manifest=None):
    def strings(node):
        return [p.text or '' for p in node.findall('.//{*}t')]
    assert path.is_file()
    slug=sha256(path.read_bytes()).hexdigest()
    tables={}
    texts={}
    cues=0
    with ZipFile(path) as z:
        assert z.testzip() is None
        assert len([p for p in z.namelist() if p.startswith('ppt/slides/slide') and p.endswith('.xml')])==16
        assert not any(b'TargetMode="External"' in z.read(k) for k in z.namelist() if k.endswith('.rels'))
        for i in range(1,17):
            node=ET.fromstring(z.read(f'ppt/slides/slide{i}.xml'))
            texts[i]=' '.join(strings(node))
            assert texts[i].count(NOTICE)==1 and '3.13' not in texts[i]
            if i>1:
                assert 'Nguồn từ' in texts[i],i
            notes=ET.fromstring(z.read(f'ppt/notesSlides/notesSlide{i}.xml'))
            body,=[sp for sp in notes.findall('.//{*}sp') if sp.find('.//{*}ph[@type="body"]') is not None]
            paras=body.findall('.//{*}txBody/{*}p')
            lines=[''.join(strings(q)) for q in paras]
            assert lines[0]=='Notes'
            j=lines.index('Sources')
            assert lines[j-2:j]==['',''] and j>=6 and len(lines)>j
            assert all(paras[h].find('.//{*}rPr').get('b')=='1' for h in [0,j])
            for h in [*range(1,j-2),*range(j+1,len(lines))]:
                assert paras[h].find('.//{*}buChar') is not None and lines[h]
            cues+=j-3
            assert '3.13' not in str(lines)
            check_wording(texts[i]+' '+' '.join(lines), f'slide/notes {i}')
            if i == 2:
                b = data['blocked']
                assert f"{b['total']} mã bị chặn, {b['consent']} khách từng đồng ý liên hệ và {b['no_consent']} khách chưa đồng ý" in texts[i]
                assert f"Chỉ {b['scheduled']} người trong nhóm đầu có lịch" in texts[i]
                assert f"{b['outside']} mã ngoài lịch, {b['outside_consent']} khách từng đồng ý" in ' '.join(lines)
                assert '319 việc' in ' '.join(lines) and 'dispatch/market.py' in ' '.join(lines)
            if i == 10:
                assert 'Tỷ lệ chặn tính trên toàn bộ 1.000 mã khách' in texts[i]
            if manifest:
                spec=manifest['content'][i-1]
                assert lines==['Notes',*spec['cues'],'','','Sources',*spec['sources']],i
                for key in ('title','subtitle','source'):
                    if key in spec:
                        assert ' '.join(spec[key].split()) in ' '.join(texts[i].split()),(i,key)
            if i<=4:
                assert all(x not in texts[i]+' '.join(lines) for x in ('7.277','1.188.961','1.196.238'))
            tbl=node.findall('.//{*}tbl')
            if tbl:
                assert len(tbl)==1
                tables[i]=[[''.join(strings(cell)) for cell in tr.findall('{*}tc')] for tr in tbl[0].findall('{*}tr')]
            assert len(node.findall('.//{*}chart'))==int(i in [9,11,12])
        assert list(tables)==[2,3,4,5,6,7,10,12,13,14,15]
        if manifest:
            assert tables=={q['page']:q['values'] for q in manifest['checks']}
        assert tables[2][-1]==['Mã trong danh sách chặn','0',str(data['blocked']['total'])]
        assert [row[-1] for row in tables[10]]==['Tỷ lệ chặn','0%','10%','0%','6%']
        assert tables[10][2][0]==tables[12][2][0]=='Chặn liên hệ'
        assert [r[1] for r in tables[3][1:]]==['310','6','2','1','16','335']
        assert [r[3] for r in tables[3][1:]]==['0','1.200','100','600','0','1.900']
        for r,key in enumerate(('contacts','reserve','gain','friction','score'),1):
            assert tables[4][r][1:]==[vi(data['plans'][k][key]) for k in ('candidate','rebuild')]
        for r,key in enumerate(('gross','spend','friction','realized'),1):
            source=data['plans'] if key=='friction' else data['final']
            a,b=[source[k][key] for k in ('candidate','rebuild')]
            assert tables[5][r][1:]==[vi(a),vi(b),vi(a-b,sign=True)]
        assert [r[-1] for r in tables[7][1:]]==['−600','3.500','3.100','1.900','7.900']
        assert [r[1:] for r in tables[12][1:]]==[[vi(s['plan'],2,True),vi(s['net'],2,True)] for s in data['scenarios']]
        assert [r[-1] for r in tables[13][1:]]==[vi(x,2,True) for x in (data['free'],data['primary']['mean'],data['double'])]
        assert [r[1:] for r in tables[14][1:]]==[[vi(a,0,True),vi(b,0,True)] for a,b in
             [(30518,15784),(-63797,92020),(200989,-71601),(-53900,-26400),(-210886,190021)]]
        for i,words in {2:['16 việc','1.320.000'],3:['310 trong 335 việc','322 lượt'],4:['+8.422'],5:['−7.277'],
                        6:['7.900','3.700'],9:['1.417.870','1.417.822','48 đồng'],
                        11:['6.995,57','3.274,73','10.716,41','−11.773,60'],
                        12:['138','400'],13:['33,73%','10.556,88'],15:['3.360,61','10.666,45'],16:['16 việc phải hủy']}.items():
            assert all(w in texts[i] for w in words),i
        expected=[[208,48,48],data['hist'],[s['reversals'] for s in data['scenarios']]]
        assert len([n for n in z.namelist() if n.endswith('.xlsx')])==3
        for i,series in enumerate(expected,1):
            chart=ET.fromstring(z.read(f'ppt/slides/charts/chart{i}.xml'))
            assert [float(v.text) for v in chart.findall('.//{*}val/{*}numRef/{*}numCache/{*}pt/{*}v')]==series
            cats=[p.text for p in chart.findall('.//{*}cat/{*}strRef/{*}strCache/{*}pt/{*}v')]
            check_wording(' '.join(chart.itertext()), f'chart {i}')
            if i==3:
                assert cats==[r[0] for r in tables[12][1:]]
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
                check_wording(' '.join(ss), f'workbook {i}')
                assert NOTICE in cells['A'+str(len(series)+3)]
    return dict(notice=NOTICE,sha256=slug,slides=16,tables=len(tables),charts=len(expected),
                notes=16,cues=cues,rows=2400,blocked=data['blocked'],precommit_no_reveal=True,verified=True)


if __name__=='__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if not __debug__:
        raise RuntimeError('Do not disable checks with -O')
    data=evidence()
    if sys.argv[1:]==['--data']:
        print(json.dumps(data))
    else:
        file=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'Dispatch_Brief.pptx'
        actual=read(Path(sys.argv[2])) if len(sys.argv)>2 else None
        result=audit_file(file,data,actual)
        print(json.dumps(result,ensure_ascii=False,indent=2))

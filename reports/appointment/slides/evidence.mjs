// Check the public extracts without importing the trial, a solver or an outcome generator.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

export const here=path.dirname(fileURLToPath(import.meta.url));
export const root=path.resolve(here,'../../..');
export const notice='Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận';
export const paths={
  independent:'reports/appointment/trial/independent.json',
  summary:'reports/appointment/trial/summary.json', plan:'reports/appointment/trial/plan.json',
  manifest:'reports/appointment/trial/manifest.json', csv:'reports/appointment/trial/observations.csv',
  incident:'reports/appointment/incident/README.md', old:'reports/appointment/incident/PLAN.json',
  protocol:'research/appointment_trial/PROTOCOL.md', method:'research/appointment_trial/README.md',
  review:'quality/appointment_review/README.md',
};
export const sha=data=>createHash('sha256').update(data).digest('hex');
const eq=assert.deepStrictEqual;
const near=(a,b)=>assert(Math.abs(a-b)<1e-8,'Aggregates differ');
const text=Object.fromEntries(Object.entries(paths).map(([key,name])=>[key,
  fs.readFileSync(path.join(root,name),'utf8').replace(/\r\n/g,'\n')]));
export const sources=Object.fromEntries(Object.entries(text).map(([k,t])=>[paths[k],sha(t)]));
export const summary=JSON.parse(text.summary);
const manifest=JSON.parse(text.manifest);
export const independent=JSON.parse(text.independent);
eq(sha(text.independent),'64d8ccef9500cc6c62811b1ac5a47cff37e7168273148b348758268dbaf0d3b8');
eq(Object.keys(summary).length,9);
for(const [key,value] of Object.entries(summary))eq(independent[key],value);
eq(independent.verified,true);
eq(independent.audited,{shifts:1024,jobs:147456,method_ledgers:4096,method_items:589824,
  selections:3072,rows:4096,regions:4096,status4_regions:1});
eq(independent.status4,[{index:528,region:0,nodes:160,columns:63,chosen:17,source:'mip',max_error:0}]);
export const pins={
  code_sha256:'8e73020609f17df2e1fd671a0244bb068d5558746b4cd3778a665db8a79fb8e0',
  plan_sha256:'18e2cb823da39c10a0e1e51bdd45d179829b18c2375054a8a240504a7c4f7fa5',
  seal:'538abeed558b1c631730bebe281fa6a324fd425475c07dfcfb4aa07835bcfcc2'
};
for(const obj of [manifest,summary]){
  eq([obj.count,obj.schema,obj.notice],[1024,'p07-appointments/2',notice]);
  for(const [k,v] of Object.entries(pins)) eq(obj[k],v);
}
eq(sha(JSON.stringify(manifest.sources,Object.keys(manifest.sources).sort())),pins.code_sha256);
for(const k of ['plan','csv','summary']) eq(sources[paths[k]],manifest.files[path.basename(paths[k])]);
eq(sources[paths.plan],pins.plan_sha256);
eq(sources[paths.old],'a6db2d7df2b83af560deab0921b21e8c2178ab330326171d2da3f2cc15555a4e');
const plan=JSON.parse(text.plan),old=new Set(JSON.parse(text.old));
eq([plan.length,new Set(plan).size,old.size],[1024,1024,1024]);
assert(plan.every(x=>Number.isInteger(x)&&x>=1_000_000&&x<=2**31-1&&!old.has(x)));
assert(text.protocol.includes('1,6463444953385555')&&text.protocol.includes('14.000'));
assert(text.incident.includes('330 bản ghi')&&text.incident.includes('**0** bản ghi chấm điểm'));
assert(text.review.includes('30 ca')&&text.review.includes('8 thắng, 19 hòa, 3 thua'));
const lines=text.csv.trimEnd().split('\n');
const cols=lines.shift().split(',');
eq(cols.join(' '),'index seed policy selected delay fee cohort score cancelled delayed bad utility ref_score ref_cancelled ref_delayed ref_bad ref_utility d_score d_bad d_utility timeout notice');
eq(lines.length,4096);
export const arms=['R30','candidate','R0','R60'];
const params=[[30,14000],[30,14000],[30,0],[60,14000]];
const choices=['reference','candidate','p07','baseline'];
const rows=lines.map((line,i)=>{
  const fields=line.split(',');
  eq(fields.length,cols.length);
  const r=Object.fromEntries(fields.map((s,j)=>{
    const k=cols[j];
    if(['policy','selected','notice'].includes(k))return [k,s];
    assert(/^-?\d+$/.test(s)&&Number.isSafeInteger(Number(s))); return [k,Number(s)];
  }));
  eq([r.index,r.seed,r.policy,r.delay,r.fee,r.notice],
     [Math.floor(i/4),plan[Math.floor(i/4)],arms[i%4],...params[i%4],notice]);
  assert(choices.includes(r.selected)&&r.cohort>0&&r.cohort<=144&&[0,1].includes(r.timeout));
  if(r.policy==='candidate')eq(r.selected,'candidate');
  for(const pre of ['','ref_']){
    const x=k=>r[pre+k];
    eq(x('cancelled')+x('delayed'),x('bad'));
    assert(x('cancelled')>=0&&x('delayed')>=0&&x('bad')<=r.cohort);
    eq(x('score')-x('bad')*r.fee,x('utility'));
  }
  for(const k of ['score','bad','utility'])eq(r['d_'+k],r[k]-r['ref_'+k]);
  if(r.selected==='reference') for(const k of ['score','bad','utility','delayed','cancelled'])eq(r[k],r['ref_'+k]);
  return r;
});
for(let start=0;start<rows.length;start+=4){
  const group=rows.slice(start,start+4);
  for(const r of group){
    for(const k of ['cohort','ref_score','ref_cancelled','timeout'])eq(r[k],group[0][k]);
    assert(group[3].ref_delayed<=group[0].ref_delayed);
    if(r.delay===30)eq(r.ref_delayed,group[0].ref_delayed);
    for(const other of group)if(other.selected===r.selected){
      for(const k of ['score','cancelled'])eq(r[k],other[k]);
      if(other.delay===r.delay)eq(r.delayed,other.delayed);
      if(other.delay>r.delay)assert(r.delayed>=other.delayed);
    }
  }
}
export const detail=summary.policies;
export const main=detail.R30;
const sum=v=>v.reduce((x,y)=>x+y,0);
const mean=v=>sum(v)/v.length;
const count=(g,test)=>g.filter(test).length;
for(const [i,a] of arms.entries()){
  const g=rows.filter(r=>r.policy===a),p=detail[a];
  eq([g.length,p.n,p.delay,p.fee],[1024,1024,...params[i]]);
  for(const c of choices)eq(p.selected[c],count(g,r=>r.selected===c));
  for(const [key,prefix] of [['chosen',''],['reference','ref_']]){
    const q=p[key];
    eq(q.cohort,sum(g.map(r=>r.cohort)));
    eq(q.shifts_with_bookings,g.length);
    for(const k of ['score','utility','bad','cancelled','delayed']){
      eq(q.totals[k],sum(g.map(r=>r[prefix+k])));
      eq(q.means[k],q.totals[k]/g.length);
    }
    near(q.pooled_bad_rate,q.totals.bad/q.cohort);
    near(q.mean_bad_rate,mean(g.map(r=>r[prefix+'bad']/r.cohort)));
  }
  for(const key of ['d_score','d_utility','d_bad']){
    const v=g.map(r=>r[key]),w=key==='d_bad'?-1:1, q=p[key];
    eq([q.sum,q.min,q.max,q.mean],[sum(v),Math.min(...v),Math.max(...v),mean(v)]);
    eq(q.min_seed,g[v.indexOf(q.min)].seed);eq(q.max_seed,g[v.indexOf(q.max)].seed);
    eq([q.wins,q.ties,q.losses],[count(v,x=>x*w>0),count(v,x=>!x),count(v,x=>x*w<0)]);
    near(q.sd,Math.sqrt(sum(v.map(x=>(x-q.mean)**2))/(v.length-1)));
  }
  eq(count(g,r=>r.d_utility>0&&r.d_bad>0),p.gain_but_more_bad);
  eq(count(g,r=>r.d_score>0&&r.d_bad>0),p.score_up_but_more_bad);
}
export const primary=summary.primary;
const critical=1.6463444953385555;
eq([primary.critical,primary.df,primary.confidence,primary.reference,primary.policy],
  [critical,1023,0.95,'reference','R30']);
const g=rows.filter(r=>r.policy==='R30');
for(const key of ['d_utility','d_bad']){
  const utility=key==='d_utility';
  const d=main[key];
  const value=d.mean+(utility?-1:1)*critical*d.sd/32;
  near(value,utility?primary.lower_utility:primary.upper_bad);
  const N=1024n,T=16463444953385555n,D=10n**16n;
  const v=g.map(x=>BigInt(x[key]));
  const total=v.reduce((a,b)=>a+b,0n),sq=v.reduce((a,b)=>a+b*b,0n);
  const spread=N*sq-total**2n;
  const margin=(total*D)**2n*(N-1n)-spread*T*T;
  const flag=utility?total>0n&&margin>0n:total<=0n&&margin>=0n;
  eq(flag,utility?primary.utility_ok:primary.bad_ok);
  assert(flag && spread>0n);
}
eq(primary.promising,primary.utility_ok&&primary.bad_ok);
export const joint=[1,0,-1].map(x=>[-1,0,1].map(y=>count(g,r=>Math.sign(r.d_utility)===x&&Math.sign(r.d_bad)===y)));
eq(joint,[[218,41,54],[0,546,0],[22,42,101]]);
eq([main.chosen.cohort,main.score_up_but_more_bad,main.multiple_best],[66070,71,44]);
const harm=g.filter(r=>r.d_utility>0&&r.d_bad>0);
export const example=harm.find(r=>r.d_bad===Math.max(...harm.map(t=>t.d_bad)));
export const low=g.find(r=>r.d_utility===main.d_utility.min);
eq([example.index,example.d_utility,example.d_bad,low.index,low.d_utility],[824,46153,4,600,-177870]);
eq(g.filter(t=>t.timeout).map(r=>[r.index,r.selected]),[[528,'reference']]);
eq(summary.resources.limits,{any:1,lp:0,mip:1,p07:0});
eq(summary.resources.elapsed_ns,sum(Object.entries(summary.resources.stages_ns)
  .filter(([k])=>!k.includes('cpu')).map(([,v])=>v)));
export const number=(x,k=0)=>Math.abs(x).toLocaleString('vi-VN',{minimumFractionDigits:k,maximumFractionDigits:k,useGrouping:true});
export const signed=(x,k=0)=>(x<0?'−':x>0?'+':'')+number(x,k);
export const percent=(x,k=2)=>number(x*100,k)+'%';

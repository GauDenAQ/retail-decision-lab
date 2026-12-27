// Read only the named public reports. This module never imports the optimizer.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

export const here = path.dirname(fileURLToPath(import.meta.url));
export const root = path.resolve(here, '../../..');
export const notice = 'Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận';
export const sources = {};
export function sha(bytes) { return createHash('sha256').update(bytes).digest('hex'); }
const read = name => {
  const text = fs.readFileSync(path.join(root, name), 'utf8').replace(/\r\n/g, '\n');
  sources[name] = sha(text);
  return text;
};
export const paths = {
  results:'reports/scale_study/scale-10m.json', status:'reports/scale_study/10m-status.json',
  audit:'reports/scale_study/10m-independent.json', csv:'quality/scale_claims/extended_cases.csv',
  claims:'quality/scale_claims/extended_claims.json', method:'quality/scale_claims/README.md',
  protocol:'research/scale_trial/PROTOCOL.md', registration:'research/scale_trial/registration.json',
  portability:'quality/scale_portability/README.md', linux:'quality/scale_portability/linux-cases.json',
};
const json = name => JSON.parse(read(paths[name]));
const report = json('results'), status = json('status'), audit = json('audit');
export const stats = json('claims'), reg = json('registration');
const protocol = read(paths.protocol), method = read(paths.method), port = read(paths.portability);
const linux = json('linux');
const lines = read(paths.csv).trimEnd().split('\n');
const cols = lines.shift().split(',');
assert(!cols.includes('seed') && new Set(cols).size === cols.length);
const rows = lines.map(line => {
  const values = line.split(','); // This version has neither quoted fields nor embedded commas.
  assert.equal(values.length, cols.length);
  return Object.fromEntries(cols.map((k,i) => {
    const v = values[i];
    if (['stage','prefix_choice','final_choice','disclaimer'].includes(k)) return [k,v];
    assert(v !== '' && Number.isFinite(Number(v)));
    if (/^-?\d+$/.test(v) && !Number.isSafeInteger(Number(v))) return [k,BigInt(v)];
    return [k,Number(v)];
  }));
});
const equal = assert.deepEqual;
const near = (x,y) => assert(Math.abs(x-y)<1e-7, String(x)+' != '+String(y));
equal(report.dry,false); equal(audit.dry,false); equal(status.dry,false);
equal([audit.verified,status.ok,status.mode,status.failure],[true,true,'CHECKED',null]);
equal([report.stage,status.stage,stats.last_stage],['10m','10m','10m']);
equal([report.unit,audit.unit,stats.unit],['VND','VND','VND']);
for(const o of [report,status,audit,stats]) {
  equal(o.disclaimer,notice); equal(o.primary,report.primary);
}
equal([report.primary.hits,report.primary.zero,report.primary.confirmed],[30,0,true]);
assert(20n*BigInt(stats.primary.numerator)<=BigInt(stats.primary.denominator));
for(const o of [report,status,stats]){
  equal(o.registration,sources[paths.registration]); equal(o.head,stats.head);
}
equal(report.zip.sha256,stats.zip_sha256);
equal(status.completed,{'100k':30,'1m':3,'10m':1});
equal([reg.products,reg.threads,reg.machine.os],[50,1,'Windows']);
assert(protocol.includes('5G₁ ≤ 4G₀') && protocol.includes('số đạt ≥ 20') && protocol.includes('không hoàn lại'));
assert(method.includes('25.000.000b') && method.includes('600b, 1.500b, 2.200b'));
equal([rows.length,report.cases.length,audit.cases.length],[34,34,34]);
for (const [k,r] of rows.entries()) {
  const a=report.cases[k], b=audit.cases[k], m=a.metrics;
  equal(r.disclaimer,notice);
  for (const item of [a,b]) equal([item.stage,item.index+1,item.n],[r.stage,r.position,r.n]);
  equal([r.blocks,a.blocks,r.required_violations],[r.n/10000,r.n/10000,0]);
  for (const t of [m,b]) {
    equal([t.edges,t.g0,t.g1,t.hit,t.free_blocks],[r.edges,r.G0_vnd,r.G1_vnd,true,r.free_over_blocks]);
    for(const name of ['prefix','final']) {
      equal(t[name],{winner:r[name+'_choice'],lower_vnd:r[name+'_L_vnd'],upper_vnd:r[name+'_U_vnd'],gap_vnd:r[name+'_gap_vnd']});
    }
  }
  equal(m.lower,{v0:r.L0_vnd,pooled:r.Lpooled_vnd,free:r.Lfree_vnd});
  equal(m.upper,{v0:r.U0_vnd,nested:r.Unested_vnd,shared:r.Ushared_vnd});
  equal(m.free_max,[0,0,0,r.free_max_cash_vnd]);
  equal(m.stopped,b.stopped);
  for(const policy of ['v0','pooled','free']) {
    equal(r[policy+'_code2'],m.search_codes[policy][2]);
    equal(r[policy+'_code2'],m.stopped.filter(t=>t[1]===policy && t[2]===2).length);
  }
  equal([r.G0_vnd,r.G1_vnd],[r.U0_vnd-r.L0_vnd,r.Unested_vnd-r.Lpooled_vnd]);
  equal([r.upper_drop_vnd,r.lower_gain_vnd],[r.U0_vnd-r.Unested_vnd,r.Lpooled_vnd-r.L0_vnd]);
  equal(r.gap_reduction_vnd,r.upper_drop_vnd+r.lower_gain_vnd);
  equal(r.gap_reduction_vnd,r.G0_vnd-r.G1_vnd);
  near(r.gap_reduction_pct,100*r.gap_reduction_vnd/r.G0_vnd);
  near(r.lower_gain_pct,100*r.lower_gain_vnd/r.L0_vnd);
  equal(r.hit,Number(r.G0_vnd>0 && 5*r.G1_vnd<=4*r.G0_vnd && r.lower_gain_vnd>=0));
  equal(r.cost_of_prefix_low_vnd,Math.max(0,r.final_L_vnd-r.prefix_U_vnd));
  equal(r.cost_of_prefix_high_vnd,r.final_U_vnd-r.prefix_L_vnd);
  const e=status.history[a.checked_event], done=status.history[a.done_event];
  equal([e.kind,e.stage,done.kind,done.stage],['CHECKED',r.stage,'DONE',r.stage]);
  near(e.data.timing[a.index].elapsed_s,r.seconds_charged);
  near(r.seconds_done+r.seconds_recheck,r.seconds_charged);
  near(r.seconds_charged,a.resources.charged_s); near(r.peak_mib,a.resources.recorded_peak_mib);
}
export const stages=['100k','1m','10m'].map(id=>{
  const set=rows.filter(r=>r.stage===id), s=stats.stages[id];
  equal(s.config,reg.stages[id]); equal(set.length,s.config.count);
  for(const field of ['gap_reduction_pct','lower_gain_pct','lower_gain_vnd']){
    near(set.reduce((x,r)=>x+r[field],0)/set.length,s.distribution[field].mean);
  }
  near(Math.max(...set.map(r=>r.seconds_charged)),s.distribution.seconds_charged.high);
  near(Math.max(...set.map(r=>r.peak_mib)),s.distribution.peak_mib.high);
  equal(set.filter(r=>r.free_over_blocks>0).length,s.free_over_any);
  return s;
});
export const [small,medium,large] = stages;
export const [case18,case24,big] = [rows[17],rows[23],rows[33]];
equal([case18.position,case24.position,big.stage],[18,24,'10m']);
equal([stats.campaign.sample_size,stats.campaign.distinct_blocks,stats.campaign.blocks],[30,1470,1600]);
equal([big.gap_reduction_pct.toFixed(4), big.lower_gain_pct.toFixed(6)],['94.0803','0.005273']);
equal([big.prefix_choice,big.final_choice,big.free_over_blocks],['pooled','free',392]);
equal([case18.upper_drop_vnd,case18.prefix_gap_vnd,case24.cost_of_prefix_low_vnd],[-747,353,5702]);
export const linuxStats=[linux.length,linux.filter(x=>x.exact_record).length,
  linux.flatMap(x=>x.observations).length,linux.flatMap(x=>x.observations).filter(x=>x.changed.length===0).length];
equal(linuxStats,[15,5,78,64]);
assert(port.includes('Không có lựa chọn hay cận nguyên thay đổi') && port.includes('64 ULP'));
export const number=(v,d=0)=>v.toLocaleString('vi-VN',{minimumFractionDigits:d,maximumFractionDigits:d,useGrouping:true});
export const pct=(v,d)=>number(v,d)+'%';

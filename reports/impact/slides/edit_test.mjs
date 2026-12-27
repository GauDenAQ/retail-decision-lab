/** Round-trip edits in a separate QA directory. Never replace the input deck. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { join } from 'node:path';
import JSZip from 'jszip';
import { FileBlob, PresentationFile, SpreadsheetFile } from '@oai/artifact-tool';

const [source,name]=process.argv.slice(2);
assert.ok(source);
assert.match(name || '',/^[a-z0-9_-]{1,24}$/);
const dir=join(process.env.TMP_DIR,name);
await mkdir(dir);
const hash=async file=>createHash('sha256').update(await readFile(file)).digest('hex');
const digest=await hash(source);
const open=async f=>PresentationFile.importPptx(await FileBlob.load(f));
const deck=await open(source);
const cover=d=>d.slides.items[0].shapes.items.find(x=>x.name==='Product');
const cell=d=>d.slides.items[2].tables.items[0].getCell(2,0);
const series=d=>d.slides.items[8].charts.items[0].series.getItemAt(0);
const text='P10 · Bản kiểm sửa';
const marker='Hướng dẫn thử';
const updated=[44.5,96.25,95.7];
assert.equal(cell(deck).value,'Hướng dẫn số');
assert.deepEqual(series(deck).values,[14.5,96.25,95.7]);
cover(deck).text=text;
cell(deck).value=marker;
series(deck).values=updated;
// An imported series and its original embedded workbook are separate edit surfaces.
const draft=join(dir,'series_change.pptx');
await (await PresentationFile.exportPptx(deck)).save(draft);
const modified=await JSZip.loadAsync(await readFile(draft));
const entry=modified.file(/\/embeddings\/package\.xlsx$/)[0];
const data=await SpreadsheetFile.importXlsx(await entry.async('uint8array'));
const range=data.worksheets.getItemAt(0).getRange('B2:B4');
range.values=updated.map(n=>[n]);
const xlsx=join(dir,'series_change.xlsx');
await (await SpreadsheetFile.exportXlsx(data)).save(xlsx);
modified.file(entry.name,await readFile(xlsx));
const out=join(dir,'edited.pptx');
await writeFile(out,await modified.generateAsync({type:'nodebuffer',compression:'DEFLATE'}));
const after=await open(out);
assert.equal(cover(after).text.toString(),text);
assert.equal(cell(after).value,marker);
assert.deepEqual(series(after).values,updated);
const zip=await JSZip.loadAsync(await readFile(out));
const embedded=zip.file(/\/embeddings\/package\.xlsx$/);
assert.equal(embedded.length,1);
const book=await SpreadsheetFile.importXlsx(await embedded[0].async('uint8array'));
const sheet=book.worksheets.getItemAt(0);
const values=sheet.getRange('B2:B4').values.flat();
assert.deepEqual(values,updated);
for(const page of [1,3,9]){
  const img=await after.export({slide:after.slides.items[page-1],format:'png',scale:1});
  await writeFile(join(dir,'edited-'+page+'.png'),new Uint8Array(await img.arrayBuffer()));
}
assert.equal(await hash(source),digest);
const result={notice:'Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận',
              sourceSha256:digest,originalUnchanged:true,coverText:text,tableCell:marker,
              editedChartValues:updated,reopenedWorkbookValues:values};
await writeFile(join(dir,'edit.json'),JSON.stringify(result,null,2));
console.log(result);

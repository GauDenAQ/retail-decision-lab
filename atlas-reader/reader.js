'use strict';
const $=id=>document.getElementById(id);
const rows=JSON.parse($('records').textContent);
const hot=['C17','O14','O32','C24'];
const fold=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d');
const clean=s=>s.replace(/\[([^\]]+)\]\([^)]+\)/g,'$1').replace(/\*\*|`/g,'');
const rank=s=>hot.includes(s)?hot.indexOf(s):10;
const source='@BASE@/';
let selected;
function render(row){
  $('empty').hidden=!!row;
  $('detail').hidden=!row;
  selected=row;
  for(const b of $('list').children)b.setAttribute('aria-current',String(b.dataset.code===row?.code));
  if(!row)return;
  for(let [k,f] of Object.entries({code:'code',topic:'chapter',decision:'decision',model:'candidate',criterion:'criterion',shock:'shock',data:'data'})){
    $(k).textContent=clean(row[f]);
  }
  $('dataField').hidden=row.code[0]==='C';
  $('ref').href=source+row.source.replace('#L','?plain=1#L');
  const extra={
    C17:['Đã kiểm phép ghép một–một trên ma trận nhỏ. Chưa kiểm khoản gộp hoặc thử nghiệm theo tuần.','receipts/README.md','Mở ca ghép đơn'],
    C24:['Đã dừng theo tiêu chí công bố trước. Xem thêm trường hợp thay đổi bên mua chậm trả.','invoices/AUDIT.md','Đọc phản ví dụ'],
    O14:['P11 có mô hình cho hộ kinh doanh. Đề cương B về số dư tăng thêm chưa chạy.','VIETINBANK.md','Xem đề cương B'],
    O32:['Đề cương C chưa chạy. Dừng khi đoạn nguồn sai nội dung dù vẫn đúng quyền và còn hiệu lực.','VIETINBANK.md','Xem đề cương C']
  }[row.code];
  $('hint').textContent=extra?extra[0]:'Liên hệ với 16 bài gốc · '+row.prior;
  $('extra').hidden=!extra;
  if(extra){
    $('extra').textContent=extra[2]+' ↗';
    $('extra').href=source+extra[1];
  }else $('extra').removeAttribute('href');
}
function view(want){
  const term=fold($('q').value.trim());
  const items=rows.filter(r=>(!$('area').value||r.code[0]===$('area').value)
     &&(!$('chapter').value||r.chapter===$('chapter').value)
     &&(!term||fold([r.code,r.chapter,r.decision,r.candidate,r.data,r.criterion,r.prior].join(' ')).includes(term)));
  items.sort((a,b)=>($('sort').value?0:rank(a.code)-rank(b.code))||a.code.localeCompare(b.code));
  $('count').textContent=items.length+' / '+rows.length+' câu hỏi';
  $('list').replaceChildren();
  for(const r of items){
    const btn=document.createElement('button');
    btn.className='item';btn.dataset.code=r.code;
    const id=document.createElement('span');id.textContent=r.code;id.className='num';
    const name=document.createElement('span');name.textContent=clean(r.decision);
    btn.append(id,name);btn.onclick=()=>{render(r);showMobile();};$('list').append(btn);
  }
  $('list').scrollTop=0;
  render(items.find(r=>r.code===want)||items[0]);
  const hit=$('list').querySelector('[aria-current=true]');
  sizeList();
  if(hit&&want)$('list').scrollTop=hit.offsetTop-$('list').firstElementChild.offsetTop;
}
function sizeList(){
  const list=$('list');
  list.style.maxHeight='';
  const limit=list.clientHeight;
  const buttons=Array.from(list.children);
  let h=0;
  for(const b of buttons){
    let next=b.getBoundingClientRect().bottom-buttons[0].getBoundingClientRect().top;
    if(next>limit+1&&h)break;
    h=next;
  }
  if(h&&h<limit)list.style.maxHeight=Math.ceil(h)+'px';
}
window.addEventListener('resize',sizeList);
function chapters(){
  const s=$('chapter');
  s.replaceChildren(new Option('Tất cả nhóm',''));
  const available=rows.filter(r=>!$('area').value||r.code[0]===$('area').value);
  for(const c of new Set(available.map(r=>r.chapter)))s.add(new Option(c,c));
}
function reset(want){$('q').value='';$('area').value='';$('sort').value='';chapters();view(want);}
$('clear').onclick=()=>reset();
$('area').onchange=()=>{chapters();view();};
$('chapter').onchange=()=>view();
$('q').oninput=()=>view();
$('sort').onchange=()=>view();
function showMobile(){if(window.innerWidth<=875)$('detail').scrollIntoView({block:"start"});}
for(const b of document.querySelectorAll('.hot button'))b.onclick=()=>{reset(b.textContent);showMobile();};
$('save').onclick=()=>{
  if(!selected)return;
  const url=URL.createObjectURL(new Blob([selected.card],{type:'text/markdown;charset=utf-8'}));
  const link=document.createElement('a');link.download='RDL-'+selected.code+'.md';link.href=url;
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
};
reset(location.hash.slice(1));
window.addEventListener('hashchange',()=>reset(location.hash.slice(1)));

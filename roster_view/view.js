const el = id => document.getElementById(id);
const names = ["Cố định","Cân bằng","Dự báo"];
const fmt = (n,d = 2) => n.toLocaleString("vi-VN", {maximumFractionDigits:d});
const titles = names.map((name,j) => name+" · "+data.early[j]+" sớm + "+(68-data.early[j])+" muộn");
const slider = el("weight");
if (location.protocol !== "file:") el("home").setAttribute("href","../");
function node(tag, value) {
  const n = document.createElement(tag);
  n.textContent = value;
  return n;
}
function update(a,b) {
  const list = ranking(data.rows,a,b);
  const best = list.filter(r=>r.best).map(r=>names[r.j]);
  slider.value = Math.round(1000*a/b);
  const value = fmt(100*a/b,5)+"%";
  slider.setAttribute("aria-valuetext", value);
  el("weightText").textContent = value;
  el("others").textContent = "Mỗi tình huống khác nhận "+fmt(25*(b-a)/b,5)+"%.";
  el("lead").textContent = best.length === 1 ? best[0]+" dẫn đầu" : best.join(" và ")+" hòa";
  const bars = el("bars");
  bars.replaceChildren();
  for (const r of list) {
    const box = document.createElement("div");
    box.className = r.best ? "bar best" : "bar";
    const title = node("div","");
    title.className = "row";
    title.append(node("span",titles[r.j]), node("strong",fmt(r.value)));
    const meter = node("progress","");
    meter.setAttribute("aria-label",titles[r.j]);
    meter.max = 750;
    meter.value = r.value;
    box.append(title,meter);
    bars.append(box);
  }
}
function selectDay() {
  const day = Number(el("day").value);
  const rows = average(data.rows,day)[Number(el("time").value)];
  const body = el("ledger");
  body.replaceChildren();
  const best = Math.max(...rows.map(row=>row[0]));
  rows.forEach((row,j) => {
    const tr = document.createElement("tr");
    const th = node("th",names[j]);
    th.scope = "row";
    if (row[0] === best) tr.className = "first";
    tr.append(th,...row.map(v=>node("td",fmt(v))));
    body.append(tr);
  });
  el("tip").textContent = "Với lịch cân bằng, "+fmt(rows[1][3])+" hồ sơ đã phục vụ phải chờ trên 120 phút. Còn "+fmt(rows[1][2])+" hồ sơ chưa được xử lý.";
}
for(let d=0;d<20;d++) {
  const option = node("option","Hạt "+(2201+d));
  option.value = d;
  el("day").append(option);
}
slider.oninput = () => update(Number(slider.value),1000);
el("equal").onclick = () => update(1,5);
el("lo").onclick = () => update(...data.limits[0]);
el("hi").onclick = () => update(...data.limits[1]);
el("time").onchange = selectDay;
el("day").onchange = selectDay;
update(1,5);
selectDay();

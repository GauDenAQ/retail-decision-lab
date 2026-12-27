"use strict";

(() => {
  const el = id => document.getElementById(id);
  const set = (id, text) => { el(id).textContent = text; };
  const fmt = (x, digits = 0) => x.toLocaleString("vi-VN",
    {minimumFractionDigits:digits, maximumFractionDigits:digits});
  const cash = n => fmt(n) + " đ";
  const seconds = n => fmt(n,3) + " s";
  const sign = n => (n > 0 ? "+" : "") + fmt(n);
  const rate = (x, digits, signed=false) => x === null ? "Không xác định" :
    (signed && x > 0 ? "+" : "") + fmt(x,digits) + "%";
  const label = hit => hit ? "Đạt" : "Không đạt";
  const node = (tag,text) => {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    return n;
  };
  function flag(id, ok, text = label(ok)) {
    set(id,text);
    el(id).className = ok ? "flag" : "flag warn";
  }
  function tr(id, ...cells) {
    const line = node("tr");
    cells.forEach((text,i) => {
      const cell = node(i === 0 ? "th" : "td");
      if (!i) cell.scope = "row";
      if (typeof text === "object") cell.append(text);
      else cell.textContent = text;
      line.append(cell);
    });
    el(id).append(line);
    return line;
  }
  function list(id, items) {
    el(id).replaceChildren(...items.map(([k,v]) => {
      const div = node("div");
      div.append(node("dt",k),node("dd",v));
      return div;
    }));
  }
  function options(id, texts, selected) {
    el(id).replaceChildren(...texts.map((text,i) => {
      const opt = node("option",text);
      opt.value = String(i);
      return opt;
    }));
    el(id).value = String(selected);
  }
  let data, source, group, row, dry, heading, walk;

  function renderComparison(c) {
    set("value-rate",rate(c.improvement,7,true));
    set("value-basis",`${sign(c.gain)} đ so với ${cash(row.lower.v0)} của lịch gốc.`);
    set("gap-label",c.change < 0 ? "Mức nới rộng khoảng cận" : "Mức thu hẹp khoảng cận");
    set("gap-rate",rate(c.change === null ? null : Math.abs(c.change),4));
    const direction = c.g1 < c.g0 ? "xuống" : c.g1 > c.g0 ? "lên" : "đến";
    set("gap-basis",`Từ ${cash(c.g0)} ${direction} ${cash(c.g1)}.`);
    const sample = dry ? "Diễn tập trên các hạt đã biết." :
      group.n === 100000 ? "Ca thuộc mẫu kiểm định." : "Ca đo tải dùng lại vị trí trong mẫu đầu.";
    const inference = dry ? "Không dùng các ca này để kiểm định." :
      `${source.primary.hits}/30 ca ở 100.000 hồ sơ đạt cả ba điều kiện.`;
    set("reading",`${sample} ${inference} Hai tỷ lệ dùng hai mẫu số khác nhau, lần lượt là giá trị lịch gốc và khoảng cận ban đầu.`);
    el("rounding").hidden = !row.ticks;
    if (row.ticks) {
      const [lo,hi] = Scale.precision(group,row);
      set("rounding",`Trước khi làm tròn, mức tăng giá trị mô hình nằm trong khoảng từ ${rate(lo,9)} đến ${rate(hi,9)}. ` +
        "Mỗi đề xuất được làm tròn xuống đến một phần triệu đồng, rồi tổng từng lịch được làm tròn xuống đến đồng. Khoảng này chỉ phản ánh sai số làm tròn, chưa xét sai số dự báo.");
    }
    set("selection", dry ? "Mỗi quy mô dùng lại ba hạt diễn tập. Chọn quy mô để xem ca đầu." :
      "Chọn quy mô để xem ca đầu. Mốc 1 triệu dùng lại ba vị trí đầu. Mốc 10 triệu dùng lại vị trí thứ nhất. Chỉ 30 ca ở mốc đầu tham gia kiểm định.");
    el("shortcuts").hidden = !source.receipts;
    el("fleet").replaceChildren();
    source.groups.forEach((g,i) => {
      const m = Scale.means(g), btn = node("button",fmt(g.n));
      btn.type = "button";
      btn.setAttribute("aria-label",`Xem ca đầu quy mô ${fmt(g.n)} hồ sơ`);
      if (g === group) btn.setAttribute("aria-current","true");
      btn.addEventListener("click",()=>showCase(i,0));
      const line = tr("fleet",btn,`${m.hits}/${g.rows.length}`,rate(m.improvement,7,true),
        rate(m.change,4),dry ? "Diễn tập" : i ? "Đo tải lồng" : "Kiểm định");
      if (g === group) line.className = "selected";
    });
  }

  function renderGap() {
    const {lower:l, upper:u} = row, c = Scale.gap(l,u);
    renderComparison(c);
    const max = Math.max(1,c.g0,c.g1);
    for (const [i,g,left,right] of [[0,c.g0,l.v0,u.v0],[1,c.g1,l.pooled,u.nested]]) {
      set("gap"+i,cash(g));
      el("bar"+i).setAttribute("width",100*g/max);
      set("l"+i,"L · " + cash(left));
      set("u"+i,"U · " + cash(right));
    }
    for (const key of ["x1","x2"]) el("limit").setAttribute(key,80*c.g0/max);
    set("rule", c.g0 || c.g1 ? `Vạch cam ở 80% G₀. Hai thanh cùng gốc 0, thang đến ${cash(max)}.` : "Cả hai khoảng đều bằng 0.");
    flag("change",c.change !== null && c.change >= 0,c.change === null ? "G₀ bằng 0" :
      c.change === 0 ? "Không đổi" : (c.change > 0 ? "Hẹp hơn " : "Rộng hơn ") + fmt(Math.abs(c.change),2) + "%");
    set("delta",`G₀ − G₁ = ${sign(c.g0-c.g1)} đ. Thay lịch đóng góp ${sign(c.gain)} đ, đổi cận trên đóng góp ${sign(c.cut)} đ.` +
      (c.cut < 0 ? ` Cận trên mới cao hơn. Sau dự phòng, khoảng của P còn ${cash(row.prefix.gap_vnd)}. Phép kiểm vẫn dùng ${cash(c.g1)}.` : ""));
    set("open",fmt(c.g0) + (c.g0 ? " > 0" : " = 0"));
    set("shrink","5G₁ " + (c.enough ? "≤" : ">") + " 4G₀ · " +
      fmt(5*c.g1) + (c.enough ? " ≤ " : " > ") + fmt(4*c.g0));
    set("gain","L mới − L gốc = " + sign(c.gain) + " đ");
    flag("open-ok",c.g0 > 0);
    flag("shrink-ok",c.enough && c.g0 > 0,c.g0 ? label(c.enough) : "Không xét");
    flag("gain-ok",c.gain >= 0);
    flag("outcome",c.hit);
    set("announcer",`${heading}. Thay đổi giá trị dự báo ${rate(c.improvement,7,true)}. G₀ ${cash(c.g0)}, G₁ ${cash(c.g1)}. ${label(c.hit)} điều kiện của ca.`);
  }
  function renderPolicies() {
    const {prefix,final,upper,free_blocks:v,free_max:m,loss} = row;
    const blocks = group.n/group.block;
    el("policies").replaceChildren();
    for (const [name,p] of [["P",prefix],["F",final]]) {
      tr("policies", name,p.winner,fmt(p.lower_vnd),fmt(p.upper_vnd),fmt(p.gap_vnd));
    }
    set("penalty",`Chi phí cơ hội của trần từng khối nằm trong khoảng từ ${cash(loss[0])} đến ${cash(loss[1])}.`);
    el("over").className = v ? "callout warning" : "callout";
    set("over",v ? `Lịch free vượt trần tại ${v}/${fmt(blocks)} mốc. Vì vậy chỉ được xét cho F, dù vẫn đủ quỹ cuối kỳ.` :
      `Lịch free giữ đủ cả ${fmt(blocks)} mốc. Có thể xét lịch này cho cả P và F.`);
    set("uppers",`Cận trên theo giá v0 là ${cash(upper.v0)}, shared là ${cash(upper.shared)}, nested là ${cash(upper.nested)}.`);
    el("slack").replaceChildren();
    for (const key of ["v0","pooled","free"]) tr("slack",key,...row.slack[key].map(x=>fmt(x)));
    set("maxima",`Mức vượt cao nhất của free theo từng nguồn lực là ${fmt(m[0])} lượt gọi, ${fmt(m[1])} SMS, ${fmt(m[2])} lượt qua ứng dụng và ${cash(m[3])} tiền cam kết.`);
  }
  function renderWalk() {
    walk = row.steps ? Scale.walk(group,row) : null;
    el("trajectory").hidden = !walk;
    if (!walk) return;
    const {path,negative} = walk;
    const lo = Math.min(...path), span = Math.max(1,Math.max(...path)-lo);
    walk.x = i=>600*i/(path.length-1);
    walk.y = v=>104-96*(v-lo)/span;
    for (const k of ["y1","y2"]) el("zero").setAttribute(k,walk.y(0));
    el("line").setAttribute("d",path.map((v,i)=>
      (i ? "L" : "M")+walk.x(i).toFixed(2)+" "+walk.y(v).toFixed(2)).join(" "));
    set("end-value",`Cuối kỳ · ${sign(path.at(-1))} đ`);
    set("extremes",`Lũy kế thấp nhất ${sign(lo)} đ, cao nhất ${sign(Math.max(...path))} đ.`);
    set("contribution",`${fmt(negative)}/${fmt(row.steps.length)} bước có đóng góp âm. ` +
      "Mỗi bước là thay đổi của chênh lệch hai khoảng cận sau một khối. Đường đứt nét đánh dấu 0 đồng.");
  }
  function renderBlock() {
    const i = Number(el("block").value), count = group.n/group.block;
    const b = Scale.block(group,row,i);
    const title = `Khối ${fmt(i)} / ${fmt(count)}`;
    set("block-no",title);
    set("block-name",`Từ hồ sơ thứ ${fmt(b.first)} đến hồ sơ thứ ${fmt(b.end)}`);
    ["call","sms","app","cash"].forEach((id,k)=>set(id,fmt(b.capacity[k])));
    el("block").setAttribute("aria-valuetext",title + ", trần quỹ " + cash(b.capacity[3]));
    if (walk) {
      for (const k of ["x1","x2"]) el("cursor").setAttribute(k,walk.x(i));
      el("point").setAttribute("cx",walk.x(i));
      el("point").setAttribute("cy",walk.y(walk.path[i]));
      set("step",`Khối ${fmt(i)} đóng góp ${sign(row.steps[i-1])} đ. Lũy kế ${sign(walk.path[i])} đ.`);
    }
    set("stops",b.stops.length ? "Tìm giá dừng sớm ở " +
      b.stops.map(([,name,code,rounds])=>`${name} (mã ${code}, ${rounds} vòng)`).join(", ") +
      ". Phải kiểm cận trên mọi đề xuất." :
      "Khối này không ghi nhận mã dừng 1 hoặc 2 khi tìm giá. Điều đó chưa chứng minh lịch tối ưu.");
  }
  function renderCost() {
    set("elapsed",seconds(row.elapsed));
    const labels = ["Lần lập cuối","Kiểm số học","Dựng và kiểm riêng v0","Soát cuối, gồm phát lại","Phần còn lại"];
    let offset = 0;
    list("timing", row.parts.map((duration,i) => {
      const width = 100*duration/row.elapsed;
      el("slice"+i).setAttribute("x", offset);
      el("slice"+i).setAttribute("width", width);
      offset += width;
      return [labels[i], seconds(duration)];
    }));
    list("resources",[
      ["Dòng đề xuất",fmt(row.edges)],
      ["Số lần nối lại",fmt(row.attempts-1)],
      ["CPU cộng dồn",row.cpu === null ? "Thiếu dữ liệu" : seconds(row.cpu)],
      ["Đỉnh RAM ghi nhận",fmt(row.peak,2)+" MiB"],
      ["Tệp ca và biên nhận",fmt(row.bytes)+" byte"],
      ["Tệp tạm của v0",fmt(row.temp)+" byte"]
    ]);
    set("machine", (dry ? `Lệnh diễn tập chín ca mất ${seconds(source.command)}, gồm chi phí chung. ` : "") +
      (row.complete ? "RAM tính theo đỉnh tiến trình tại các lần đo." : "Thiếu đỉnh RAM ở một lần ngắt.") +
      " Tệp được tính theo byte logic.");
  }
  function showCase(i,j) {
    el("size").value = String(i);
    selectGroup(j);
    el("value-title").focus({preventScroll:true});
    el("bounds").scrollIntoView({block:"start"});
  }
  function renderAll() {
    const rows = source.groups.flatMap(g=>g.rows);
    set("all-title",`Đối chiếu ${rows.length} ca · ${dry ? "Diễn tập" : "Các mốc đã kiểm"}`);
    set("key-label",dry ? "Hạt" : "Vị trí");
    el("all").replaceChildren();
    source.groups.forEach((g,i) => {
      g.rows.forEach((r,j) => {
        const key = dry ? r.seed : j+1;
        const btn = node("button",key);
        btn.type = "button";
        btn.setAttribute("aria-label",`Xem ${fmt(g.n)} hồ sơ, ${dry ? "hạt" : "vị trí"} ${key}`);
        if (row === r) btn.setAttribute("aria-current","true");
        btn.addEventListener("click",()=>showCase(i,j));
        const c = Scale.gap(r.lower,r.upper);
        const line = tr("all",fmt(g.n),btn,fmt(r.g0),fmt(r.g1),sign(c.gain),
                        rate(c.improvement,7,true),rate(c.change,4),
                        fmt(r.free_blocks),fmt(r.elapsed,2),label(r.hit));
        if (row === r) line.className = "selected";
      });
    });
  }
  function selectCase() {
    const i = Number(el("sample").value);
    row = group.rows[i];
    heading = fmt(group.n) + " hồ sơ, " + (dry ? "hạt " + row.seed : "vị trí " + (i+1));
    el("block").max = String(group.n/group.block);
    el("block").value = "1";
    const hits = group.rows.filter(r=>r.hit).length;
    set("sample-status",`${hits}/${group.rows.length} ca đạt ở cỡ này`);
    set("sample-info",dry ? "Dùng lại 3 hạt đã biết" : group.n === 100000 ? "Mốc kiểm định" : "Mẫu lồng, chỉ đo tải");
    renderGap();
    renderPolicies();
    renderWalk();
    renderBlock();
    renderCost();
    renderAll();
  }
  function selectGroup(position) {
    group = source.groups[Number(el("size").value)];
    options("sample",group.rows.map((r,j)=> dry ? "Hạt "+r.seed : "Vị trí "+(j+1)),
      Math.min(position,group.rows.length-1));
    selectCase();
  }
  function selectMode() {
    dry = el("mode").value === "development";
    source = dry ? data.development : data.reviewed;
    set("sample-label",dry ? "Hạt phát triển" : "Thứ tự trong mẫu");
    options("size",source.groups.map(g=>fmt(g.n)+" hồ sơ · "+fmt(g.n/g.block)+" khối"),
      dry ? 0 : source.groups.length-1);
    selectGroup(0);
  }
  function renderGate() {
    const h = Number(el("hits").value);
    const result = Scale.gate(h);
    set("hyp", `${h}/30 · ${fmt(100*h/30,2)}%`);
    el("hits").setAttribute("aria-valuetext",h + " trong 30 ca giả định");
    set("prob", "p " + (result.p < 1e-8 ? "< 0,00000001" : "≈ " + fmt(result.p,8)));
    flag("gate-status",result.pass,result.pass ? "Đủ ngưỡng" : "Chưa đủ");
  }
  function status() {
    const reviewed = data.reviewed;
    let digest = "SHA-256 (LF) của diễn tập · " + data.development.digest;
    if (!reviewed) {
      el("mode").disabled = true;
      set("state","Chưa có mẫu xác nhận");
      set("result","Trang mới có số liệu diễn tập. Chưa có kết quả cho 30 ca ở 100.000 hồ sơ. Các mức dưới đây là kế hoạch.");
    } else {
      const option = node("option","Chiến dịch đã kiểm");
      option.value = "reviewed";
      el("mode").append(option);
      el("mode").value = option.value;
      const p = reviewed.primary;
      flag("state",p.confirmed,p.confirmed ? "Đạt kiểm định" : "Chưa đạt kiểm định");
      set("result",`Mốc 100.000 có ${p.hits}/30 ca đạt, ${p.zero} ca G₀ bằng 0. ${p.p_value < 1e-8 ? "p < 0,00000001" : "p ≈ "+fmt(p.p_value,8)}. Đã có bằng chứng đến ${fmt(reviewed.groups.at(-1).n)} hồ sơ. Kết luận này áp dụng cho điều kiện về khoảng cận và giá trị dự báo.`);
      digest += " · SHA-256 (LF) của báo cáo đã duyệt · " + reviewed.digest +
        " · Dấu đăng ký · " + reviewed.registration + " · Dấu cuối sổ · " + reviewed.head;
      if (reviewed.receipts) {
        el("approved-note").hidden = false;
        for (const [file,hash] of Object.entries(reviewed.receipts)) digest += ` · ${file} · ${hash}`;
        const cases = reviewed.groups[0].rows.map(r=>Scale.gap(r.lower,r.upper));
        const looserPrice = cases.findIndex(c=>c.cut < 0);
        const smallestGain = cases.reduce((best,c,j)=>c.gain < cases[best].gain ? j : best,0);
        el("looser-price").hidden = looserPrice < 0;
        if (looserPrice >= 0) {
          set("looser-price",`Ca ${looserPrice+1} · Cận trên tăng`);
          el("looser-price").addEventListener("click",()=>showCase(0,looserPrice));
        }
        set("smallest-gain",`Ca ${smallestGain+1} · Mức thay đổi thấp nhất`);
        el("smallest-gain").addEventListener("click",()=>showCase(0,smallestGain));
      }
    }
    set("source",digest);
    for (const s of Scale.stages) {
      tr("limits",fmt(s.n),fmt(s.count),fmt(s.seconds),fmt(s.memory),fmt(s.disk));
    }
  }
  try {
    data = SCALE_DATA;
    Scale.validate(data);
    status();
    renderGate();
    selectMode();
    el("mode").addEventListener("change",selectMode);
    el("size").addEventListener("change",()=>selectGroup(Number(el("sample").value)));
    el("sample").addEventListener("change",selectCase);
    el("block").addEventListener("input",renderBlock);
    for (const [button,key] of [["low-step","lowest"],["high-step","highest"],["last-step",null]]) {
      el(button).addEventListener("click",()=>{
        if (!walk) return;
        el("block").value = String(key ? walk[key] : row.steps.length);
        renderBlock();
      });
    }
    el("hits").addEventListener("input",renderGate);
    el("viewer").hidden = false;
  } catch {
    el("viewer").hidden = true;
    el("fault").hidden = false;
    set("fault","Không thể kiểm tra gói dữ liệu P01. Hãy đối chiếu lại cases.js với nguồn trước khi xem.");
  }
})();

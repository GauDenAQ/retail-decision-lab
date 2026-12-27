"use strict";

(() => {
  const app = ServiceLab;
  const $ = id => document.getElementById(id);
  const asText = (id, content) => { $(id).textContent = content; };
  const skillClass = skill => skill === 0 ? "card" : "saving";
  const num = value => value.toLocaleString("vi-VN", { maximumFractionDigits: 1 });
  const signed = value => (value > 0 ? "+" : value < 0 ? "−" : "") + Math.abs(value);
  const slotKeys = ["points","cost","minutes"];
  const labels = { points: "Điểm", cost: "Quỹ", minutes: "Số phút" };
  let data;
  let result = null;
  let cells = [];

  function elem(tag, classes = "", text) {
    const node = document.createElement(tag);
    if (classes) node.className = classes;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function field(key, label, target) {
    const input = elem("input");
    const [min,max,step] = app.limits[key];
    Object.assign(input, { type: "number", min, max, step, value: target[key], required: true });
    if (min >= 0) input.inputMode = "numeric";
    input.setAttribute("aria-label", label);
    input.setAttribute("aria-describedby", key === "capacity" ? "message" : "bounds");
    input.addEventListener("input", () => {
      target[key] = input.valueAsNumber;
      edit();
    });
    return input;
  }

  function toggle(label, name, initial, change) {
    const control = elem("label", "check");
    const input = elem("input");
    input.type = "checkbox";
    input.checked = initial;
    input.setAttribute("aria-label", name);
    input.addEventListener("change", () => {
      change(input.checked);
      edit();
    });
    control.append(input, elem("span","",label));
    return control;
  }

  function controls() {
    const staff = $("staff");
    staff.replaceChildren();
    data.staff.forEach((worker,w) => {
      const box = elem("div","person");
      const row = elem("div","split");
      const duration = elem("div","duration");
      duration.append(field("capacity", "Phút làm việc của " + app.people[w], worker), elem("span","","phút"));
      row.append(elem("strong","name",app.people[w]), duration);
      const choices = elem("div","choices");
      app.skills.forEach((skill,s) => choices.append(toggle(
        skill, app.people[w] + " có thể tư vấn " + skill, worker.skills[s],
        on => { worker.skills[s] = on; }
      )));
      box.append(row,choices);
      staff.append(box);
    });
    cells = [];
    $("jobs").replaceChildren();
    data.clients.forEach(c => {
      c.offers.forEach((offer, j) => {
        const row = elem("tr");
        const skill = app.skills[offer.skill];
        if (j === 0) {
          const name = elem("th");
          name.scope = "rowgroup";
          name.rowSpan = c.offers.length;
          name.append(toggle(c.id, "Khách " + c.id + " đồng ý tư vấn", c.consent, on => { c.consent = on; }));
          row.append(name);
        }
        const svc = elem("td");
        svc.append(elem("span","tag " + skillClass(offer.skill),skill));
        row.append(svc);
        for (const key of slotKeys) {
          const col = elem("td");
          col.append(field(key, labels[key] + " " + skill + " của " + c.id, offer));
          row.append(col);
        }
        const status = elem("td","chosen");
        row.append(status);
        cells.push({ row, status, client:c, j });
        $("jobs").append(row);
      });
    });
  }

  function summary() {
    for (const name of ["greedy","optimal"]) {
      const plan = result[name];
      asText(name + "-score", plan.score + " điểm");
      asText(name + "-meta", plan.rows.length + "/6 khách · " + plan.spend + "/" + data.budget + " nghìn");
    }
    asText("gain", signed(result.gain) + " điểm");
    const base = result.greedy.score;
    asText("percent", !result.gain ? "Hai cách bằng điểm" :
      base ? "+" + num(100 * result.gain / base) + "% so với tham lam" : "Tham lam đạt 0 điểm");
  }

  function describe() {
    const { greedy, optimal, gain } = result;
    if (!gain) {
      const possible = data.clients.filter(c => c.consent);
      const best = possible.reduce((n,c) => n + Math.max(0, ...c.offers.map(o => o.points)),0);
      asText("reason-heading", "Hai cách cùng đạt " + optimal.score + " điểm");
      asText("reason-text", !possible.length ? "Chưa có khách nào đồng ý nhận tư vấn." :
        !best ? "Không còn đề nghị nào có điểm dương cho khách đã đồng ý." :
        !optimal.score ? "Không có đề nghị dương nào đồng thời đủ quỹ, kỹ năng và thời gian." :
        optimal.score === best ? "Mỗi khách đủ điều kiện đã nhận mức điểm tốt nhất của mình. Kể cả khi bỏ giới hạn quỹ và thời gian, tổng vẫn không thể cao hơn." :
        "Đổi cách nhận việc không thể tăng tổng điểm với nguồn lực hiện tại. Các lịch đồng điểm có thể khác nhau về quỹ hoặc số khách.");
      return;
    }
    const moves = [];
    const changes = [];
    let added = 0;
    let lost = 0;
    for (const c of data.clients) {
      const a = greedy.rows.find(r => r.id === c.id);
      const b = optimal.rows.find(r => r.id === c.id);
      if (!a && !b) continue;
      const change = (b ? c.offers[b.offer].points : 0) - (a ? c.offers[a.offer].points : 0);
      if (a && b && a.staff !== b.staff) {
        moves.push(c.id + " từ " + app.people[a.staff] + " sang " + app.people[b.staff]);
      }
      if (!a) changes.push("Thêm " + c.id + " (" + signed(change) + ")");
      else if (!b) changes.push("Bỏ " + c.id + " (" + signed(change) + ")");
      else if (a.offer !== b.offer) {
        const after = c.offers[b.offer];
        const saved = c.offers[a.offer].minutes - after.minutes;
        changes.push(c.id + " đổi sang " + app.skills[after.skill].toLowerCase() +
          " (" + signed(change) + (saved ? " điểm, " + signed(-saved) + " phút" : "") + ")");
      }
      if (change > 0) added += change;
      else lost -= change;
    }
    const lines = [];
    if (moves.length) lines.push("Chuyển " + moves.join(", ") + ".");
    lines.push(changes.join(" · ") + ".");
    lines.push("Tổng " + greedy.score + " + " + added + (lost ? " − " + lost : "") + " = " + optimal.score + " điểm.");
    asText("reason-heading", "Vì sao tăng " + gain + " điểm?");
    asText("reason-text",lines.join(" "));
  }

  function timeline() {
    const chart = $("chart");
    chart.replaceChildren();
    const limit = Math.max(...data.staff.map(w => w.capacity));
    $("closed-key").hidden = data.staff[0].capacity === data.staff[1].capacity;
    asText("job", result.optimal.rows.length ? "Chọn một ô trong lịch để xem đề nghị, thời gian và điểm." : "Không có hồ sơ nào được xếp.");
    if (limit === 0) {
      chart.append(elem("p","empty","Cả hai chuyên viên đều có 0 phút làm việc."));
      return;
    }
    const count = limit / 10;
    const scale = elem("div","line axis");
    const marks = elem("div","ticks span-" + count);
    const spacing = count <= 6 ? 1 : count <= 9 ? 2 : 3;
    for (let i=0; i<count; i++) {
      const visible = i === 0 || (i % spacing === 0 && count - i >= spacing);
      marks.append(elem("span","",visible ? i*10 : ""));
    }
    marks.append(elem("span","last",limit));
    scale.append(elem("span","","Phút"),marks,elem("span","units","Đã dùng"));
    chart.append(scale);
    for (const [label,plan] of [["Tham lam",result.greedy],["Tối ưu",result.optimal]]) {
      const head = elem("div","split method");
      head.append(elem("strong","",label), elem("span","",plan.waiting.length ?
        "Chưa xếp · " + plan.waiting.join(", ") : "Đã xếp đủ"));
      chart.append(head);
      data.staff.forEach((person,w) => {
        const line = elem("div","line");
        const track = elem("div","track span-" + count);
        for (const row of plan.rows.filter(r => r.staff === w)) {
          const offer = data.clients.find(c => c.id === row.id).offers[row.offer];
          const skill = app.skills[offer.skill];
          const details = label + " · " + app.people[w] + " tư vấn " + skill.toLowerCase() + " cho " + row.id +
            " từ phút " + row.start + " đến " + row.end + " · " + offer.points + " điểm · " + offer.cost + " nghìn đồng.";
          const job = elem("button","block " + skillClass(offer.skill) + " span-" + offer.minutes/10);
          job.type = "button";
          job.title = details;
          job.setAttribute("aria-label",details);
          job.setAttribute("aria-pressed","false");
          job.append(elem("b","",row.id));
          if (offer.minutes / limit >= .24) job.append(elem("span","", " · " + skill));
          job.addEventListener("click", () => {
            chart.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed",String(job === b)));
            asText("job",details);
          });
          track.append(job);
        }
        for (let t = plan.used[w]; t < person.capacity; t += 10) track.append(elem("span","idle"));
        const closed = (limit - person.capacity) / 10;
        if (closed) track.append(elem("span","closed span-" + closed));
        line.append(elem("span","who",app.people[w]), track, elem("span","units",plan.used[w] + "/" + person.capacity));
        chart.append(line);
      });
    }
  }

  function update() {
    result = null;
    $("export").disabled = true;
    $("verified").hidden = true;
    $("output").hidden = true;
    asText("states","");
    for (const cell of cells) {
      cell.status.textContent = "—";
      cell.row.classList.toggle("excluded", !cell.client.consent);
    }
    asText("eligible",data.clients.filter(c => c.consent).length + "/6 đồng ý");
    const invalid = document.querySelector('input[type="number"]:invalid');
    try {
      if (invalid) {
        const name = invalid.getAttribute("aria-label") || "Ngân sách";
        throw new Error(name + " cần là số nguyên từ " + invalid.min + " đến " + invalid.max +
          ", bước " + invalid.step + ".");
      }
      result = app.analyze(data);
      summary();
      timeline();
      describe();
      for (const cell of cells) {
        const task = result.optimal.rows.find(r => r.id === cell.client.id && r.offer === cell.j);
        cell.status.textContent = task ? app.people[task.staff] : "—";
      }
      asText("states","Với dữ liệu hiện tại, bộ giải đã lưu " + num(result.states) + " trạng thái khác nhau, không tính các điểm dừng.");
      $("message").hidden = true;
      $("output").hidden = false;
      $("verified").hidden = false;
      $("export").disabled = false;
    } catch (error) {
      result = null;
      asText("message",error.message);
      $("message").hidden = false;
    }
  }

  function edit() {
    $("preset").value = "custom";
    update();
  }
  function load(kind) {
    data = app.preset(kind);
    $("preset").value = kind;
    $("range").value = data.budget;
    $("money").value = data.budget;
    controls();
    update();
  }
  $("preset").addEventListener("change",e => load(e.target.value));
  $("reset").addEventListener("click",() => load("standard"));
  $("money").addEventListener("input",e => {
    data.budget = e.target.valueAsNumber;
    if (app.validNumber("budget",data.budget)) $("range").value = data.budget;
    edit();
  });
  $("range").addEventListener("input",e => {
    data.budget = e.target.valueAsNumber;
    $("money").value = data.budget;
    edit();
  });
  $("export").addEventListener("click",() => {
    if (!result) return;
    const payload = JSON.stringify(result,null,2);
    const file = new Blob([payload],{type:"application/json;charset=utf-8"});
    const href = URL.createObjectURL(file);
    const a = elem("a");
    a.href = href;
    a.download = "P01-P07-ca-tu-van.json";
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(href),30000);
    asText("download-status","Đã tạo tệp P01-P07-ca-tu-van.json.");
  });
  load("standard");
})();

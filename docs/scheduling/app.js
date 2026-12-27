"use strict";
(() => {
  const M = globalThis.ScheduleModel;
  const $ = id => document.getElementById(id);
  const node = (tag, text = "", css = "") => {
    const el = document.createElement(tag);
    el.className = css;
    el.textContent = text;
    return el;
  };
  const write = (id, text) => { $(id).textContent = text; };
  const press = (el, active) => el.setAttribute("aria-pressed", String(active));
  const listen = (id, event, fn) => $(id).addEventListener(event, fn);
  const format = new Intl.NumberFormat("vi-VN");
  const fmt = x => format.format(x);
  const diff = x => (x > 0 ? "+" : "") + fmt(x);
  const count = x => fmt(x) + " khách";
  const names = {v0: "v0", v3: "v3", screen: "Kiểm giá", prior: "Lịch cũ"};
  const title = {v0: "Lịch cơ sở", v3: "Phối hợp bộ giải", screen: "Từ lịch v0"};
  const channels = ["Gọi", "SMS", "Ứng dụng"];
  const eventNames = {idle: "Không liên hệ", withdrawn: "Loại do bị chặn", added: "Thêm",
    dropped: "Bỏ liên hệ", moved: "Đổi người", changed: "Đổi đề xuất", kept: "Giữ nguyên"};
  const examples = ["exchange", "combined", "open"];
  const pageSize = 6;
  let ctx, method, source, local = false, busy = false;
  let hits = [], page = 0, selected = null;

  function option(text, value) {
    const o = node("option", text);
    o.value = String(value);
    return o;
  }
  function gauge(label, value, max, caption, css = "") {
    const box = node("div", "", "gauge " + css);
    const line = node("div", "", "row");
    const bar = node("progress");
    bar.max = Math.max(1, max);
    bar.value = value;
    bar.setAttribute("aria-label", label);
    bar.setAttribute("aria-valuetext", caption);
    line.append(node("span", label), node("strong", caption));
    box.append(line, bar);
    return box;
  }
  function caution(id, text) {
    $(id).hidden = !text;
    write(id, text);
  }
  function explain() {
    const {s, p} = ctx, c = s.context, d = s.decision;
    const best = s.methods[d.method];
    const origin = source === "local" ? "Lần chạy trên máy" : "Hồ sơ mẫu";
    const label = s.recipe.scenario === "contraction" ? "Thay đổi quỹ" :
      s.recipe.scenario === "combined" ? "Nhiều biến động" : $("scenario").selectedOptions[0].textContent;
    write("source", `${origin} · ${label} · Hạt ${s.recipe.seed} · ${count(c.n)} · ${fmt(c.offers)} đề xuất`);
    write("headline", "Lịch đề xuất · " + names[d.method]);
    write("status", d.gap ? "Cận còn mở" : "Đã khớp cận");
    $("status").className = d.gap ? "chip warn" : "chip";
    write("score", fmt(d.score));
    write("impact", d.improvement ? `${diff(d.improvement)} đồng so với v0 · ${count(d.affected)} khác v0` :
      `Bằng điểm v0 · ${count(best.contacts)} trong lịch`);
    write("upper", fmt(d.upper));
    write("gap", fmt(d.gap));
    const story = $("chart");
    story.replaceChildren();
    const show = (question, answer) => {
      write("question", question);
      write("insight", answer);
    };
    if (source === "exchange") {
      show("Vì sao đổi một tin nhắn lấy hai?",
        "Giữ 52 triệu đồng cho khách 0 chỉ còn 49 triệu, thiếu 1 triệu để thêm tin nhắn rẻ nhất. Khách 1 và 998 cần vừa đủ 51 + 50 triệu. Cả hai lịch đều giữ cuộc gọi cho khách 999 vì không cần quỹ.");
      for (const key of ["v0", d.method]) {
        const held = s.methods[key].reserve;
        story.append(gauge("Quỹ dùng · " + names[key], held, p.budget,
          fmt(held) + " / " + fmt(p.budget), key === "v0" ? "soft" : ""));
      }
    } else if (d.gap) {
      show("Còn có thể tăng bao nhiêu?",
        `Ba cách đã tìm được lịch khả thi. Mức tốt nhất còn có thể tăng từ 0 đến ${fmt(d.gap)} đồng. Cận trên chưa chắc đạt được.`);
      const interval = node("div", "", "interval");
      for (const [k, x] of [["Điểm đã đạt", d.score], ["Cận trên", d.upper]]) {
        const edge = node("div");
        edge.append(node("span", k), node("strong", fmt(x)));
        interval.append(edge);
      }
      story.append(interval);
    } else {
      const moves = best.changes;
      const before = ctx.books.prior.totals;
      const reduced = c.base_budget - p.budget;
      if (ctx.history) {
        show("Lịch thay đổi thế nào?",
          `Từ ${count(c.prior_contacts)}, loại ${moves.withdrawn} do bị chặn, bỏ ${moves.dropped} và thêm ${moves.added}. Phí đổi lịch là ${fmt(best.penalty)} đồng. Quỹ giảm ${fmt(reduced)} đồng.`);
        story.append(gauge("Giữ chỗ cũ", before.reserve, c.base_budget,
          fmt(before.reserve) + " / " + fmt(c.base_budget), "soft"));
      } else {
        show("Điều kiện của lần lập lịch này",
          `Đã xếp ${count(best.contacts)}. So với v0, ${count(d.affected)} có lựa chọn khác. Khoản giữ chỗ chỉ giới hạn quỹ, không bị trừ lần hai vào điểm.`);
      }
      story.append(gauge("Giữ chỗ mới", best.reserve, c.base_budget,
        fmt(best.reserve) + " / " + fmt(c.base_budget) + " gốc"));
    }
    write("jump", ctx.history ? "Xem thay đổi so với lịch cũ ↓" : "Đối chiếu từng khách với v0 ↓");
    const notes = [];
    if (s.exit_code === 7) notes.push("Một bước phụ đã dừng vì hết thời gian. Lịch và cận còn lại đã được kiểm.");
    if (s.degraded) notes.push("Một bước phụ của v3 gặp sự cố. Kết quả có thể dùng lịch dự phòng.");
    if (s.signals.screen === "disabled") notes.push("Mốc tìm dự phòng là 0 giây. Bước kiểm giá giữ cận v0.");
    caution("interrupt", notes.join(" "));
    $("exercise").hidden = source !== "open";
    $("independent").hidden = true;
    $("independent").open = false;
    if (source === "open") {
      const start = `Mẫu hạt ${s.recipe.seed} có mốc tìm 0 giây, mã ${s.exit_code} và cách cận ${fmt(d.gap)} đồng. `;
      const hint = local ? "Đặt 5 giây rồi bấm Chạy trên máy." :
        "Đặt 5 giây rồi dùng hai lệnh ở phần Thử điều kiện mới.";
      write("lesson", start + hint + " So sánh riêng điểm và cận trước, sau khi chạy.");
      const snapshot = ctx;
      M.originalOpen(globalThis.ScheduleCases.open).then(verified => {
        if (!verified || ctx !== snapshot || source !== "open") return;
        write("lesson", start + hint + " Một lần chạy đối chiếu đã khép cận, điểm vẫn là 1.400.954 đồng. Máy khác có thể cho kết quả khác.");
        $("independent").hidden = false;
      });
    }
  }

  function compare() {
    const {s} = ctx, d = s.decision;
    for (const k of M.methods) {
      const b = $("choose-" + k), t = s.methods[k];
      const row = node("span", "", "row");
      const mark = node("span", k === d.method ? "Đề xuất" : "Đồng điểm", "flag");
      row.append(node("strong", names[k] + " · " + title[k]));
      if (d.tied.includes(k)) row.append(mark);
      const foot = node("span", "", "row sub");
      foot.append(node("span", count(t.contacts)), node("span", `Cách cận chung ${fmt(t.gap_to_shared_upper)}`));
      b.replaceChildren(row, node("span", fmt(t.score), "value"), foot);
    }
    write("comparison", "Đồng điểm thì ưu tiên v0, v3 rồi Kiểm giá. v3 có thể dùng lại v0. Kiểm giá bắt đầu từ v0. Ba cách này có chung dữ liệu và lịch đầu vào.");
    write("proof", `Cận riêng có thể chặt hơn cận giá nhờ chứng cứ bổ sung. Cận chung ${fmt(d.upper)} lấy mức nhỏ nhất từ ${d.bound_sources.map(k => names[k]).join(", ")}. Điểm bằng cận chung chứng minh không còn lịch khả thi tốt hơn theo mô hình.`);
    $("numbers").replaceChildren();
    const labels = {gross: "Tổng lợi ích dự báo", penalty: "Phí thay đổi", score: "Điểm sau phí",
      price_upper: "Cận giá", upper: "Cận riêng", gap: "Cách cận riêng",
      gap_to_shared_upper: "Cách cận chung", delta_vs_v0: "Chênh điểm so với v0",
      changed_vs_v0: "Số khách khác v0", contacts: "Số khách trong lịch", reserve: "Quỹ giữ chỗ",
      minutes: "Tổng phút gọi"};
    for (const [key, name] of Object.entries(labels)) {
      const line = node("tr");
      const h = node("th", name);
      h.scope = "row";
      line.append(h);
      for (const k of M.methods) line.append(node("td", fmt(s.methods[k][key])));
      $("numbers").append(line);
    }
    const phase = {screened: "Khớp cận ngay lúc kiểm giá.", searched: "Đã chạy bước tìm sau kiểm giá.",
      disabled: "Không tìm sau kiểm giá.", timeout: "Bước kiểm giá hoặc tìm thêm đã hết thời gian."};
    const progress = {complete: "v3 trả lịch, có thể đã chuyển sang sửa lịch khi chạm giới hạn.",
      degraded: "Có lỗi ở bước phụ v3.", timeout: "Một bước v3 hết thời gian."};
    write("signal", `Mã kết thúc ${s.exit_code}. ${progress[s.signals.v3]} ${phase[s.signals.screen]} Mốc tìm dự phòng ${s.recipe.seconds} giây. Nhãn thời gian do lần chạy khai báo.`);
    write("hash", "SHA-256 · " + s.problem_sha256);
  }

  function resources() {
    const {s, p} = ctx, t = s.methods[method], c = s.context;
    for (const k of M.methods) press($("choose-" + k), method === k);
    write("allocation", `Nguồn lực của ${names[method]} · ${count(t.contacts)}`);
    const use = (txt, used, cap) => gauge(txt, used, cap, fmt(used) + " / " + fmt(cap),
      used === cap && cap ? "full" : "");
    $("gauges").replaceChildren(use("Giữ chỗ", t.reserve, p.budget),
      ...channels.map((name, k) => use(name, t.usage[k], p.capacity[k])));
    const absent = c.absent.length ? "Vắng nhân viên " + c.absent.join(", ") + "." : "Đủ nhân sự.";
    write("oldcontext", `Quỹ còn ${s.recipe.budget_pct}% mức gốc. Lượt từng kênh còn ${s.recipe.capacity_pct}% trước làm tròn. ${absent} ${fmt(c.blocked)} mã bị chặn trong toàn bộ mẫu. Giữ chỗ không trừ lần hai vào điểm.`);
    write("personnel", `Phân công ${c.staff} nhân viên · ${fmt(t.minutes)} phút gọi`);
    const workers = $("workers");
    workers.replaceChildren();
    p.staff.forEach((w, k) => {
      const item = node("div");
      item.append(use("Nhân viên " + k, t.worker_minutes[k], w.minutes),
        node("small", `Vùng ${w.region} · ${w.skills.map(v => M.products[v]).join(" / ")}${w.minutes ? "" : " · Vắng"}`));
      workers.append(item);
    });
  }

  function pairLabel(pair) {
    if (!pair) return "Không liên hệ";
    const [j, w] = pair, o = ctx.p.offers[j];
    return `${M.products[o.product]} · ${channels[o.channel]}${w === null ? "" : " · NV " + w}`;
  }
  function metrics(i) {
    const ref = $("reference").value;
    const before = ctx.books[ref].map[i], after = ctx.books[method].map[i];
    const blocked = ctx.blocked.has(i);
    return {ref, before, after, blocked, label: eventNames[M.event(before, after, blocked)]};
  }
  function showList() {
    const start = page * pageSize, group = hits.slice(start, start + pageSize);
    write("count", count(hits.length) + " phù hợp");
    $("cols").replaceChildren(node("span", "Mã"), node("span", names[$("reference").value]),
      node("span", names[method] + " đang xem"));
    const rows = $("rows");
    rows.replaceChildren();
    if (!group.length) rows.append(node("p", "Không có khách phù hợp. Chọn Tất cả khách để tìm mã ngoài nhóm đang lọc.", "muted empty"));
    for (const i of group) {
      const {before, after, label} = metrics(i);
      const b = node("button", "", "choice");
      b.type = "button";
      b.setAttribute("aria-label", `Khách ${i}. Từ ${pairLabel(before)} sang ${pairLabel(after)}. ${label}.`);
      b.append(node("strong", String(i)), node("span", pairLabel(before)), node("span", pairLabel(after)));
      press(b, i === selected);
      b.addEventListener("click", () => {
        selected = i;
        for (const row of rows.children) press(row, b === row);
        detail();
        if (window.matchMedia("(max-width: 800px)").matches) $("clientHeading").focus();
      });
      rows.append(b);
    }
    $("prev").disabled = !page;
    $("next").disabled = start + pageSize >= hits.length;
    write("page", hits.length ? `${page + 1} / ${Math.ceil(hits.length / pageSize)}` : "0 / 0");
    detail();
  }
  function selectPage(k) {
    page = Math.max(0, Math.min(k, Math.ceil(hits.length / pageSize) - 1));
    selected = hits[page * pageSize] ?? null;
    showList();
  }
  function filter() {
    const q = $("lookup").value.trim();
    const key = /^\d+$/.test(q) ? String(Number(q)) : q;
    hits = M.entries(ctx, method, $("reference").value, $("filter").value, key);
    selectPage(0);
  }
  function changeReference() {
    const ref = $("reference").value;
    const differences = M.entries(ctx, method, ref, "edits");
    $("lookup").value = "";
    $("filter").value = differences.length ? "edits" : "active";
    if (!differences.length && !ctx.s.methods[method].contacts) $("filter").value = "all";
    write("recordTitle", "Khách trong lịch " + names[method]);
    const changes = ctx.s.methods[method].changes;
    const leading = `${count(differences.length)} khác ${names[ref].toLowerCase()} (tính cả thêm và bỏ). `;
    write("events", leading + (ref === "prior" ?
      `Giữ ${changes.kept}, thêm ${changes.added}, bỏ ${changes.dropped}, đổi đề xuất ${changes.changed}, đổi người ${changes.moved}, loại do bị chặn ${changes.withdrawn}.` :
      "Đối chiếu hành động trên cùng đề. Phí luôn tính theo lịch cũ."));
    filter();
  }

  function detail() {
    const target = $("client");
    $("alternatives").hidden = selected === null;
    if (selected === null) {
      target.replaceChildren(node("p", "Chọn một mã trong danh sách để xem lý do và thử thay đổi.", "muted"));
      return;
    }
    const {ref, before, after, blocked, label} = metrics(selected);
    const fee = M.cost(M.event(ctx.books.prior.map[selected], after, blocked));
    const heading = node("div", "", "row"), h3 = node("h3", "Khách " + selected);
    h3.tabIndex = -1;
    h3.id = "clientHeading";
    heading.append(h3, node("span", blocked ? "Mã bị chặn" : label, blocked ? "chip warn" : "chip"));
    const paired = node("div", "", "paired");
    for (const [text, pair] of [[names[ref], before], [names[method] + " đang xem", after]]) {
      const card = node("div");
      card.append(node("small", text), node("strong", pairLabel(pair)));
      if (pair) {
        const o = ctx.p.offers[pair[0]];
        card.append(node("small", `Lợi ích ${fmt(o.gain)} · Giữ ${fmt(o.reserve)}`));
      }
      paired.append(card);
    }
    const contribution = (after ? ctx.p.offers[after[0]].gain : 0) - fee;
    const net = node("p", `Phí so với lịch cũ ${fmt(fee)} đồng. Đóng góp sau phí ${fmt(contribution)} đồng.`, "hint");
    if (ref === "v0" && ctx.history) net.textContent += " Lịch cũ của khách này là " +
      pairLabel(ctx.books.prior.map[selected]).toLowerCase() + ".";
    target.replaceChildren(heading, paired, net);
    const choices = ctx.offers[selected];
    const select = $("offer");
    select.replaceChildren();
    const current = after?.[0] ?? null;
    for (const j of [...choices, null]) {
      const o = ctx.p.offers[j];
      const title = o ? `${M.products[o.product]} · ${channels[o.channel]} · ${fmt(o.gain)} đồng` : "Không liên hệ";
      select.append(option(title + (current === j ? " (hiện tại)" : ""), j ?? ""));
    }
    const first = before && before[0] !== current ? before[0] : choices.find(j => j !== current);
    select.value = String(first ?? "");
    trial();
  }
  function trial() {
    if (selected === null) return;
    const j = $("offer").value === "" ? null : Number($("offer").value);
    const x = M.swap(ctx, method, selected, j), o = ctx.p.offers[j];
    const res = $("trial");
    res.className = x.ok ? "ok" : "warn";
    let summary = x.current ? "Đây là lựa chọn trong lịch." : "Đổi riêng khách này không khả thi.";
    if (x.ok && !x.current) {
      summary = `Có thể đổi. Chênh điểm ${diff(x.delta)} đồng sau phí.`;
    }
    res.replaceChildren(node("strong", summary));
    const line = txt => res.append(node("p", txt));
    if (x.forbidden) line("Mã bị chặn. Không được liên hệ qua bất kỳ kênh nào.");
    if (o) {
      line(`Cần giữ ${fmt(o.reserve)} đồng, có ${fmt(x.funds)} đồng.` +
        (x.lack ? ` Thiếu ${fmt(x.lack)} đồng.` : ""));
      line(x.slots ? `Kênh ${channels[o.channel]} còn ${fmt(x.slots)} lượt trước khi xếp lại.` :
        `Kênh ${channels[o.channel]} đã hết lượt.`);
      if (o.channel === 0) {
        line(`Cần ${o.minutes} phút, vùng ${o.region}, kỹ năng ${M.products[o.product]}.`);
        if (x.eligible.length) {
          const staff = x.eligible.map(k => `NV ${k} còn ${x.available[k]} phút`);
          line(staff.join(", ") + ".");
          if (x.worker === undefined) line("Không có người đủ phút.");
          else if (x.ok) line("Chọn nhân viên " + x.worker + ".");
        } else line("Không có người đúng cả vùng lẫn kỹ năng.");
      }
    }
    if (x.ok) line(`Phí nếu áp dụng là ${fmt(x.fee)} đồng. Lịch gốc vẫn giữ nguyên.`);
  }

  function draft() {
    return M.recipe({scenario: $("scenario").value, profile: $("profile").value,
      seed: $("seed").valueAsNumber, seconds: $("seconds").valueAsNumber,
      budget_pct: Number($("funds").value), capacity_pct: Number($("slots").value)});
  }
  function preview() {
    write("fundsLabel", $("funds").value + "%");
    write("slotsLabel", $("slots").value + "%");
    write("copied", "");
    const box = $("preview");
    box.className = "";
    $("copy").disabled = true;
    $("run").disabled = true;
    write("command", "");
    write("verify", "");
    write("testTitle", "Kiểm tra lịch " + names[method]);
    write("runStatus", local ?
      "Bấm Chạy trên máy để tạo hồ sơ mới. Bảng trên giữ nguyên tới khi nhận đủ kết quả." :
      "Đang xem mẫu có sẵn. Dùng hai lệnh bên dưới để giải lại trên máy.");
    let input;
    try {
      input = draft();
    } catch {
      box.className = "warn";
      box.textContent = "Kiểm tra lại hạt và thời gian tìm. Cần nhập số nguyên trong phạm vi cho phép.";
      return;
    }
    const cmd = M.command(input);
    write("command", cmd);
    write("verify", "python -m scheduling_app verify --input " + cmd.split(" --out ")[1] + "/result.json --bundle");
    $("copy").disabled = false;
    $("run").disabled = busy || !local;
    if (["scenario", "profile", "seed"].some(k => input[k] !== ctx.s.recipe[k])) {
      box.textContent = "Đã đổi đề. Không suy ra được điểm hay tính khả thi của lịch cũ. Cần chạy lại.";
      return;
    }
    const x = M.constraints(ctx, method, input);
    box.className = x.ok ? "ok" : "warn";
    const verdict = x.ok ? "Lịch vẫn vừa hạn mức." : "Lịch vượt hạn mức.";
    box.replaceChildren(node("strong", verdict), node("p",
      `Quỹ ${fmt(x.budget)} đồng, ${x.slack < 0 ? "thiếu" : "dư"} ${fmt(Math.abs(x.slack))} đồng.`));
    x.free.forEach((amount, k) => {
      if (amount < 0) box.append(node("p", `${channels[k]} thiếu ${fmt(-amount)} lượt.`));
    });
    box.append(node("p", `Hạn mức gọi / SMS / ứng dụng là ${x.capacity.map(fmt).join(" / ")} lượt.`));
    const solved = ctx.s.recipe;
    const sameLimits = input.budget_pct === solved.budget_pct && input.capacity_pct === solved.capacity_pct;
    if (sameLimits && input.seconds === solved.seconds) {
      const origin = source === "local" ? "lần chạy trên máy" : "hồ sơ mẫu";
      const t = ctx.s.methods[method];
      write("testTitle", "Lịch " + names[method] + " · " + origin);
      box.append(node("p", `Thông số khớp ${origin}. Điểm ${fmt(t.score)} đồng, cách cận chung ${fmt(t.gap_to_shared_upper)} đồng.`));
      write("runStatus", local ? "Bấm Chạy trên máy nếu muốn tính lại với chính các thông số này." :
        "Dùng hai lệnh bên dưới để tái lập hồ sơ trên máy.");
    } else if (sameLimits) {
      box.append(node("p", `Đã đổi mốc tìm từ ${solved.seconds} sang ${input.seconds} giây.` +
        " Chưa chạy ở mốc mới. Bảng trên vẫn giữ kết quả trước."));
    } else {
      box.append(node("p", "Chỉ kiểm tra sức chứa. Chưa tính lại lịch, điểm hay cận cho điều kiện mới."));
    }
  }
  function reset() {
    const c = ctx.s.recipe;
    for (const id of ["seed", "profile", "scenario", "seconds"]) $(id).value = String(c[id]);
    $("funds").value = String(c.budget_pct);
    $("slots").value = String(c.capacity_pct);
    preview();
  }
  function useMethod(k) {
    method = k;
    resources();
    changeReference();
    if (!busy) preview();
  }
  function show(next, id) {
    ctx = next;
    source = id;
    method = ctx.s.decision.method;
    for (const key of examples) press($(key), key === source);
    $("reference").value = ctx.history ? "prior" : "v0";
    $("oldoption").disabled = !ctx.history;
    $("lookup").placeholder = "0–" + (ctx.p.n - 1);
    reset();
    explain();
    compare();
    useMethod(method);
    caution("invalid", "");
    $("result").hidden = false;
  }
  function loadSample(key) {
    if (busy) return;
    try {
      const next = M.inspect(globalThis.ScheduleCases[key]);
      const expected = {exchange: ["small", "exchange", 13601, 5], combined: ["smoke", "combined", 13601, 5],
        open: ["small", "combined", 13603, 0]}[key];
      const c = next.s.recipe;
      if (![c.profile, c.scenario, c.seed, c.seconds].every((v, i) => v === expected[i]) ||
          c.capacity_pct !== 100 || c.budget_pct !== M.scenarios[c.scenario][0]) {
        throw new Error("Mẫu không đúng nhãn");
      }
      show(next, key);
    } catch {
      $("result").hidden = true;
      for (const id of examples) press($(id), false);
      caution("invalid", "Không thể kiểm tra hồ sơ mẫu này. Hãy kiểm tra lại bộ tệp hoặc chọn mẫu khác.");
    } finally {
      $("loading").hidden = true;
    }
  }

  async function run() {
    if (busy || !local || $("run").disabled) return;
    busy = true;
    $("inputs").disabled = true;
    for (const k of examples) $(k).disabled = true;
    const aborter = new AbortController();
    const deadline = window.setTimeout(() => aborter.abort(), 90000);
    write("runStatus", "Đang lập lịch và kiểm trên máy. Hồ sơ phía trên vẫn là kết quả trước.");
    try {
      const view = await M.submit(window.location, window.fetch.bind(window), draft(), aborter.signal);
      busy = false;
      show(view, "local");
      write("runStatus", "Đã thay đồng thời toàn bộ bảng bằng kết quả mới trên máy.");
      $("overview").focus();
    } catch {
      write("runStatus", aborter.signal.aborted ?
        "Quá 90 giây chờ. Máy chủ có thể vẫn đang tính. Hồ sơ đang xem chưa đổi." :
        "Không nhận được hồ sơ hợp lệ. Kiểm tra máy chủ cục bộ và thông số. Hồ sơ đang xem chưa đổi.");
    } finally {
      window.clearTimeout(deadline);
      busy = false;
      $("inputs").disabled = false;
      $("run").disabled = false;
      for (const k of examples) $(k).disabled = false;
    }
  }
  function download() {
    const blob = new Blob([JSON.stringify(ctx.s, null, 2) + "\n"], {type: "application/json"});
    const link = node("a");
    link.href = URL.createObjectURL(blob);
    link.download = `lich-${ctx.s.recipe.seed}-${ctx.s.problem_sha256.slice(0, 10)}.json`;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(link.href), 3000);
  }
  async function copy() {
    const text = $("command").textContent + "\n" + $("verify").textContent;
    try {
      await navigator.clipboard.writeText(text);
      write("copied", "Đã sao chép.");
    } catch {
      write("copied", "Chọn từng lệnh phía trên và sao chép thủ công.");
    }
  }

  if (!M || !globalThis.ScheduleCases) {
    $("loading").hidden = true;
    caution("invalid", "Thiếu bộ dữ liệu hoặc mã kiểm tra. Hãy mở lại trang cùng đủ năm tệp.");
    return;
  }
  local = M.local(window.location);
  write("mode", local ? "Chế độ cục bộ" : "Ba hồ sơ mẫu");
  $("run").hidden = !local;
  for (const id of examples) listen(id, "click", () => loadSample(id));
  for (const k of M.methods) listen("choose-" + k, "click", () => useMethod(k));
  listen("jump", "click", () => {
    $("reference").value = ctx.history ? "prior" : "v0";
    useMethod(ctx.s.decision.method);
  });
  listen("reference", "change", changeReference);
  listen("filter", "change", filter);
  listen("lookup", "input", filter);
  listen("clear", "click", () => {
    $("lookup").value = "";
    $("filter").value = "all";
    filter();
    $("lookup").focus();
  });
  listen("offer", "change", trial);
  listen("prev", "click", () => selectPage(page - 1));
  listen("next", "click", () => selectPage(page + 1));
  listen("scenario", "change", () => {
    $("funds").value = String(M.scenarios[$("scenario").value][0]);
    preview();
  });
  listen("profile", "change", preview);
  for (const id of ["seed", "seconds", "funds", "slots"]) listen(id, "input", preview);
  listen("preset", "click", () => {
    if (busy || source !== "open") return;
    reset();
    $("seconds").value = "5";
    preview();
    $("seconds").focus();
  });
  listen("reset", "click", reset);
  listen("run", "click", run);
  listen("download", "click", download);
  listen("copy", "click", copy);
  const sample = new URLSearchParams(window.location.search).get("sample");
  loadSample(examples.includes(sample) ? sample : "exchange");
})();

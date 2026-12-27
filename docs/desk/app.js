/* Retail Decision Lab. Local simulation or public exercises with no remote writes. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const node = (tag, cls, txt) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (txt !== undefined) el.textContent = txt;
    return el;
  };
  const words = (id, str) => {
    $(id).textContent = str;
  };
  const show = (id, yes = true) => {
    $(id).hidden = !yes;
  };
  const ui = (id, fn) => $(id).addEventListener("click", fn);
  const button = (text, fn, cls = "") => {
    const b = node("button", cls, text);
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  };
  const nfmt = new Intl.NumberFormat("vi-VN");
  const num = (v) => nfmt.format(v).replace("-", "−");
  const price = (v) => num(v) + " đ";
  const delta = (v) => (v > 0 ? "+" : "") + price(v);
  const customer = (i) => String(i + 1).padStart(4, "0");
  const person = (i) => "NV" + String(i + 1).padStart(2, "0");
  const channel = ["Gọi", "SMS", "Ứng dụng"];
  const product = ["Gói dịch vụ", "Tái tục", "Rà soát"];
  const seeds = [3701, 3702, 3703];
  const names = {
    protect: "Giữ lịch",
    value: "Theo giá trị",
    incremental: "Theo phần tăng",
    density: "Theo tỷ suất",
    rebuild: "Lập từ đầu",
    candidate: "Tính phí khi xếp",
  };
  const notes = {
    protect:
      "Giữ việc cũ còn phù hợp theo thứ tự giá trị giảm dần, sau đó lấp các chỗ trống.",
    value:
      "Bỏ qua lịch cũ và chọn lần lượt theo giá trị dự báo của từng đề xuất.",
    incremental:
      "Chọn lần lượt theo phần lợi thêm so với bỏ việc khỏi lịch cũ.",
    density:
      "Ưu tiên phần lợi thêm trên một đồng giữ chỗ. Mẫu số tối thiểu là một đồng.",
    rebuild:
      "Tối ưu lại toàn lịch, bỏ qua lịch cũ khi chọn. Vẫn trừ phí thay đổi khi chấm.",
    candidate:
      "Cân nhắc cả phí hủy, đổi đề xuất và chuyển người khi tối ưu lại lịch.",
  };
  const methods = Object.keys(names);
  const holds = {
    hold_consent: "Cần xác minh quyền liên hệ",
    hold_load: "Cần xác minh nhân sự và tải việc",
    hold_cost: "Chưa xác minh mức phí đổi lịch",
    hold_model: "Cần kiểm tra giả định dự báo",
  };
  const isHold = (choice) => Object.hasOwn(holds, choice);
  const events = {
    withdrawn: "Buộc dừng",
    dropped: "Bỏ khỏi lịch",
    changed: "Đổi đề xuất",
    moved: "Chuyển người",
    added: "Thêm mới",
    kept: "Giữ nguyên",
  };
  const scenarios = {
    combined: "Kết hợp",
    absence: "Vắng người",
    withdrawals: "Rút đồng ý",
    contraction: "Giảm quỹ",
    custom: "Tự chọn",
  };
  const heads = {
    combined: "Ba thay đổi cùng lúc",
    absence: "Thiếu người phụ trách",
    withdrawals: "Một nhóm khách rút đồng ý",
    contraction: "Quỹ giảm một phần tư",
    custom: "Tình huống của bạn",
  };
  let local = false,
    current,
    focus,
    changes = [],
    page = 0,
    busy = false,
    pendingKey = null;
  const SIZE = 12;
  const endpoint = "/api/desk";
  const sample = (r, post = "") =>
    "examples/" + r.seed + "-" + r.scenario + post + ".json";
  const key = () =>
    Array.from(crypto.getRandomValues(new Uint8Array(16)), (v) =>
      v.toString(16).padStart(2, "0"),
    ).join("");
  function message(text, error = false) {
    $("msg").className = error ? "error" : "";
    words("msg", text);
    show("msg", Boolean(text));
  }
  async function io(path, data) {
    const init = { credentials: "omit", cache: "no-store", redirect: "error" };
    if (data)
      Object.assign(init, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
    const result = await fetch(path, init);
    if (!result.ok) {
      const issue = await result.json().catch(() => ({}));
      const failure = new Error(
        issue.error || "Chưa đọc được dữ liệu. Hãy tải lại trang.",
      );
      failure.status = result.status;
      throw failure;
    }
    return result.json();
  }
  async function perform(
    task,
    busyText = "Đang kiểm tra lịch…",
    target = "msg",
  ) {
    if (busy) return;
    busy = true;
    document.body.classList.add("working");
    $("content").setAttribute("aria-busy", "true");
    const dialog = document.querySelector("dialog[open]");
    const controls = dialog
      ? Array.from(
          dialog.querySelectorAll(
            "button:enabled,input:enabled,select:enabled",
          ),
        )
      : [];
    controls.forEach((c) => (c.disabled = true));
    if (target === "msg") message(busyText);
    else words(target, busyText);
    try {
      await task();
      message("");
      if (target !== "msg") words(target, "");
    } catch (err) {
      const text =
        err instanceof TypeError
          ? "Không tải được hồ sơ. Hãy kiểm tra máy chủ hoặc kết nối."
          : err.message;
      if (target === "msg" || !dialog?.open) {
        message(text, true);
        $("msg").focus();
      } else words(target, text);
    } finally {
      busy = false;
      document.body.classList.remove("working");
      $("content").removeAttribute("aria-busy");
      controls.forEach((c) => (c.disabled = false));
    }
  }
  function choose(id, value, label) {
    const o = node("option", "", label);
    o.value = value;
    $(id).append(o);
  }
  function pair(label, value, color = "") {
    const box = node("div");
    box.append(node("span", "hint", label), node("strong", color, value));
    return box;
  }
  function tag(method) {
    const x = current.exercise;
    return [
      method === current.choice ? "Đã chốt" : "",
      method === x.reference ? "Đối chứng" : "",
      method === x.recommendation ? "Đề xuất" : "",
    ]
      .filter(Boolean)
      .join(" · ");
  }
  function paintList() {
    const x = current.exercise;
    const ordered = methods
      .slice()
      .sort((a, b) => x.plans[b].score - x.plans[a].score);
    $("methods").replaceChildren();
    for (const m of ordered) {
      const b = button(
        "",
        () => {
          if (!busy) {
            focus = m;
            detail();
          }
        },
        "method",
      );
      b.dataset.method = m;
      const block = node("span");
      block.append(node("b", "", names[m]));
      if (tag(m)) block.append(node("small", "", tag(m)));
      b.append(block, node("span", "number", price(x.plans[m].score)));
      $("methods").append(b);
    }
  }
  const tone = (v) => (v < 0 ? "loss" : v > 0 ? "gain" : "");
  function score() {
    const x = current.exercise,
      p = x.plans[focus],
      reference = x.plans[x.reference];
    const box = $("score"),
      gap = x.ceiling - p.score;
    const label =
      focus === x.reference
        ? "Đang xem đối chứng"
        : "So với " + names[x.reference].toLowerCase();
    box.replaceChildren(
      pair("Điểm kế hoạch", price(p.score)),
      pair(
        label,
        delta(p.score - reference.score),
        tone(p.score - reference.score),
      ),
    );
    words("status", gap === 0 ? "Đạt cận tối ưu" : "Lịch khả thi");
    words("method", names[focus]);
    words("rule", notes[focus]);
    const [cancel, swap, move] = x.penalties;
    const c = p.changes;
    const used = node("dl", "ledgerMath");
    for (const [label, v] of [
      ["Giá trị dự báo sau phí kênh", p.gain],
      [
        "Bỏ khỏi lịch · " + c.dropped + " × " + num(cancel),
        -cancel * c.dropped,
      ],
      ["Đổi đề xuất · " + c.changed + " × " + num(swap), -swap * c.changed],
      ["Chuyển người · " + c.moved + " × " + num(move), -move * c.moved],
      ["Điểm kế hoạch", p.score],
    ]) {
      used.append(node("dt", "", label), node("dd", "", price(v || 0)));
    }
    $("proof").replaceChildren(
      used,
      node(
        "p",
        "hint",
        "Dừng bắt buộc do rút đồng ý hoặc loại thêm không tính phí. Tiền giữ chỗ giới hạn ngân sách, không được trừ lần thứ hai.",
      ),
      node(
        "p",
        "hint",
        "Cận trên cho điểm dự báo là " +
          price(x.ceiling) +
          ". Cách cận " +
          price(gap) +
          ". " +
          (gap
            ? "Chưa có chứng nhận lịch tốt nhất."
            : "Đã đạt giá trị tối đa của mô hình.") +
          " Cận này không áp dụng cho kết quả cuối kỳ.",
      ),
    );
  }
  function svgNode(name, attrs) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", name);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
    return el;
  }
  function flow() {
    const x = current.exercise,
      p = x.plans[focus],
      old = x.original.contacts;
    const c = p.changes;
    const panel = $("flow");
    panel.replaceChildren();
    const title = node("div", "row spread");
    title.append(
      node("h3", "", "Lịch cũ · " + num(old) + " việc"),
      node("h3", "", "Lịch mới · " + num(p.contacts) + " việc"),
    );
    const s = svgNode("svg", {
      viewBox: "0 0 560 90",
      role: "img",
      "aria-label":
        "Chuyển từ " +
        old +
        " việc sang " +
        p.contacts +
        " việc. Xem chú thích bên dưới.",
    });
    const scale = 555 / Math.max(old, p.contacts, 1);
    const legend = node("div", "legend");
    let at = 0,
      bt = 0;
    for (const kind of [
      "kept",
      "changed",
      "moved",
      "dropped",
      "withdrawn",
      "added",
    ]) {
      const ct = c[kind],
        w = ct * scale;
      const left = kind === "added" ? 0 : w,
        right = ["dropped", "withdrawn"].includes(kind) ? 0 : w;
      const b = button("", () => {
        clearFilters();
        $("event").value = kind;
        table();
        $("changes").focus();
        $("changes").scrollIntoView({ block: "start" });
      });
      b.append(
        node("i", kind),
        node("span", "", events[kind]),
        node("b", "", num(ct)),
      );
      b.disabled = !ct;
      legend.append(b);
      if (!ct) continue;
      const ribbon = svgNode("path", {
        class: kind,
        opacity: ".24",
        d:
          "M" +
          at +
          " 10 C" +
          at +
          " 53 " +
          bt +
          " 35 " +
          bt +
          " 80 H" +
          (bt + right) +
          " C" +
          (bt + right) +
          " 35 " +
          (at + left) +
          " 53 " +
          (at + left) +
          " 10Z",
      });
      if (left && right) {
        s.append(ribbon);
      }
      if (left)
        s.append(
          svgNode("rect", {
            x: at,
            y: 0,
            width: left,
            height: 10,
            class: kind,
          }),
        );
      if (right)
        s.append(
          svgNode("rect", {
            x: bt,
            y: 80,
            width: right,
            height: 10,
            class: kind,
          }),
        );
      at += left;
      bt += right;
    }
    panel.append(title, s, legend);
  }
  function meter(label, amount, limit, extra) {
    const group = node("div", "meter");
    const h = node("div", "row spread");
    h.append(
      node("span", "", label),
      node("b", "", limit ? num(amount) + " / " + num(limit) : "0 / 0"),
    );
    const bar = node("progress", amount === limit ? "full" : "");
    bar.max = limit || 1;
    bar.value = amount;
    bar.setAttribute("aria-label", label + " · " + extra);
    group.append(h, bar);
    return group;
  }
  function capacity() {
    const x = current.exercise,
      p = x.plans[focus];
    words("scope", names[focus] + " · " + num(p.contacts) + " việc");
    const m = $("budget");
    m.replaceChildren(meter("Giữ chỗ (đ)", p.reserve, x.budget, "đồng"));
    channel.forEach((name, i) =>
      m.append(meter(name, p.usage[i], x.capacity[i], "lượt")),
    );
    m.append(
      node(
        "p",
        "hint",
        "Còn " + price(x.budget - p.reserve) + " chưa giữ chỗ.",
      ),
    );
    const staff = $("people");
    staff.replaceChildren();
    x.staff.forEach((entry, i) => {
      const buttonText = person(i) + (entry.minutes ? "" : " · Vắng");
      const card = button(
        "",
        () => {
          clearFilters();
          $("staff").value = String(i);
          $("event").value = "all";
          table();
          $("changes").focus();
          $("changes").scrollIntoView({ block: "start" });
        },
        "person",
      );
      card.append(
        meter(buttonText, p.loads[i], entry.minutes, "phút"),
        node(
          "small",
          "",
          "Vùng " +
            (entry.region + 1) +
            " · " +
            entry.skills.map((v) => "P0" + (v + 2)).join("  "),
        ),
      );
      staff.append(card);
    });
  }
  function clearFilters() {
    $("event").value = "difference";
    $("staff").value = "all";
    $("client").value = "";
    page = 0;
  }
  function filtered() {
    const event = $("event").value,
      staff = $("staff").value,
      v = $("client").value.trim();
    return changes.filter(
      (r) =>
        (event === "all" ||
          (event === "difference" ? r.event !== "kept" : r.event === event)) &&
        (staff === "all" ||
          [r.before, r.after].some((t) => t?.[4] === Number(staff))) &&
        (!v || (/^\d{1,4}$/.test(v) && r.client + 1 === Number(v))),
    );
  }
  function job(row) {
    if (!row) return "—";
    const [, pr, , ch, id] = row;
    return (
      product[pr] +
      " · " +
      channel[ch] +
      (id === null ? "" : " · " + person(id))
    );
  }
  function table() {
    const found = filtered();
    page = Math.max(0, Math.min(page, Math.ceil(found.length / SIZE) - 1));
    const start = page * SIZE;
    const slice = found.slice(start, start + SIZE);
    words(
      "count",
      found.length
        ? start +
            1 +
            "–" +
            (start + slice.length) +
            " / " +
            num(found.length) +
            " khách"
        : "Không có khách phù hợp",
    );
    $("csv").disabled = !found.length;
    $("prev").disabled = page === 0;
    $("next").disabled = start + SIZE >= found.length;
    const body = $("changeList");
    if (!found.length) {
      body.replaceChildren(
        node(
          "p",
          "empty",
          "Không có dòng nào thỏa bộ lọc. Thử xem tất cả khách hoặc chọn người khác.",
        ),
      );
      return;
    }
    const columns = [
      "Mã khách",
      "Thay đổi",
      "Lịch cũ",
      "Lịch mới",
      "Phí đổi",
      "Giữ chỗ mới",
    ];
    const t = node("table");
    t.setAttribute("aria-label", "So sánh lịch trước và sau");
    const top = t.createTHead().insertRow();
    for (const label of columns) top.append(node("th", "", label));
    const b = t.createTBody();
    for (const r of slice) {
      const tr = b.insertRow();
      [
        customer(r.client),
        events[r.event],
        job(r.before),
        job(r.after),
        price(r.fee),
        price(r.after?.[7] ?? 0),
      ].forEach((v, i) => {
        const td = tr.insertCell();
        td.dataset.label = columns[i];
        const badge = node("span", "", v);
        if (i === 1) badge.prepend(node("i", r.event));
        td.append(badge);
      });
    }
    body.replaceChildren(t);
  }
  function detail() {
    changes = DeskAudit.compare(current.exercise, focus);
    for (const b of $("methods").children)
      b.setAttribute("aria-pressed", String(b.dataset.method === focus));
    score();
    flow();
    capacity();
    clearFilters();
    words(
      "tableNote",
      names[focus] +
        ". CSV gồm tất cả dòng thỏa bộ lọc. JSON gồm sáu lịch, chỉ có kết quả khi đã chốt.",
    );
    table();
  }
  function reveal() {
    const box = $("settlement"),
      x = current.exercise,
      k = current.choice,
      answer = current.outcomes;
    show("settlement", !!answer);
    if (!answer) {
      box.replaceChildren();
      return;
    }
    const group = comparison(answer, k);
    if (isHold(k)) {
      box.replaceChildren(
        node("h2", "", "Đã tạm dừng lượt này"),
        node("p", "", holds[k] + "."),
        node(
          "p",
          "hint",
          "Bạn chưa chọn lịch nào. Sáu kết quả dưới đây chỉ dùng để đối chiếu giả định. Mô hình không tính chi phí chờ nên không chấm điểm quyết định tạm dừng.",
        ),
        group,
      );
      return;
    }
    const gap = answer[k].realized - answer[x.reference].realized;
    const result = answer[k].realized,
      base = x.plans[k].score;
    const best = methods.reduce((a, b) =>
      answer[a].realized >= answer[b].realized ? a : b,
    );
    const head = node("div", "row spread");
    head.append(
      node("h2", "", "Kết quả cuối kỳ"),
      button("Tải hồ sơ JSON", exportData),
    );
    const summary = node("div", "outcome");
    summary.append(
      pair("Bạn đã chọn", names[k]),
      pair("Sau thực chi và phí", price(result)),
      pair("So với đối chứng", delta(gap), tone(gap)),
      pair("So với dự báo", delta(result - base), tone(result - base)),
    );
    const desc = node(
      "p",
      "",
      "Lợi ích gộp " +
        price(answer[k].gross) +
        " − thực chi " +
        price(answer[k].spend) +
        " − phí đổi " +
        price(x.plans[k].friction) +
        " = " +
        price(result) +
        ".",
    );
    const missed = answer[best].realized - result;
    const reference =
      "Đối chứng được chọn trước là “" + names[x.reference] + "”. ";
    const more = missed
      ? "Sau khi biết kết quả, “" +
        names[best] +
        "” cao hơn lựa chọn của bạn " +
        price(missed) +
        "."
      : "Lựa chọn của bạn đạt điểm cao nhất ở lượt này.";
    const diff = node(
      "p",
      "hint",
      reference + more + " Một lượt không đủ để kết luận cho danh mục khác.",
    );
    box.replaceChildren(head, summary, desc, diff, group);
  }
  function comparison(answer, k) {
    const x = current.exercise;
    const group = node("details");
    group.append(node("summary", "", "Đối chiếu kết quả sáu lịch"));
    const compare = node("div", "rank");
    compare.append(
      node("strong", "", "Phương án"),
      node("strong", "", "Dự báo"),
      node("strong", "", "Cuối kỳ"),
    );
    for (const m of methods
      .slice()
      .sort((a, b) => answer[b].realized - answer[a].realized)) {
      compare.append(
        button(
          names[m] + (k === m ? " ✓" : ""),
          () => {
            focus = m;
            detail();
            $("method").focus();
            $("method").scrollIntoView({ block: "center" });
          },
          "link",
        ),
        node("span", "", price(x.plans[m].score)),
        node("b", "", price(answer[m].realized)),
      );
    }
    group.append(compare);
    return group;
  }
  function showRow(r) {
    if (
      !!r.choice !== !!r.outcomes ||
      (r.choice && !methods.includes(r.choice) && !isHold(r.choice))
    )
      throw new Error("Thiếu quyết định hoặc kết quả.");
    DeskAudit.check(r.exercise, r.outcomes ?? null);
    current = r;
    const x = r.exercise,
      scene = x.recipe.scenario;
    const { pct, blocked, absent } = x.change;
    const status = isHold(r.choice)
      ? "Đã tạm dừng"
      : r.choice
        ? "Đã chốt"
        : r.id
          ? "Đã lưu trên máy"
          : "Lượt mẫu";
    words("mode", (local ? "CHẠY TRÊN MÁY" : "BẢN THỰC HÀNH") + " · 30 NGÀY");
    words(
      "project",
      "Hạt " + x.recipe.seed + "   /   " + num(x.n) + " khách   /   " + status,
    );
    words("scene", heads[scene]);
    const story =
      absent.length === 0
        ? "Đủ tám nhân viên"
        : absent.length === 8
          ? "Cả tám nhân viên vắng"
          : absent.map(person).join(", ") + " vắng";
    words(
      "narrative",
      story +
        ". Quỹ còn " +
        pct +
        "% của " +
        price(x.original_budget) +
        ". Hãy xếp lại " +
        num(x.original.contacts) +
        " việc dự kiến.",
    );
    words("envelope", price(x.budget));
    words("available", x.staff.length - absent.length + " / " + x.staff.length);
    words("blockedReason", scene === "custom" ? "Bị chặn" : "Rút đồng ý");
    words("removed", num(blocked.length) + " khách");
    if (scene === "custom") {
      const count = x.recipe.withdraw * 10;
      $("narrative").textContent +=
        " Có " +
        count +
        " khách rút đồng ý và " +
        (blocked.length - count) +
        " khách bị loại thêm.";
    }
    const quick = $("quick");
    quick.replaceChildren();
    for (const key of Object.keys(scenarios).slice(0, 4)) {
      const b = button(scenarios[key], () =>
        perform(() => launch({ seed: x.recipe.seed, scenario: key })),
      );
      b.setAttribute("aria-pressed", String(key === scene));
      if (key === scene) b.disabled = true;
      quick.append(b);
    }
    const tip =
      "Giữ đối chứng nếu hòa. Mọi lịch đều bị trừ phí thay đổi khi chấm.";
    words(
      "pickHint",
      isHold(r.choice)
        ? "Đã tạm dừng. Có thể kiểm tra sáu phương án giả định."
        : r.choice
          ? "Có thể xem tiếp từng lịch. Lựa chọn đã chốt được giữ nguyên."
          : "So sánh theo điểm kế hoạch. Kết quả cuối kỳ đang ẩn.",
    );
    words("explain", tip);
    words(
      "origin",
      "Kiểm tại trình duyệt gồm phút, kỹ năng, vùng, quyền liên hệ bị rút, kênh, ngân sách và tiền theo các hàng hiển thị. Kiểm chứng cận và từng khoản thực chi cần hồ sơ nguồn trong Python.",
    );
    words(
      "scopeNote",
      r.id
        ? "Mã lượt " +
            r.id +
            " · phiên bản " +
            r.version +
            ". Lịch sử chỉ lưu trên máy này."
        : "Đây là ví dụ đã tính sẵn. Tệp kết quả công khai được tải khi chốt. Việc ẩn số chỉ phục vụ bài tập.",
    );
    words("hash", "Dấu đầu vào SHA-256 · " + x.input_hash);
    show("decide", !r.choice);
    show("hold", !r.choice);
    show("repeat", !!r.choice);
    focus = methods.includes(r.choice) ? r.choice : x.recommendation;
    paintList();
    reveal();
    detail();
    show("stage");
    $("setup").disabled = false;
    $("math").open = false;
    pendingKey = null;
  }
  const identity = (r) => JSON.stringify(r);
  let latest;
  async function launch(recipe, preview = false) {
    if (!preview && local) {
      if (latest?.formula !== identity(recipe))
        latest = { formula: identity(recipe), key: key() };
      const row = await io(endpoint + "/start", { key: latest.key, recipe });
      showRow(row);
      latest = null;
    } else {
      showRow({ exercise: await io(sample(recipe)), version: 1, choice: null });
    }
  }
  function ranges() {
    words("pctText", $("pct").value + "%");
    words("withdrawText", $("withdraw").value + "%");
  }
  function toggle() {
    const custom = $("case").value === "custom";
    show("custom", custom);
    $("custom").disabled = !custom;
    $("seed").parentElement.hidden = custom;
    if (!local) return;
    if (custom && current?.exercise.recipe.scenario !== "custom")
      $("customSeed").value = $("seed").value;
  }
  function setup() {
    if (busy) return;
    const x = current?.exercise,
      r = x?.recipe;
    $("case").value = r?.scenario || "combined";
    if (
      r &&
      !Array.from($("seed").options).some((o) => o.value === String(r.seed))
    )
      choose("seed", r.seed, "Hạt " + r.seed);
    $("seed").value = String(r?.seed ?? 3701);
    $("customSeed").value = String(r?.seed ?? 3701);
    $("exclude").value = (r?.exclude || []).map(customer).join(", ");
    $("pct").value = x?.change.pct ?? 80;
    $("withdraw").value = r?.withdraw ?? (x ? x.change.blocked.length / 10 : 6);
    for (const c of $("team").querySelectorAll("input"))
      c.checked = x ? x.change.absent.includes(+c.value) : false;
    ranges();
    toggle();
    words("cfgError", "");
    $("settings").showModal();
  }
  function recipe() {
    const scenario = $("case").value;
    if (scenario !== "custom") return { seed: +$("seed").value, scenario };
    const provided = $("exclude").value.trim();
    const raw = provided ? provided.split(",").map((s) => s.trim()) : [];
    if (
      raw.length > 100 ||
      raw.some((t) => !/^\d{1,4}$/.test(t) || +t < 1 || +t > 1000)
    ) {
      throw new Error(
        "Dùng tối đa 100 mã số từ 0001 đến 1000, ngăn cách bằng dấu phẩy.",
      );
    }
    if (new Set(raw.map(Number)).size !== raw.length)
      throw new Error("Danh sách loại thêm có mã bị lặp.");
    return {
      scenario,
      seed: +$("customSeed").value,
      pct: +$("pct").value,
      withdraw: +$("withdraw").value,
      exclude: raw.map((v) => Number(v) - 1).sort((a, b) => a - b),
      absent: Array.from($("team").querySelectorAll("input:checked"), (c) =>
        Number(c.value),
      ),
    };
  }
  function confirmChoice(hold = false) {
    if (busy || current.choice) return;
    const note =
      names[focus] +
      " · " +
      price(current.exercise.plans[focus].score) +
      " theo dự báo. " +
      (local
        ? "Lựa chọn được ghi một lần trên máy này."
        : "Kết quả mô phỏng chỉ hiện trong lượt này. Tải JSON nếu muốn lưu.");
    show("why", hold);
    words("confirmTitle", hold ? "Tạm dừng cả sáu lịch?" : "Chốt phương án?");
    words("go", hold ? "Xác nhận tạm dừng" : "Chốt lựa chọn");
    words(
      "confirmNote",
      hold
        ? "Lưu lý do, kết thúc lượt và mở kết quả giả định để đối chiếu."
        : note,
    );
    words("decisionError", "");
    $("confirm").showModal();
  }
  async function decide() {
    const x = current.exercise;
    const selected = $("why").hidden ? focus : $("reason").value;
    if (!methods.includes(selected) && !isHold(selected))
      throw new Error("Chọn lý do tạm dừng.");
    if (local) {
      if (!current.id) {
        if (!pendingKey) pendingKey = key();
        const row = await io(endpoint + "/start", {
          key: pendingKey,
          recipe: x.recipe,
        });
        DeskAudit.check(row.exercise, row.outcomes ?? null);
        if (
          x.code !== row.exercise.code ||
          x.recommendation !== row.exercise.recommendation ||
          x.reference !== row.exercise.reference ||
          x.ceiling !== row.exercise.ceiling ||
          !methods.every(
            (m) => x.plans[m].checksum === row.exercise.plans[m].checksum,
          ) ||
          x.input_hash !== row.exercise.input_hash ||
          row.choice
        ) {
          showRow(row);
          $("confirm").close();
          throw new Error(
            "Lịch tính trên máy khác ví dụ. Hãy xem lại trước khi chốt.",
          );
        }
        current = row;
        pendingKey = null;
      }
      if (!pendingKey) pendingKey = key();
      const locked = await io(endpoint + "/decide", {
        key: pendingKey,
        id: current.id,
        version: current.version,
        choice: selected,
      });
      if (
        locked.choice !== selected ||
        locked.id !== current.id ||
        locked.exercise.input_hash !== x.input_hash ||
        locked.exercise.code !== x.code ||
        locked.exercise.plans[focus].checksum !== x.plans[focus].checksum
      )
        throw new Error("Lượt trả về không khớp. Hãy xem lịch sử.");
      showRow(locked);
    } else {
      const answers = await io(sample(x.recipe, "-outcomes"));
      showRow({ ...current, choice: selected, outcomes: answers, version: 2 });
    }
    $("confirm").close();
    $("settlement").focus();
    $("settlement").scrollIntoView({ block: "start" });
  }
  async function history() {
    const { history: rows } = await io(endpoint + "/history");
    const list = $("records");
    list.replaceChildren();
    if (!rows.length)
      list.append(
        node(
          "p",
          "hint",
          "Chưa có lượt lưu. Chọn Đổi tình huống để tạo lượt đầu tiên.",
        ),
      );
    for (const item of rows) {
      const when = new Date(item.created).toLocaleString("vi-VN");
      const { seed, scenario, pct } = item.details;
      const title =
        "Hạt " +
        seed +
        " · " +
        scenarios[scenario] +
        (pct === null ? "" : " · Quỹ " + pct + "%");
      const b = button("", () =>
        perform(
          async () => {
            showRow(await io(endpoint + "/case/" + item.id));
            $("archive").close();
            $("content").focus();
            window.scrollTo(0, 0);
          },
          "Đang mở…",
          "historyError",
        ),
      );
      b.append(
        node("span", "", title),
        node("small", "", when + " · " + item.id.slice(0, 8)),
        node(
          "strong",
          "",
          isHold(item.choice)
            ? "Tạm dừng · " + holds[item.choice]
            : item.choice
              ? names[item.choice]
              : "Chưa chốt",
        ),
      );
      list.append(b);
    }
    const msg = node("p", "warning");
    msg.id = "historyError";
    msg.setAttribute("role", "status");
    list.append(msg);
    $("archive").showModal();
  }
  function save(type, text, extension) {
    const blob = new Blob([text], { type });
    const a = node("a"),
      r = current.exercise.recipe;
    const url = URL.createObjectURL(blob);
    a.download =
      "rdl-" + r.seed + "-" + r.scenario + "-" + focus + "." + extension;
    a.href = url;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2500);
  }
  function exportData() {
    save(
      "application/json;charset=utf-8",
      JSON.stringify({ viewed: focus, ...current }, null, 2) + "\n",
      "json",
    );
  }
  function exportRows() {
    const x = current.exercise;
    const rows = [
      [
        "Hạt",
        "Kịch bản",
        "Phương án xem",
        "Khách giả lập",
        "Thay đổi",
        "Lịch cũ",
        "Lịch mới",
        "Phí đổi (đồng)",
        "Giữ chỗ mới (đồng)",
        "Điểm dự báo trước phí đổi (đồng)",
        "Phạm vi",
      ],
    ];
    for (const r of filtered())
      rows.push([
        x.recipe.seed,
        scenarios[x.recipe.scenario],
        names[focus],
        "KH" + customer(r.client),
        events[r.event],
        job(r.before),
        job(r.after),
        r.fee,
        r.after?.[7] ?? 0,
        r.after?.[6] ?? 0,
        x.notice,
      ]);
    const quote = (v) => '"' + String(v).replaceAll('"', '""') + '"';
    save(
      "text/csv;charset=utf-8",
      "\uFEFF" + rows.map((r) => r.map(quote).join(",")).join("\r\n") + "\r\n",
      "csv",
    );
  }
  function bind() {
    for (const s of seeds) choose("seed", s, "Hạt " + s);
    if (local) choose("case", "custom", "Tự điều chỉnh");
    for (let i = 0; i < 8; i++) {
      const label = node("label");
      const c = node("input");
      c.type = "checkbox";
      c.value = i;
      label.append(c, person(i));
      $("team").append(label);
    }
    choose("event", "difference", "Có thay đổi");
    choose("event", "all", "Tất cả khách trong lịch");
    for (const k in events) choose("event", k, events[k]);
    choose("staff", "all", "Tất cả nhân viên");
    for (let i = 0; i < 8; i++) choose("staff", i, person(i));
    for (const id of ["event", "staff", "client"])
      $(id).addEventListener("input", () => {
        page = 0;
        table();
      });
    for (const id of ["pct", "withdraw"])
      $(id).addEventListener("input", ranges);
    $("case").addEventListener("change", toggle);
    $("cfg").addEventListener("submit", (e) => {
      e.preventDefault();
      perform(
        async () => {
          await launch(recipe());
          $("settings").close();
          $("content").focus();
          window.scrollTo(0, 0);
        },
        local ? "Đang tính và kiểm sáu lịch…" : "Đang mở tình huống…",
        "cfgError",
      );
    });
    document
      .querySelectorAll("[data-dismiss]")
      .forEach((b) => (b.onclick = () => b.closest("dialog").close()));
    document.querySelectorAll("dialog").forEach(
      (d) =>
        (d.oncancel = (e) => {
          if (busy) e.preventDefault();
        }),
    );
    ui("clear", () => {
      clearFilters();
      table();
    });
    ui("prev", () => {
      page--;
      table();
    });
    ui("next", () => {
      page++;
      table();
    });
    ui("csv", exportRows);
    ui("export", exportData);
    ui("guide", () => $("help").showModal());
    ui("setup", setup);
    ui("repeat", setup);
    ui("history", () => perform(history, "Đang đọc sổ…"));
    choose("reason", "", "Chọn lý do");
    for (const [k, v] of Object.entries(holds)) choose("reason", k, v);
    ui("decide", () => confirmChoice(false));
    ui("hold", () => {
      $("reason").value = "";
      confirmChoice(true);
    });
    ui("go", () => perform(decide, "Đang kiểm tra lựa chọn…", "decisionError"));
    show("history", local);
    words(
      "setupNote",
      local
        ? "Hệ thống tạo mới dữ liệu giả lập theo hạt và lưu lượt trên máy này. Cùng hạt dùng chung lịch gốc."
        : "Chọn một trong 12 lượt mẫu được tính sẵn. Dùng bản cài trên máy để tự thay quỹ, nhân sự và quyền liên hệ.",
    );
    words(
      "how",
      local
        ? "Khi chốt hoặc mở lượt mới, máy tính sẽ lập và kiểm lại từng lịch. Bạn có thể xem lại lựa chọn trong lịch sử."
        : "Mỗi lượt mẫu được tính trước. Bạn có thể truy cập tệp dữ liệu công khai, nên cơ chế ẩn kết quả chỉ dùng để tự luyện.",
    );
  }
  perform(async () => {
    if (
      location.protocol === "http:" &&
      ["127.0.0.1", "localhost"].includes(location.hostname)
    ) {
      try {
        const info = await io(endpoint);
        local = info.local === true && info.schema === "rdl.rehearsal.1";
      } catch (err) {
        // A damaged local journal must never look like an empty static preview.
        if (err.status !== 404) throw err;
      }
    }
    bind();
    await launch({ seed: 3701, scenario: "combined" }, true);
  });
})();

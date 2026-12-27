/* Five paired pilot protocols. Inputs are the two local publication files only. */
(function () {
  "use strict";
  const M = globalThis.RetailPilot;
  const profiles = {
    pricing: {
      code: "P02",
      name: "Biểu phí",
      noun: "hồ sơ",
      question: "Chọn biểu phí nào khi nhu cầu thay đổi?",
      idea: "Phương án mới so 1.872 danh mục để giảm mức lãi bỏ lỡ lớn nhất trong sáu trạng thái dự báo.",
      rule: "Điểm là lãi kỳ vọng tăng thêm trong 12 tháng so với các lựa chọn ngoài gói. Đã trừ chi phí quyền lợi và vận hành. Khách có thể không chọn gói nào.",
      limit:
        "Một biểu phí áp dụng chung cả kỳ. Điểm cao hơn chưa cho biết nhóm thu nhập thấp có dễ tiếp cận dịch vụ hơn hay không.",
      action:
        "Xem danh mục, phí, điều kiện miễn và quyền lợi của từng bậc. Danh mục được chốt trước khi quan sát nhu cầu.",
      scenarios: [
        ["Nhu cầu gốc", "Dùng nhiễu ẩn của nhu cầu, độ nhạy phí và số dư."],
        ["Nhạy phí hơn", "Tăng trọng số nhóm đầu và độ nhạy phí, tăng mức dùng quyền lợi, giảm nhu cầu."],
        [
          "Nhạy phí ít hơn",
          "Tăng trọng số nhóm cuối, giảm độ nhạy phí và mức dùng quyền lợi, tăng nhu cầu.",
        ],
      ],
      methods: {
        reference: [
          "Lãi dự báo cao nhất",
          "Chọn danh mục có lãi kỳ vọng cao nhất ở trạng thái danh nghĩa.",
        ],
        baseline: ["Giữ hai gói gốc", "Giữ hai bậc phí cố định, không thêm bậc thứ ba."],
        guard: [
          "Giới hạn phí và ngưỡng",
          "Giảm lãi bỏ lỡ với ràng buộc không tăng phí hay ngưỡng miễn của hai bậc đầu.",
        ],
        worst: [
          "Bảo vệ lãi tối thiểu",
          "Chọn danh mục có mức lãi thấp nhất cao nhất trong sáu trạng thái dự báo.",
        ],
      },
    },
    deposits: {
      code: "P03",
      name: "Tái tục",
      noun: "hồ sơ",
      question: "Ưu đãi tái tục còn có lợi khi giá vốn đổi?",
      idea: "Phương án mới chọn kỳ hạn và mức ưu đãi theo nhóm. Mô hình xét bốn đường giá trị vốn và khả năng nhiều khách cùng tái tục.",
      rule: "Điểm là giá trị tăng thêm trên cả kỳ hạn sau lãi ưu đãi, phí liên hệ, chi phí chuyển nội bộ và vốn dư. Tiền chuyển từ tài khoản có sẵn không làm tăng vốn mới.",
      limit:
        "Mỗi hạt được chấm trên 256 đường mô phỏng. Chưa xét rút trước hạn hoặc tái tục một phần. Lãi ưu đãi có thể phát sinh cả với người vốn đã ở lại.",
      action:
        "Xem các nhóm được chọn, kỳ hạn, số điểm cơ bản cộng thêm và phần vốn mới ròng sau khi trừ chuyển nội bộ.",
      scenarios: [
        ["Giá vốn gốc", "Giá trị vốn tăng dần theo kỳ hạn. Mức phụ thuộc của biến chuẩn ẩn là 0,08."],
        [
          "Giảm đều theo kỳ",
          "Giảm giá trị của cả ba kỳ hạn, nâng mức phụ thuộc của biến chuẩn ẩn lên 0,36.",
        ],
        [
          "Kỳ dài mất giá",
          "Giá trị kỳ 3 tháng cao nhất và kỳ 12 tháng thấp nhất. Mức phụ thuộc giữ ở 0,36.",
        ],
      ],
      methods: {
        reference: ["Tối ưu danh nghĩa", "Tối ưu dòng vốn trung bình theo một đường giá trị dự báo."],
        baseline: ["Giữ nguyên", "Không mời ưu đãi. Mọi mức tăng thêm đều được so với cách này."],
        balance: [
          "Ưu tiên nhóm có gốc lớn",
          "Xét nhóm theo tổng tiền gửi giảm dần rồi chọn mức có lợi ích tăng thêm cao nhất.",
        ],
        uniform: ["Đồng loạt kỳ 6 tháng", "Mỗi nhóm đủ hạn mức được mời kỳ 6 tháng, cộng 10 điểm cơ bản."],
        marginal: ["Ưu tiên hiệu quả chi", "Chọn lần lượt mức tăng lợi ích trên mỗi đơn vị quỹ cam kết."],
      },
    },
    reserves: {
      code: "P04",
      name: "Dự phòng vốn",
      noun: "hồ sơ",
      question: "Nên chừa bao nhiêu vốn khi mức dùng tăng?",
      idea: "Phương án mới giữ vốn cho một cú sốc chung và một vùng chưa biết trước. Danh mục hợp lệ khi chốt vẫn có thể vượt vốn sau biến động.",
      rule: "Điểm bằng thu ròng 12 tháng trừ chi phí giữ chỗ và phần vượt vốn. Phần vượt được tính theo mức lớn hơn giữa vượt tổng và tổng các mức vượt vùng.",
      limit:
        "Vượt vốn sau biến động làm giảm điểm dù danh mục ban đầu khả thi. Điểm này khác thu nhập thực nhận. Mức bảo vệ chỉ áp dụng trong tập giả định của mô hình.",
      action:
        "Xem hành động giữ nguyên, tăng theo bậc hoặc chuyển rà soát. Đối chiếu phần giữ chỗ lúc chốt với vốn sử dụng sau biến động.",
      scenarios: [
        ["Mức dùng gốc", "Giữ nhiễu ẩn của mô hình và chấm trên các trần vốn ban đầu."],
        ["Tăng tại một vùng", "Nhân nhu cầu với 1,20 trên toàn danh mục và dùng 1,45 ở vùng bị tác động."],
        ["Giảm tại cùng vùng", "Nhân nhu cầu với 0,80 và dùng 0,55 ở chính vùng đã chịu cú sốc tăng."],
      ],
      methods: {
        reference: [
          "Dự phòng cố định 5%",
          "Dùng 95% giới hạn vốn tổng và giới hạn từng vùng khi lập kế hoạch.",
        ],
        baseline: ["Không chừa vốn", "Cho phép phân bổ tới toàn bộ trần đã công bố."],
        scenario_v2: ["Mô hình của Studio", "Dùng chính sách nhiều kịch bản ở vòng nghiên cứu trước."],
        fixed_10: [
          "Dự phòng cố định 10%",
          "Dùng 90% giới hạn vốn tổng và giới hạn từng vùng khi lập kế hoạch.",
        ],
      },
    },
    shifts: {
      code: "P09",
      name: "Ca làm việc",
      noun: "hồ sơ",
      question: "Đổi ca ngay hay chờ thêm tín hiệu?",
      idea: "Phương án mới xem số lượt đến trước phút 30 và 90. Mỗi lần chỉ chuyển tổ đã đăng ký, có tính phí giữ chỗ và thực hiện.",
      rule: "Điểm quy đổi theo hồ sơ đúng hạn mỗi ngày, trừ chi phí điều động, chờ lâu, tồn và làm lại. Đây là thước đo vận hành giả lập.",
      limit:
        "Có 68 nhân viên và 24 người cho phép chuyển ca. Mô hình dự báo tải không bảo đảm giảm thiệt hại trên mọi dòng hồ sơ. Tình huống đảo chiều có thể gây thiếu người cuối ngày.",
      action:
        "Kiểm hai lần điều động, số người chuyển vào phút 60 và 120, thời gian nghỉ, hồ sơ tồn và thời gian xử lý lại.",
      scenarios: [
        ["Luồng đến gốc", "Lịch đầu ngày có 17 người vào phút 0 và 51 người vào phút 240."],
        ["Dồn về đầu ngày", "Dời giờ đến sớm hai tiếng, chặn giờ tối thiểu ở 0 và giữ phần phút."],
        [
          "Tải chuyển về cuối",
          "Những lượt đầu giống tình huống dồn sớm. Các lượt sau một mốc ẩn lại đến muộn hơn bình thường.",
        ],
      ],
      methods: {
        reference: ["Chuyển ở phút 30", "Chọn số người theo bốn dự báo tải, ưu tiên hồ sơ gần hạn nhất."],
        baseline: ["Giữ lịch cố định", "Không mua quyền chuyển ca, ưu tiên hồ sơ gần hạn nhất."],
        threshold: ["Chuyển khi đủ 23 lượt", "Có ít nhất 23 hồ sơ đầu ngày thì chuyển ngay 24 người."],
        old_candidate: [
          "Bảo vệ người chờ lâu",
          "Điều động như tham chiếu và ưu tiên bảo vệ thời gian chờ 90 phút.",
        ],
        staged: [
          "Chuyển hai đợt",
          "Nếu đủ 23 lượt thì chuyển 12 người, thêm 12 nếu giờ sau có ít nhất 60 lượt.",
        ],
        delayed: [
          "Chờ đến phút 90",
          "Chỉ chuyển 24 người khi cả hai ngưỡng đầu ngày và giờ tiếp theo cùng đạt.",
        ],
      },
    },
    refill: {
      code: "P13",
      name: "Tiếp quỹ",
      noun: "máy giả lập",
      question: "Điều chỉnh tiếp quỹ khi chỉ thấy lượng đã phục vụ?",
      idea: "Phương án mới sửa lịch vào các ngày 4, 7 và 10. Khi máy cạn, lượng đã phục vụ chỉ cho biết mức cầu tối thiểu.",
      rule: "Điểm bằng âm tổng phí chuyến, giữ tồn, thiếu cầu và hụt tồn cuối kỳ. Điểm ít âm hơn nghĩa là chi phí thấp hơn. Cả chuyến không nạp thêm vẫn chịu phí.",
      limit:
        "Mọi lịch dùng tối đa 604 lượt trong 14 ngày. Ba lần sửa lịch tương lai chưa tính phí tổ chức lại. So với lịch cố định có thể bao gồm lợi ích của chính quyền sửa lịch.",
      action:
        "Xem lượt đã chốt, mức tồn đích, số lượt còn lại và lượng thực phục vụ trước mỗi lần sửa. Không có vị trí hoặc lịch vận hành thực.",
      scenarios: [
        ["Cầu gốc", "Giữ cường độ mô phỏng theo lịch sử, có biến động chung theo ngày và riêng từng máy."],
        ["Cầu còn 40%", "Mức cầu giảm từ đầu kỳ và duy trì ở 40% cường độ ban đầu."],
        [
          "Cầu bật lên 160%",
          "Bảy ngày đầu giống tình huống giảm. Từ ngày 7 cường độ tăng lên 160%. Mốc ngày 10 mới dùng được thông tin này.",
        ],
      ],
      methods: {
        reference: ["Lịch nhiều kịch bản cố định", "Chọn một lịch trên 128 đường dự báo và giữ suốt kỳ."],
        baseline: ["Lịch dự báo điểm", "Chốt một lịch theo dự báo tất định từ đầu kỳ."],
        simple: [
          "Sửa dự báo và cộng đệm",
          "Dùng lượng đã phục vụ để sửa dự báo điểm, cộng thêm hai bó trong giới hạn.",
        ],
        state: ["Chỉ cập nhật tồn", "Cập nhật tồn và lượt còn lại, giữ nguyên dự báo cầu."],
        naive: [
          "Cập nhật theo lượng đã phục vụ",
          "Dùng tỷ lệ phục vụ trên dự báo, chưa xử lý riêng những ngày máy cạn.",
        ],
      },
    },
  };
  const outcomes = {
    pricing: [
      ["new_customers", "Số khách dự kiến chọn gói"],
      ["fees_k", "Phí thu được (nghìn đồng)"],
      ["benefits_k", "Chi phí quyền lợi (nghìn đồng)"],
      ["overhead_k", "Vận hành (nghìn đồng)"],
      ["lost_waiver", "Số khách dự kiến mất miễn phí"],
      ["watch_uptake_pct", "Nhóm theo dõi chọn gói (%)"],
      ["watch_high_fee_pct", "Nhóm theo dõi chịu phí cao (%)"],
    ],
    deposits: [
      ["contacts", "Số hồ sơ được mời"],
      ["bank_k", "Vốn mới ròng (nghìn đồng)"],
      ["internal_k", "Chuyển nội bộ (nghìn đồng)"],
      ["value_k", "Giá trị sử dụng vốn (nghìn đồng)"],
      ["interest_k", "Lãi ưu đãi (nghìn đồng)"],
      ["cost_k", "Tổng chi phí (nghìn đồng)"],
      ["negative_paths", "Số đường lỗ trong 256 đường"],
    ],
    reserves: [
      ["increases_count", "Số lượt tăng hạn mức"],
      ["reviews_count", "Số lượt rà soát"],
      ["reserve_pct", "Vốn chừa lúc lập kế hoạch (%)"],
      ["net_k", "Thu ròng (nghìn đồng)"],
      ["fee_k", "Phí giữ chỗ (nghìn đồng)"],
      ["shortfall_k", "Phần thiếu vốn (nghìn đồng)"],
      ["over_count", "Tỷ lệ hạt vượt vốn tổng (%)", 100],
      ["region_excess_k", "Tổng phần vượt vốn vùng (nghìn đồng)"],
      ["el_excess_k", "Vượt trần tổn thất kỳ vọng (nghìn đồng)"],
    ],
    shifts: [
      ["moved_staff", "Nhân viên chuyển ca"],
      ["option_cost", "Phí dự phòng (điểm)"],
      ["move_cost", "Phí chuyển ca (điểm)"],
      ["on_time", "Hồ sơ đúng hạn"],
      ["long_wait_count", "Hồ sơ chờ trên 120 phút"],
      ["backlog", "Hồ sơ tồn cuối ngày"],
      ["repeat_done", "Lượt làm lại hoàn tất"],
    ],
    refill: [
      ["trips", "Số chuyến đã đi"],
      ["empty_trips", "Chuyến không nạp thêm"],
      ["fill_rate", "Tỷ lệ đáp ứng theo bó (%)", 100],
      ["transport_k", "Phí chuyến (nghìn đồng)"],
      ["holding_k", "Giữ tồn (nghìn đồng)"],
      ["shortage_cost_k", "Thiếu cầu (nghìn đồng)"],
      ["terminal_cost_k", "Hụt tồn cuối kỳ (nghìn đồng)"],
    ],
  };
  const notes = {
    pricing:
      "Nhóm theo dõi có thu nhập giả lập dưới 9 triệu đồng mỗi tháng. Phí cao nghĩa là phí tháng vượt 0,5% thu nhập. Tỷ lệ dùng toàn bộ nhóm làm mẫu số.",
    deposits:
      "Vốn mới ròng đã loại tiền chuyển nội bộ. Tổng chi phí đã gồm lãi ưu đãi, phí liên hệ, tiền chuyển nội bộ quy đổi và phí vốn dư.",
    reserves:
      "Số hạt vượt vốn sau biến động khác với số lỗi hạn mức lúc lập kế hoạch. Chi phí giữ chỗ và thiếu vốn đều làm giảm điểm.",
    shifts:
      "Phí giữ quyền chuyển ca vẫn phát sinh khi không chuyển người. Chi phí quy đổi theo hồ sơ đúng hạn tương đương.",
    refill:
      "Điểm là âm tổng chi phí. Điểm âm là quy ước tính chi phí, không cho biết kết quả kinh doanh lãi hay lỗ.",
  };
  const el = (id) => document.getElementById(id);
  const txt = (id, value) => {
    el(id).textContent = value;
  };
  const on = (id, type, fn) => el(id).addEventListener(type, fn);
  function make(tag, text, cls) {
    const item = document.createElement(tag);
    if (text !== undefined) item.textContent = text;
    if (cls) item.className = cls;
    return item;
  }
  function option(value, label) {
    const item = make("option", label);
    item.value = value;
    return item;
  }
  function button(label, fn, cls) {
    const item = make("button", label, cls);
    item.type = "button";
    item.addEventListener("click", fn);
    return item;
  }
  function pressed(item, enabled) {
    item.setAttribute("aria-pressed", String(enabled));
  }
  const nf = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 });
  const pf = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
  function fmt(x) {
    if (x === 0) return "0";
    const y = Math.abs(x);
    return (
      (x < 0 ? "−" : "") + (y < 0.005 || y >= 1e10 ? y.toExponential(2).replace(".", ",") : nf.format(y))
    );
  }
  const signed = (x) => (x > 0 ? "+" : "") + fmt(x);
  const pct = (x) => pf.format(x / 3) + "%";
  function pvalue(x) {
    if (x === 0) return "p dưới ngưỡng biểu diễn số";
    if (x < 0.0001) return "p < 0,0001";
    return "p = " + x.toLocaleString("vi-VN", { maximumSignificantDigits: 5 });
  }
  const color = (x) => (M.outcome(x) > 0 ? "positive" : M.outcome(x) < 0 ? "negative" : "");
  function metric(id, value, plain = false) {
    const target = el(id);
    target.className = (id === "gain" ? "score " : "") + color(value);
    target.textContent = plain ? fmt(value) : signed(value);
  }
  let toastTimer;
  function toast(message) {
    txt("toast", message);
    el("toast").hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      el("toast").hidden = true;
    }, 3800);
  }
  async function copy(value) {
    try {
      await navigator.clipboard.writeText(value);
      toast("Đã chép vào bộ nhớ tạm.");
    } catch {
      window.prompt("Sao chép nội dung bên dưới", value);
    }
  }
  const params = new URLSearchParams(location.search);
  const state = {
    name: M.STUDIES.includes(params.get("study")) ? params.get("study") : "pricing",
    method: "reference",
    w: M.even(),
    track: params.get("track") === "worst" ? "worst" : "weighted",
    seed: params.get("seed"),
    scenario: M.CASES.includes(params.get("scenario")) ? params.get("scenario") : "base",
  };
  if (M.ROSTER[state.name].slice(1).includes(params.get("vs"))) state.method = params.get("vs");
  const requested = (params.get("w") || "").split(",").map((x) => (/^\d{1,3}$/.test(x) ? Number(x) : NaN));
  if (M.verifiedWeights(requested)) state.w = requested;
  const studyButtons = new Map();
  let weightAnchor = null;
  let publication = null,
    view = null,
    selected = 0,
    marker = null,
    highlight = null;

  function protocol() {
    const { name, method } = state,
      p = profiles[name];
    for (const [key, b] of studyButtons) pressed(b, name === key);
    el("studySelect").value = name;
    txt("studyMeta", p.code + " · " + nf.format(M.SIZES[name][0]) + " " + p.noun + " mỗi hạt");
    txt("question", p.question);
    txt("idea", p.idea);
    txt("scoreRule", p.rule);
    txt("limits", p.limit);
    el("protocolLink").href =
      "https://github.com/GauDenAQ/retail-decision-lab/blob/main/pilots/" + name + "/PROTOCOL.md";
    el("rival").replaceChildren(
      ...M.ROSTER[name]
        .slice(1)
        .map((k) => option(k, p.methods[k][0] + (k === "reference" ? " · chính" : ""))),
    );
    el("rival").value = method;
    txt("rivalText", p.methods[method][1]);
  }

  function setStudy(name, seed = null) {
    if (!M.STUDIES.includes(name)) return;
    weightAnchor = null;
    Object.assign(state, {
      name,
      seed,
      method: "reference",
      w: M.even(),
      track: "weighted",
      scenario: "base",
    });
    protocol();
    if (publication) update();
  }
  function selectMethod(method) {
    if (!M.ROSTER[state.name].slice(1).includes(method)) return;
    if (method !== state.method) weightAnchor = null;
    state.method = method;
    el("rival").value = method;
    txt("rivalText", profiles[state.name].methods[method][1]);
    if (publication) update();
  }
  function chooseWeight(index, value, isolate = false) {
    // Reuse the original split across successive drag and keyboard events.
    // Rebalancing the last rounded integers would depend on the path taken.
    if (weightAnchor?.index !== index) weightAnchor = { index, weights: state.w.slice() };
    state.w = M.adjust(weightAnchor.weights, index, value);
    // An explicit 100% preset starts a new mix. A slider touching its end can reverse.
    if (isolate) weightAnchor = null;
    if (value === 300) state.scenario = M.CASES[index];
    state.track = "weighted";
    update();
  }
  function scales() {
    for (const [i, c] of M.CASES.entries()) {
      const zone = make("div", undefined, "scale");
      const top = make("div", undefined, "row");
      const left = make("div", undefined, "left");
      const label = make("label", M.LABELS[i]);
      label.htmlFor = "w-" + c;
      const shown = make("output");
      shown.id = "share-" + c;
      shown.setAttribute("for", label.htmlFor);
      left.append(label, shown);
      const only = button("100%", () => chooseWeight(i, 300, true), "only");
      only.id = "only-" + c;
      only.setAttribute("aria-label", "Chỉ xem " + M.LABELS[i].toLowerCase());
      top.append(left, only);
      const range = make("input");
      range.type = "range";
      range.min = "0";
      range.max = "300";
      range.step = "1";
      range.id = label.htmlFor;
      range.setAttribute("aria-describedby", "mixHelp");
      range.addEventListener("input", () => chooseWeight(i, Number(range.value)));
      const note = make("p", undefined, "row");
      const name = make("span"),
        gain = make("strong");
      name.id = "name-" + c;
      gain.id = "gain-" + c;
      note.append(name, gain);
      zone.append(top, range, note);
      el("scales").append(zone);
    }
  }
  function reflectWeights() {
    M.CASES.forEach((c, i) => {
      const v = state.w[i];
      el("w-" + c).value = String(v);
      el("w-" + c).setAttribute("aria-valuetext", pct(v));
      txt("share-" + c, pct(v));
      pressed(el("only-" + c), v === 300);
      txt("name-" + c, profiles[state.name].scenarios[i][0]);
      metric("gain-" + c, view.summaries[i].mean);
    });
    txt(
      "mixNote",
      view.track === "worst"
        ? "Ở chế độ hai cực tiểu, cả ba tình huống đều được xét. Đổi tỷ trọng để chuyển sang phép tính trung bình."
        : "Số có dấu là chênh lệch trung bình từng tình huống. Tỷ trọng hiển thị đã làm tròn, tổng thực luôn là 100%.",
    );
  }

  function svgNode(tag, attrs) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
    return node;
  }
  function draw() {
    const chart = el("chart");
    const { active: a, ranked, track } = view;
    const lo = Math.min(0, a.min),
      hi = Math.max(0, a.max);
    const cy = (x) => (hi === lo ? 94 : 8 + (172 * (hi - x)) / (hi - lo));
    const zero = cy(0);
    const marks = [];
    for (const y of [8, 51, 94, 137, 180]) {
      marks.push(svgNode("line", { x1: 0, x2: 1000, y1: y, y2: y, class: "guide" }));
    }
    marks.push(svgNode("line", { x1: 0, x2: 1000, y1: zero, y2: zero, class: "zero" }));
    marker = svgNode("rect", { width: 10, y: 0, height: 188, class: "focusBand" });
    marks.push(marker);
    for (const [i, row] of ranked.entries()) {
      const value = row[track],
        target = cy(value);
      const height = Math.max(2, Math.abs(target - zero));
      const y = value === 0 ? zero - 1 : value > 0 ? zero - height : zero;
      const tone = M.outcome(value);
      const bar = svgNode("rect", {
        x: i * 10 + 1,
        width: 8,
        y,
        height,
        class: "bar " + (tone > 0 ? "good" : tone < 0 ? "bad" : ""),
      });
      const title = svgNode("title", {});
      title.textContent = "Hạt " + row.seed + " · " + signed(value);
      bar.append(title);
      marks.push(bar);
    }
    highlight = svgNode("rect", { y: 184, height: 4, width: 10, class: "choice" });
    marks.push(highlight);
    chart.setAttribute(
      "aria-label",
      "100 hạt xếp từ thấp đến cao. Nhỏ nhất " +
        signed(a.min) +
        ", trung vị " +
        signed(a.median) +
        ", lớn nhất " +
        signed(a.max) +
        ". " +
        a.wins +
        " thắng, " +
        a.ties +
        " hòa, " +
        a.losses +
        " thua.",
    );
    chart.replaceChildren(...marks);
    txt("min", "Thấp " + signed(a.min));
    txt("median", "Trung vị " + signed(a.median));
    txt("max", "Cao " + signed(a.max));
  }
  function inference() {
    const report = publication.report.studies[state.name];
    const show = view.primary;
    el("mode").className = show ? "" : "exploring";
    txt("mode", show ? "Phép so chính" : "Chỉ mô tả");
    el("restore").hidden = show;
    if (!show) {
      txt(
        "test",
        "Kết quả này nằm ngoài phép kiểm định chính. Điểm đã chấm và các hành động gốc vẫn giữ nguyên.",
      );
    } else if (report.holm_p === null) {
      txt("test", "Chênh lệch như nhau ở mọi hạt. Không tính khoảng tin cậy hoặc giá trị p.");
    } else {
      const ci = report.primary.ci95;
      let phrase = "Chưa đủ bằng chứng về khác biệt sau hiệu chỉnh ở mức 5%.";
      if (report.holm_p <= 0.05)
        phrase =
          report.primary.mean > 0
            ? "Điểm trung bình cao hơn tham chiếu trong mô phỏng ở mức 5%."
            : "Điểm trung bình thấp hơn tham chiếu trong mô phỏng ở mức 5%.";
      txt(
        "test",
        "Khoảng 95% riêng [" +
          signed(ci[0]) +
          " đến " +
          signed(ci[1]) +
          "]. Holm " +
          pvalue(report.holm_p) +
          ". " +
          phrase,
      );
    }
  }
  function describe() {
    const { active: a, weighted, worst, track } = view;
    const weightedMode = track === "weighted";
    pressed(el("weighted"), weightedMode);
    pressed(el("worst"), !weightedMode);
    txt("gainTitle", weightedMode ? "Chênh lệch trung bình" : "Hiệu hai cực tiểu");
    metric("gain", a.mean);
    txt(
      "unit",
      publication.report.studies[state.name].unit +
        (state.name === "refill" ? " · Hiệu dương nghĩa là tiết kiệm chi phí." : ""),
    );
    for (const k of ["wins", "ties", "losses"]) txt(k, a[k]);
    txt(
      "rule",
      weightedMode
        ? "Lấy điểm phương án mới trừ điểm đối chứng trong từng tình huống, rồi tính theo tỷ trọng."
        : "Từng hạt lấy điểm thấp nhất của phương án mới trừ điểm thấp nhất của đối chứng. Biểu đồ dùng cả ba tình huống.",
    );
    const smallest = view.summaries.map((v) => v.mean);
    const low = Math.min(...smallest),
      i = smallest.indexOf(low);
    const sentence =
      M.outcome(low) < 0
        ? "Phương án mới thua trung bình nhiều nhất ở tình huống " +
          M.LABELS[i].toLowerCase() +
          " (" +
          signed(low) +
          ")."
        : M.outcome(low) === 0
          ? "Có ít nhất một tình huống hòa về điểm trung bình."
          : "Phương án mới có điểm trung bình cao hơn trong cả ba tình huống.";
    const comment = weightedMode
      ? "Hiệu hai cực tiểu trung bình là " + signed(worst.mean) + "."
      : "Hiệu trung bình theo tỷ trọng đang chọn là " + signed(weighted.mean) + ".";
    txt("insight", sentence + " " + comment + " Phân vị 10% của dãy đang xem là " + signed(a.p10) + ".");
    inference();
  }
  function makeTable(id, headers, rows) {
    const head = make("thead"),
      tr = make("tr"),
      body = make("tbody");
    for (const title of headers) {
      const th = make("th", title);
      th.scope = "col";
      tr.append(th);
    }
    head.append(tr);
    for (const obj of rows) {
      const row = make("tr", undefined, obj.cls || "");
      const header = make("th");
      header.scope = "row";
      header.append(obj.label);
      row.append(header);
      for (const [index, x] of obj.values.entries()) {
        const differential = id === "matrix" || (id === "single" && index === 2);
        const cell = make("td", differential ? signed(x) : fmt(x), differential ? color(x) : "");
        cell.setAttribute("data-label", headers[index + 1]);
        row.append(cell);
      }
      body.append(row);
    }
    el(id).replaceChildren(head, body);
  }
  function matrix() {
    const rows = [];
    const { name, method, w } = state;
    for (const key of M.ROSTER[name].slice(1)) {
      const label = button(
        profiles[name].methods[key][0] + (key === "reference" ? " · chính" : ""),
        () => {
          selectMethod(key);
          el("rival").focus({ preventScroll: true });
          el("protocol").scrollIntoView();
        },
        "textButton",
      );
      pressed(label, key === method);
      const comparison = key === method ? view : M.compare(publication.data, name, key, w);
      rows.push({
        label,
        cls: key === method ? "activeRow" : "",
        values: [
          ...comparison.summaries.map((x) => x.mean),
          comparison.weighted.mean,
          comparison.worst.mean,
        ],
      });
    }
    txt(
      "overviewText",
      "100 hạt · " +
        M.SIZES[name][1] +
        ". Cột theo tỷ trọng dùng " +
        w.map(pct).join(" / ") +
        " theo thứ tự ba tình huống.",
    );
    makeTable("matrix", ["Đối chứng", ...M.LABELS, "Theo tỷ trọng", "Hai cực tiểu"], rows);
  }
  function rerun() {
    const { name, seed, scenario } = state;
    const p = profiles[name],
      which = M.CASES.indexOf(scenario);
    el("case").value = scenario;
    txt("caseText", p.scenarios[which][1]);
    txt("actionText", p.action);
    txt("command", M.command(name, seed, scenario));
    txt(
      "output",
      "Thư mục đầu ra chứa records/" + seed + "/" + scenario + "/record.json.gz và manifest.json.",
    );
    txt("digest", publication.data[name].get(seed)[scenario].digest);
  }
  function effects() {
    const { name, method, scenario } = state;
    const j = M.CASES.indexOf(scenario);
    const one = publication.report.studies[name].scenarios[scenario];
    const indicators = one.indicators;
    const served = indicators?.candidate.mean,
      other = indicators?.[method].mean;
    const p = profiles[name];
    el("effectCase").value = scenario;
    txt("effectContext", p.scenarios[j][1]);
    const points = [one.means.candidate, one.means[method]];
    txt(
      "effectCount",
      "So với " +
        p.methods[method][0].toLowerCase() +
        ", phương án mới thua ở " +
        view.summaries[j].losses +
        " trong 100 hạt.",
    );
    let extra = "";
    if (name === "reserves" && Number.isFinite(served?.over_count) && Number.isFinite(other?.over_count)) {
      extra =
        "Khi chốt, cả hai phương án có 0 lỗi ràng buộc. Sau biến động, số hạt vượt vốn tổng lần lượt là " +
        Math.round(100 * served.over_count) +
        " và " +
        Math.round(100 * other.over_count) +
        " trên 100. ";
    }
    if (name === "refill") {
      const change = points[0] - points[1];
      extra =
        M.outcome(change) === 0
          ? "Hai mức chi phí trung bình bằng nhau trong dung sai. "
          : "Phương án mới " +
            (change > 0 ? "tiết kiệm " : "tốn thêm ") +
            fmt(Math.abs(change)) +
            " nghìn đồng mỗi kỳ so với đối chứng. ";
    }
    txt("effectNote", extra + notes[name]);
    const rows = outcomes[name]
      .filter(([k]) => Number.isFinite(served?.[k]) && Number.isFinite(other?.[k]))
      .map(([k, label, mult = 1]) => ({ label, values: [served[k] * mult, other[k] * mult] }));
    const hasMetrics = rows.length > 0;
    if (name === "refill") rows.push({ label: "Tổng chi phí (nghìn đồng)", values: points.map((x) => -x) });
    if (indicators)
      rows.push({
        label: name === "refill" ? "Hạt có chi phí dương / 100" : "Số hạt điểm âm / 100",
        values: [indicators.candidate.negative_scores, indicators[method].negative_scores],
      });
    rows.push({ label: "Điểm trung bình", values: points, cls: "total" });
    makeTable("operations", ["Chỉ tiêu", "Phương án mới", "Đối chứng"], rows);
    txt(
      "effectFoot",
      "Điểm tính theo " +
        M.SIZES[name][1] +
        ". " +
        (hasMetrics
          ? "Các chỉ báo vận hành lấy từ báo cáo tổng hợp, không suy ra từ chênh lệch điểm."
          : "Báo cáo chưa cung cấp chỉ báo vận hành cho cặp so sánh này."),
    );
  }
  function select(index) {
    if (!view || !Number.isInteger(index) || !view.ranked[index]) return;
    selected = index;
    const r = view.ranked[index];
    state.seed = r.seed;
    const rank = index + 1;
    el("rank").value = String(rank);
    el("rank").setAttribute(
      "aria-valuetext",
      rank + " trên 100, hạt " + r.seed + ", " + signed(r[view.track]),
    );
    marker.setAttribute("x", String(index * 10));
    highlight.setAttribute("x", String(index * 10));
    txt("focusLink", "Hạt " + r.seed + " · " + signed(r[view.track]) + " ↓");
    txt("detailTitle", "Hạt " + r.seed);
    txt("position", rank + " / 100");
    txt(
      "detailUnit",
      "Phương án mới và " +
        profiles[state.name].methods[state.method][0].toLowerCase() +
        " · " +
        M.SIZES[state.name][1],
    );
    el("prev").disabled = rank === 1;
    el("next").disabled = rank === 100;
    el("nextLoss").disabled = view.active.losses === 0 || (view.active.losses === 1 && rank === 1);
    el("seed").value = r.seed;
    el("seedError").hidden = true;
    el("seed").removeAttribute("aria-invalid");
    const rows = M.LABELS.map((label, i) => ({ label, values: [r.a[i], r.b[i], r.changes[i]] }));
    rows.push({ label: "Theo tỷ trọng", values: [...r.totals, r.weighted], cls: "total" });
    rows.push({ label: "Cực tiểu", values: [...r.minimum, r.worst] });
    makeTable("single", ["Tình huống", "Phương án mới", "Đối chứng", "Chênh lệch"], rows);
    metric("worstValue", r.worst);
    metric("leastValue", r.minChange);
    const names = (xs) =>
      M.LABELS.filter((_, i) => xs[i] === Math.min(...xs))
        .map((v) => v.toLowerCase())
        .join(", ");
    txt(
      "lesson",
      "Điểm thấp nhất của phương án mới ở " +
        names(r.a) +
        ", của đối chứng ở " +
        names(r.b) +
        ". Nếu buộc hai bên ở cùng một tình huống, hiệu thấp nhất nằm ở " +
        names(r.changes) +
        ".",
    );
    rerun();
  }
  function update() {
    const { name, method, w, track, seed } = state;
    view = M.compare(publication.data, name, method, w, track);
    describe();
    reflectWeights();
    draw();
    matrix();
    effects();
    const index = view.ranked.findIndex((r) => r.seed === seed);
    select(Math.max(0, index));
    if (seed && index < 0)
      toast("Không tìm thấy hạt trong nghiên cứu này. Đang chọn hạt có chênh lệch thấp nhất.");
    const time = publication.report.studies[name].timing;
    txt(
      "timing",
      "Tổng thời gian tạo 300 bản ghi của " +
        profiles[name].code +
        " là " +
        fmt(time.solve_s) +
        " giây, kiểm lại " +
        fmt(time.audit_s) +
        " giây. Bộ nhớ tiến trình cao nhất " +
        fmt(time.peak_mib) +
        " MiB.",
    );
  }
  function find(event) {
    event.preventDefault();
    if (!publication) return;
    const seed = el("seed").value.trim();
    const owner = M.STUDIES.find((name) => publication.data[name].has(seed));
    if (!owner) {
      el("seed").setAttribute("aria-invalid", "true");
      txt("seedError", "Không có mã hạt này trong năm nghiên cứu. Bảng vẫn giữ hạt " + state.seed + ".");
      el("seedError").hidden = false;
      return;
    }
    if (owner !== state.name) {
      setStudy(owner, seed);
      toast("Đã chuyển sang " + profiles[owner].code + " và khôi phục phép so chính.");
    } else select(view.ranked.findIndex((r) => r.seed === seed));
  }
  function download() {
    const blob = new Blob(["\uFEFF", M.selection(view)], { type: "text/csv;charset=utf-8" });
    const link = make("a");
    link.href = URL.createObjectURL(blob);
    link.download = profiles[state.name].code + "-" + state.method + "-" + state.w.join("-") + ".csv";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
  }
  function share() {
    const url = new URL(location.href);
    url.hash = "";
    url.search = new URLSearchParams({
      study: state.name,
      vs: state.method,
      track: state.track,
      w: state.w.join(","),
      seed: state.seed,
      scenario: state.scenario,
    }).toString();
    copy(url.href);
  }
  async function load() {
    el("retry").hidden = true;
    txt("loadTitle", "Đang đối chiếu hai tệp công bố…");
    txt("loadMessage", "Kiểm tra cặp điểm, đơn vị và thống kê trước khi vẽ biểu đồ.");
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 25000);
    const options = {
      signal: controller.signal,
      cache: "no-store",
      credentials: "omit",
      redirect: "error",
    };
    try {
      if (location.protocol === "file:")
        throw new Error(
          "Trình duyệt không tải CSV qua file://. Dùng GitHub Pages hoặc máy chủ HTTP cục bộ từ thư mục docs.",
        );
      const [csv, summary] = await Promise.all([
        fetch("./observations.csv", options),
        fetch("./summary.json", options),
      ]);
      if (!csv.ok || !summary.ok)
        throw new Error("Cần có cả observations.csv và summary.json trong cùng thư mục với trang này.");
      const [raw, report] = await Promise.all([csv.text(), summary.json()]);
      publication = await M.read(raw, report);
      update();
      txt(
        "checksum",
        "Đã đối chiếu 8.700 dòng điểm, 1.500 tình huống và 500 hạt với báo cáo. " +
          (publication.hashChecked
            ? "SHA-256 của bảng CSV khớp báo cáo."
            : "Chưa kiểm tra được SHA-256. Mở trang qua HTTPS hoặc localhost để kiểm tra mã băm."),
      );
      txt("tableHash", report.observations_sha256);
      el("pending").hidden = true;
      for (const k of ["workspace", "tools", "evidence"]) el(k).hidden = false;
    } catch (e) {
      publication = null;
      view = null;
      for (const k of ["workspace", "tools", "evidence"]) el(k).hidden = true;
      el("pending").hidden = false;
      txt("loadTitle", "Chưa có kết quả hợp lệ để hiển thị");
      let detail = e.message;
      if (e.name === "AbortError") detail = "Quá thời gian tải dữ liệu. Kiểm tra kết nối rồi thử lại.";
      if (e instanceof SyntaxError)
        detail = "Không đọc được báo cáo JSON. Hãy kiểm tra hai tệp cùng phiên bản.";
      if (e instanceof TypeError)
        detail = "Không tải hoặc đọc được dữ liệu công bố. Kiểm tra kết nối và hai tệp của trang.";
      txt("loadMessage", detail + " Bạn vẫn có thể đọc giao thức của từng nghiên cứu.");
      el("retry").hidden = false;
    } finally {
      clearTimeout(timeout);
    }
  }

  for (const name of M.STUDIES) {
    const p = profiles[name],
      b = button(undefined, () => setStudy(name));
    b.append(make("span", p.code), p.name);
    studyButtons.set(name, b);
    el("switch").append(b);
    el("studySelect").append(option(name, p.code + " · " + p.name));
  }
  M.CASES.forEach((c, i) => {
    for (const id of ["case", "effectCase"]) el(id).append(option(c, M.LABELS[i]));
  });
  on("studySelect", "change", () => setStudy(el("studySelect").value));
  on("rival", "change", () => selectMethod(el("rival").value));
  on("retry", "click", load);
  on("reset", "click", () => {
    weightAnchor = null;
    state.w = M.even();
    state.track = "weighted";
    update();
  });
  on("restore", "click", () => {
    setStudy(state.name, state.seed);
    el("weighted").focus();
  });
  for (const track of ["weighted", "worst"])
    on(track, "click", () => {
      if (track !== state.track) weightAnchor = null;
      state.track = track;
      update();
    });
  on("rank", "input", () => select(Number(el("rank").value) - 1));
  on("chart", "click", (e) => {
    const { left, width } = el("chart").getBoundingClientRect();
    select(Math.max(0, Math.min(99, Math.floor((100 * (e.clientX - left)) / width))));
  });
  on("finder", "submit", find);
  on("prev", "click", () => select(selected - 1));
  on("next", "click", () => select(selected + 1));
  on("lowest", "click", () => select(0));
  on("nextLoss", "click", () => select(selected + 1 < view.active.losses ? selected + 1 : 0));
  on("middle", "click", () => select(49));
  on("best", "click", () => select(99));
  for (const id of ["case", "effectCase"])
    on(id, "change", () => {
      if (el(id).value !== state.scenario) weightAnchor = null;
      state.scenario = el(id).value;
      rerun();
      effects();
    });
  on("copy", "click", () => copy(el("command").textContent));
  on("export", "click", download);
  on("share", "click", share);
  protocol();
  scales();
  load();
})();

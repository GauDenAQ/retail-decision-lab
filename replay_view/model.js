"use strict";
// FINAL.md uses an inclusive tie band in the original score unit.
function scoreSign(x) {
  if (!Number.isFinite(x)) throw new TypeError("Expected a finite score difference");
  return Math.abs(x) <= 1e-8 ? 0 : Math.sign(x);
}
const plans = {
  P07: {
    label: "Đổi người phụ trách", unit: "ca", ref: "Tham lam", count: "lần đổi người",
    question: "Giảm phí đổi người có làm đảo kết quả?",
    detail: "Mỗi ca có 1.800 việc và 120 người. Giữ nguyên lịch, chỉ đổi phí khi giao việc cho người khác.",
    price: "Phí cho một lần đổi người", max: 36000, default: 18000,
    parts: ["Giá trị phục vụ", "Phí đổi người"],
    signals: ["Hồ sơ đã phục vụ", "Đã phục vụ trễ", "Còn chờ cuối ca"],
    note: "Số hồ sơ trễ của mô hình gồm cả những hồ sơ còn chờ. Đọc riêng hai nhóm để thấy đánh đổi. Đây là năm ca chuẩn của sổ gốc, tách khỏi thử nghiệm 1.024 ca thiếu người."
  },
  P01: {
    label: "Chi phí liên hệ", unit: "kỳ", ref: "Tham lam", count: "lượt liên hệ",
    question: "Mỗi liên hệ có thể tốn thêm bao nhiêu?",
    detail: "Mỗi kỳ có 10.000 khách trong 30 ngày. Tính thêm chi phí cơ hội cho mọi liên hệ ở cả hai lịch. Ngân sách cam kết giữ nguyên.",
    price: "Chi phí cơ hội thêm mỗi lượt", max: 6000, default: 0,
    parts: ["Lợi ích gộp", "Phí liên hệ", "Quà kỳ vọng", "Chuyển dịch", "Tổn thất", "Chi phí thêm"],
    signals: ["Lượt có xác suất mua giảm", "Lượt có giá trị ròng âm ban đầu"],
    note: "Các nhóm có thể trùng và lịch có thể chọn những người khác nhau. Chi phí cơ hội là giả định hậu kiểm. Muốn tính thêm khoản phải chi bằng tiền trong hạn mức thì cần lập và kiểm lại lịch. Mẫu này tách khỏi thử tải 10 triệu hồ sơ."
  },
  P13: {
    label: "Thiếu tiền tại ATM", unit: "kỳ", ref: "Có dự phòng", count: "bó thiếu khi rút",
    question: "Chấp nhận thiếu tiền để giảm chi phí tồn?",
    detail: "Mỗi kỳ có 180 máy trong 14 ngày. Đổi chi phí khi không đủ tiền phục vụ. Có thể bỏ riêng phần phạt tồn cuối kỳ để đối chiếu.",
    price: "Chi phí mỗi bó thiếu khi rút", max: 24000, default: 12000,
    parts: ["Tiền giữ tồn", "Vận chuyển", "Phạt tồn cuối kỳ", "Thiếu khi rút"],
    signals: ["Bó khách rút được", "Máy phục vụ dưới 90%", "Bó hụt mục tiêu cuối kỳ"],
    note: "Điểm bằng số đối của chi phí. Một bó tương ứng 5 triệu đồng mô phỏng. Lịch dự phòng tăng mức tồn mục tiêu tối đa hai bó mỗi lần tiếp quỹ. Đây là sổ gốc, tách khỏi nghiên cứu cho phép đổi lịch giữa kỳ."
  }
};
function replay(rows, project, ref, fee, terminal) {
  const plan = plans[project];
  if (!plan || !rows.length || !["base", "reference"].includes(ref)
      || !Number.isInteger(fee) || fee < 0 || fee > plan.max || typeof terminal !== "boolean") {
    throw new RangeError("Kiểm lại lựa chọn");
  }
  const mean = values => values.reduce((a, b) => a+b, 0) / values.length;
  function sample(method) {
    const read = key => mean(rows.map(r => r[method][key]));
    const units = read("units");
    const terms = key => rows[0][method][key].map((_, i) => mean(rows.map(r => r[method][key][i])));
    const items = terms("parts");
    if (project === "P13" && !terminal) items[2] = 0;
    items.push(-fee*units/1000);
    const total = items.reduce((a,b) => a+b, 0);
    return {items, units, signals: terms("signals"), total, original:read("original")};
  }
  const a=sample("choice"), b=sample(ref);
  const delta = a.items.map((n, i) => n - b.items[i]);
  const fixed = delta.slice(0,-1).reduce((s,v) => s+v, 0);
  const slope = b.units - a.units;
  const difference = fixed + slope*fee/1000;
  const equal = Math.abs(slope) < 1e-9 ? null : -fixed*1000/slope;
  return {a, b, delta, fixed, difference, slope, equal, original: a.original - b.original};
}
function exportRows(rows, project, ref, fee, terminal, notice) {
  const table=[["project","seed","method","charge_vnd","terminal_vnd","units",
    ...plans[project].parts.map((_,i) => "term_"+(i+1)+"_k"),
    "score_k","original_k","solve_minus_comparator_k","notice"]];
  for (const r of rows) {
    const q = replay([r], project, ref, fee, terminal);
    for (const [name, data] of [["solve",q.a],[ref==="base"?"baseline":project==="P13"?"buffered":"greedy",q.b]]) {
      table.push([project,r.seed,name,fee,project==="P13" && terminal?12000:0,data.units,
        ...data.items,data.total,data.original,q.difference,notice]);
    }
  }
  return "\uFEFF"+table.map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(",")).join("\r\n")+"\r\n";
}
if (typeof module!=="undefined") module.exports = {plans,replay,exportRows,scoreSign};

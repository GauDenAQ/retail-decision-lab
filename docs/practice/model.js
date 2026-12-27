"use strict";

// Decimal and fraction answers are exact. Reject incomplete numbers and scientific notation.
const Practice = (() => {
  function rational(raw) {
    if (typeof raw !== "string" || raw.length > 64) return null;
    const s = raw.trim().replace(/^−/, "-");
    const fraction = /^([+-]?\d+)\s*\/\s*(\d+)$/.exec(s);
    if (fraction) return BigInt(fraction[2]) > 0n ? [BigInt(fraction[1]), BigInt(fraction[2])] : null;
    const dec = /^([+-]?)(\d+)(?:[.,](\d+))?$/.exec(s);
    if (!dec) return null;
    return [BigInt(dec[2] + (dec[3] || "")) * (dec[1] === "-" ? -1n : 1n),
            10n ** BigInt((dec[3] || "").length)];
  }
  function same(a,b) {
    const x = rational(a), y = rational(b);
    return !!x && !!y && x[0]*y[1] === y[0]*x[1];
  }
  function fresh(problem) {
    return {phase:"choose", responses:problem.fields.map(() => ""), note:"", learning:""};
  }
  function advance(problem, attempt) {
    if (attempt.phase === "finished") return {};
    if (!attempt.note.trim()) return {invalid:"note", message:"Hãy ghi một quyết định hoặc quy tắc xử lý."};
    const locked = problem.reveal && attempt.phase === "choose";
    const end = locked ? problem.lock : problem.fields.length;
    for (let i=0; i<end; i++) {
      if (!rational(attempt.responses[i])) return {invalid:"q"+i,
        message:"Kiểm tra ô “"+problem.fields[i].label+"”. Nhập số hoặc phân số có mẫu dương."};
    }
    Object.defineProperty(attempt, "note", {writable:false, configurable:false});
    Object.defineProperty(attempt, "responses", {writable:false, configurable:false});
    for (let i=0; i<end; i++) {
      Object.defineProperty(attempt.responses, i, {writable:false, configurable:false});
    }
    Object.seal(attempt.responses);
    attempt.phase = locked ? "unlocked" : "finished";
    return {phase:attempt.phase};
  }
  function score(problem, attempt) {
    if (attempt.phase !== "finished") return null;
    return problem.fields.map((f,i)=>same(attempt.responses[i],f.answer));
  }
  function printable(code, problem, attempt, notice) {
    const marks = score(problem, attempt);
    if (!marks) throw new Error("Bài chưa chốt");
    return [notice, "Retail Decision Lab | Tự học " + code, problem.title, "",
      "Lựa chọn đã ghi trước khi xem đáp án", attempt.note, "",
      "Đúng "+marks.filter(Boolean).length+"/"+marks.length+" phép tính",
      ...problem.fields.map((f,i)=>(marks[i] ? "Đúng" : "Lệch")+" · "+f.label+" ("+f.unit+") · đã nhập "+
         attempt.responses[i]+" · đáp án "+f.answer),
      "", "Ghi chú sau khi đối chiếu", attempt.learning.trim() || "Chưa ghi",
      "", "Chỉ tự kiểm các giá trị số. Lập luận chưa có người chấm.",
      "https://github.com/GauDenAQ/retail-decision-lab/tree/main/training/defense"].join("\n");
  }
  return {rational,same,fresh,advance,score,printable};
})();
if (typeof module !== "undefined") module.exports = Practice;

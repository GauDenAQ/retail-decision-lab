"""Regenerate a small synthetic matrix, validate it in Python and pass it to Node in memory."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

from scheduling_app import run
from scheduling_app.rules import DISCLAIMER, SCENARIOS, config, encode
from .build import project


def main():
    import psutil

    print(DISCLAIMER, flush=True)
    process = psutil.Process()
    if hasattr(process, "cpu_affinity"):
        process.cpu_affinity([process.cpu_affinity()[-1]])
    node = shutil.which("node")
    if not node:
        raise SystemExit("Cần Node.js để đối chiếu với trình duyệt.")
    requests = [
        config(13610 + i, "smoke", name, None, 100, i % 2)
        for i, name in enumerate(SCENARIOS)
    ] + [
        config(13699, "smoke", "combined", 0, 0, 0),
        config(13698, "smoke", "absence", 1, 1, 1),
        config(13697, "smoke", "exchange", 99, 100, 0),
        config(13696, "small", "contraction", 76, 89, 2),
    ]
    check = """
      require('./model.js');
      const {view, recipe} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
      const ctx = ScheduleModel.inspect(view, recipe);
      const d = ctx.s.decision;
      for (const k of ScheduleModel.methods) {
        if (!ScheduleModel.constraints(ctx, k, recipe).ok) throw Error('quota');
        for (const i of ctx.clients) {
          const offer = ctx.books[k].map[i]?.[0] ?? null;
          const x = ScheduleModel.swap(ctx, k, i, offer);
          if (!x.current || x.delta !== 0 || !x.ok) throw Error('choice');
        }
      }
      console.log(ctx.s.recipe.scenario, ctx.s.recipe.seed, d.score, d.gap, ctx.s.exit_code);
    """
    print("Kịch bản | Hạt | Điểm | Cách cận | Mã hồ sơ", flush=True)
    for recipe in requests:
        view = project(run(**recipe))
        subprocess.run([node, "-e", check], check=True, cwd=Path(__file__).resolve().parent,
                       input=encode(dict(view=view, recipe=recipe)), timeout=20)
    print("Đã kiểm toàn bộ", len(requests), "hồ sơ qua hai ngôn ngữ.")


if __name__ == "__main__":
    main()

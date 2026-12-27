# Reproducing and challenging a result

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

This is an independent synthetic benchmark. Never attach personal, bank or production data, credentials, machine paths or private logs to a public issue. Reproduce the behavior with the generator and a development seed. English and Vietnamese are both welcome.

## Show the smallest example

1. Set up Python 3.10 as described in the [README](README.md). Record the commit and the output of `python lab.py doctor` with private paths removed.
2. Try `python studio.py run queueing --seed 42 --scenario shift`. Include the command, observed output, expected behavior and why the difference matters. For a browser issue add the viewport and control values.
3. Identify the stage at which the behavior changes. A plan can meet every constraint yet underperform its baseline. A large gain may disappear when a stronger comparator receives the same information.

## Proposing a policy change

- Preserve historical experiments. Keep new candidate code and development examples separate from the frozen files in [the study contract](studies/CONTRACT.md).
- Describe what each method knows at decision time. Specify units, horizon, constraints, a primary comparator, a realistic alternative and a case in which the policy should lose.
- Add a small exact example where feasible. Test that a corrupted decision fails validation. Independently recompute the objective and check outcomes after execution.
- Use paired inputs. Report all seeds including timeouts, infeasibility and ties. Published confirmation seeds are suitable for regression checks. A new confirmation claim requires a new prospective protocol and fresh seeds.

## Checks before requesting review

```sh
python -m pytest -q tests projects research studies quality pilots training tools/offline
python -m workbench.publication verify
python -m quality.paired.verify --folder evidence
python tools/check_public.py
```

For the full list see [the Windows and Linux jobs](.github/workflows/validation.yml). For interface changes include a narrow-screen check, keyboard navigation and a download matched against source data. Document what remains unverified.

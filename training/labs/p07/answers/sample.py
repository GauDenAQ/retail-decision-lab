"""Exact reference solution by branch and bound over feasible ten-minute slots."""


def solve(case: dict) -> dict:
    choices = []
    for job in case["jobs"]:
        options = []
        for person in case["staff"]:
            j = person["id"]
            if job["skill"] not in person["skills"]:
                continue
            gain = job["value"]
            if job["previous"] is not None and job["previous"] != j:
                gain -= job["switch"]
            for left, right in person["windows"]:
                begin = max(left, job["release"])
                last = min(right, job["due"]) - job["minutes"]
                for start in range(begin, last + 1, 10):
                    offset = 9 * j + start // 10
                    bits = ((1 << (job["minutes"] // 10)) - 1) << offset
                    options.append((gain, j, start, bits))
        options.sort(key=lambda o: (-o[0], o[2], o[1]))
        choices.append((job["id"], options))
    choices.sort(key=lambda item: (len(item[1]), item[0]))
    best, selected, current = -1, [], []

    def visit(k: int, occupied: int, value: int):
        nonlocal best, selected
        if k == len(choices):
            if value > best:
                best, selected = value, current.copy()
            return
        bound = value
        for _, options in choices[k:]:
            # Ignore future conflicts between different unassigned jobs.
            bound += next((v for v, _, _, bits in options if not bits & occupied), 0)
        if bound <= best:
            return
        i, options = choices[k]
        for gain, j, start, bits in options:
            if not (bits & occupied):
                current.append(dict(id=i, staff=j, start=start))
                visit(k + 1, occupied | bits, value + gain)
                current.pop()
        visit(k + 1, occupied, value)

    visit(0, 0, 0)
    ids = {row["id"] for row in selected}
    return dict(case_id=case["case_id"], rows=sorted(selected, key=lambda r: (r["staff"], r["start"])),
                queue=[job["id"] for job in case["jobs"] if job["id"] not in ids])

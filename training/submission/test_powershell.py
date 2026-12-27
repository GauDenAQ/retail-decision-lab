"""Check the documented P01 JSON pipeline without executing Markdown or a learner submission."""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import subprocess
import sys

from . import course

ROOT = course.HERE.parents[1]

# Fixed commands only. Changes to either guide need a deliberate review.
NEW = """$prior = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $job = & $py -B -X utf8 -m training.submission new $work | ConvertFrom-Json -ErrorAction Stop
    if ($LASTEXITCODE -ne 0) { throw "Chưa tạo được bài mới" }
    if (!(Test-Path -LiteralPath $job.edit) -or !(Test-Path -LiteralPath $job.tests)) {
        throw "Không tìm thấy hai tệp của bài vừa tạo"
    }
} finally {
    [Console]::OutputEncoding = $prior
}"""
GRADE = """$prior = [Console]::OutputEncoding
try {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $r = & $py -B -X utf8 -m training.submission grade $work --id $job.id --own-code --out $proof | ConvertFrom-Json -ErrorAction Stop
    $code = $LASTEXITCODE
    if ($code -notin 0,1) { throw "Chưa tạo được biên nhận" }
    if ($r.graded -ne $job.edit -or !(Test-Path -LiteralPath $r.packet -PathType Container)) {
        throw "Kiểm lại bài đã chấm và thư mục biên nhận"
    }
} finally {
    [Console]::OutputEncoding = $prior
}"""


def test_guide_uses_the_same_utf8_pipeline():
    for guide in (course.HERE, course.HERE.parent):
        text = (guide / "README.md").read_text(encoding="utf-8")
        assert text.count(NEW) == text.count(GRADE) == 1
        assert text.index(NEW) < text.index(GRADE)


def test_cli_json_preserves_vietnamese_paths(tmp_path):
    # Check the producer on every OS, then the actual legacy shell on Windows.
    work = tmp_path / "Bài tự làm" / "P01"
    data = subprocess.check_output(
        [sys.executable, "-B", "-X", "utf8", "-m", "training.submission", "new", str(work)],
        cwd=ROOT, timeout=20,
    )
    job = json.loads(data.decode("utf-8"))
    assert Path(job["edit"]) == work.resolve() / "student.py"
    assert Path(job["tests"]) == work.resolve() / "tests.json"
    assert job["notice"] == course.NOTICE
    if os.name == "nt":
        _windows_pipelines(tmp_path)


def _windows_pipelines(tmp_path):
    # A separate hidden console confines code-page changes to the test process.
    # The only code passed to grade is a deliberately incorrect fixture here.
    script = r"""
$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSVersion.Major -ne 5) { throw "Expected Windows PowerShell" }
$py = $env:RDL_TEST_PYTHON
$original = [Console]::OutputEncoding
try {
    foreach ($page in 437,850,1252,65001) {
        [Console]::OutputEncoding = [Text.Encoding]::GetEncoding($page)
        $work = Join-Path $env:RDL_TEST_ROOT "Bài tự làm $page/P01"
        $proof = Join-Path $env:RDL_TEST_ROOT "Hồ sơ nộp $page/P01"
""" + NEW + r"""
        if ([Console]::OutputEncoding.CodePage -ne $page) { throw "new did not restore encoding" }
        $utf8 = [Text.UTF8Encoding]::new($false)
        $src = 'def assign(values, capacities): return [-1] * len(values)'
        $extra = '[{"values":[[101,100],[95,1]],"capacities":[1,1],"expected":195}]'
        [IO.File]::WriteAllText($job.edit, $src, $utf8)
        [IO.File]::WriteAllText($job.tests, $extra, $utf8)
""" + GRADE + r"""
        if ([Console]::OutputEncoding.CodePage -ne $page) { throw "grade did not restore encoding" }
        if ($code -ne 1 -or $r.complete -ne $false) { throw "Wrong score" }
        if ($job.edit -ne (Join-Path $work "student.py") -or $r.packet -ne $proof) { throw "Wrong path" }
        $null = & $py -B -X utf8 -m training.submission check $proof --id $job.id --seal $r.seal --source $work
        if ($LASTEXITCODE -ne 1) { throw "Receipt mismatch" }
        # Attempting to recreate the same folder must fail and restore the encoding.
        $failed = $false
        try {
""" + NEW + r"""
        } catch {
            $failed = $true
        }
        if (!$failed -or [Console]::OutputEncoding.CodePage -ne $page) { throw "Error handling" }
        Write-Output "verified-$page"
    }
} finally {
    [Console]::OutputEncoding = $original
}
"""
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand",
         base64.b64encode(script.encode("utf-16-le")).decode("ascii")],
        cwd=ROOT, env=dict(os.environ, RDL_TEST_ROOT=str(tmp_path.resolve()),
                           RDL_TEST_PYTHON=sys.executable),
        capture_output=True, timeout=75, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    assert result.returncode == 0, result.stderr[-1600:]
    assert result.stdout.splitlines() == [b"verified-437", b"verified-850", b"verified-1252", b"verified-65001"]

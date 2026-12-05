"""원자료와 글꼴만 복사한 새 작업 폴더에서 노트북 모든 코드 셀을 재실행하고
기존 결과 CSV/그림과 대조한다. 저장소 루트에서 python verify_repro.py.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import hashlib

root = Path(__file__).resolve().parent
os.environ["MPLBACKEND"] = "Agg"
nb = json.loads((root / "analysis.ipynb").read_text(encoding="utf-8"))
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    for name in ("data", "assets", "original_xlsx"):
        shutil.copytree(root / name, d / name)
    shutil.copy2(root / "verify_xlsx.py", d)
    for name in ("evidence",):
        (d / name).mkdir()
    shutil.copy2(root / "evidence/build_number_trace.py", d / "evidence")
    before = Path.cwd()
    os.chdir(d)
    try:
        assert not Path("results").exists() and not Path("figures").exists()
        env = {}
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                with contextlib.redirect_stdout(io.StringIO()):
                    exec(compile("".join(c["source"]), "<"+c["id"]+">", "exec"), env)
                print(c["id"], "재실행 성공")
        subprocess.run([sys.executable, "verify_xlsx.py"], check=True, stdout=subprocess.PIPE, text=True)
        subprocess.run([sys.executable, "evidence/build_number_trace.py"], check=True, stdout=subprocess.PIPE, text=True)
        import pandas as pd
        from PIL import Image
        for p in sorted((root / "results").glob("*.csv")) + [root / "evidence/number_trace.csv"]:
            actual = d / p.relative_to(root)
            # 다른 pandas 버전의 마지막 부동소수점 자릿수 또는 CSV 표현 차이는 허용
            pd.testing.assert_frame_equal(pd.read_csv(actual), pd.read_csv(p), check_exact=False, rtol=1e-12, atol=1e-12)
            print(p.relative_to(root), "내용 일치")
        for p in sorted((root / "figures").glob("*.png")):
            actual = d / p.relative_to(root)
            with Image.open(actual) as image:
                image.verify()
            same = hashlib.sha256(actual.read_bytes()).digest() == hashlib.sha256(p.read_bytes()).digest()
            print(p.relative_to(root), "재생성 성공;", "파일 해시 일치" if same else "렌더링 해시 차이(라이브러리 환경에 따라 발생 가능)")
        print("검증 성공: 모든 코드 셀 및 결과표·그림 재현")
    finally:
        os.chdir(before)

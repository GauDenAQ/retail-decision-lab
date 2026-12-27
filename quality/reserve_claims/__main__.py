import argparse
import json
from .verify import verify

p = argparse.ArgumentParser(allow_abbrev=False)
p.add_argument("--check", action="store_true", required=True)
p.parse_args()
print(json.dumps(verify(), ensure_ascii=False))

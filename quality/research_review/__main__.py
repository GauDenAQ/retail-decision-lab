"""Print only aggregate development evidence, with no changes to saved runs."""

import json

from .common import NOTICE
from .limits import check as limits
from .option import check as option


def main():
    print(
        json.dumps(
            dict(notice=NOTICE, limits=limits(), menu=option()),
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

"""stdout only. Exit 1 on any missing, altered or inconsistent evidence."""
import sys
from .common import NOTICE
from .release import check, chart, encode, summary


def main(args):
    if args == ["check"]:
        return check()
    if args == ["summary"]:
        return summary()
    if len(args)==2 and args[0]=="chart":
        return chart(args[1])
    raise ValueError("check | summary | chart P02 | chart P03 | chart P13")


if __name__=="__main__":
    try:
        sys.stdout.buffer.write(encode(main(sys.argv[1:])))
    except (ValueError, TypeError, KeyError, ArithmeticError, OSError) as error:
        sys.stderr.buffer.write(encode(dict(notice=NOTICE,error=str(error))))
        sys.exit(1)

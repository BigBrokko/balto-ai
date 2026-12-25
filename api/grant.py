import sys

from core.db import grant_wish, init_db, load_wishes

USAGE = "usage: python grant.py              list Balto's wishes\n       python grant.py ID [note]    tell Balto he got it"


def main(args: list[str]) -> int:
    init_db()
    if not args:
        wishes = load_wishes()
        for w in wishes:
            print(f"[{w['id']}] {w['status']:<7} {w['wish_date']}  {w['capability']}: {w['wish']}")
        if not wishes:
            print("Balto has no wishes yet.")
        return 0
    if not args[0].isdigit():
        print(USAGE)
        return 1
    note = " ".join(args[1:]) or None
    if grant_wish(int(args[0]), note):
        print(f"Wish {args[0]} granted. Balto will notice it within a minute.")
        return 0
    print(f"No open wish with id {args[0]}.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

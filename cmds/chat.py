from .edit import edit_file
from read import newinp, SavePrinter
from random import choice, randint
import dir
import re

HELPS = [
    """
Ctrl+G again: Hints help
Ctrl+E: Edit persona list
Ctrl+P: Choose persona to switch to
Ctrl+T: Get suggested a random topic of conversation
Ctrl+U: Switch colour scheme for future messages
Ctrl+C: Exit
""", """
Ctrl+G again: Regular help

This is for you to chat with different 'personas' of yourself!
They could be anything, e.g. "happiness", "anger", or even just random names/colours you like.
The idea is you can role-play as different personas of yourself (some sample questions for thought are provided with Ctrl+T), but feel free to use this how you like.
"""]

NAME_RE = re.compile(r'^\s*(.+?)\s*(?:\(([^()]+)\)\s*)?$')
PERSONAS_FILE = '/personas.txt'
COLS = [166, 209, 220, 112, 37, 69, 63, 98, 169]
def main(pstxt, init=True):
    with open('data/convtopics.txt') as f:
        TOPICS = [o for i in f.readlines() if (o := i[:-1])]

    if not pstxt:
        edit_file((PERSONAS_FILE,), extra="Put all personas on new lines")
        items = dir.cat((PERSONAS_FILE,))
        if items is None:
            return
        pstxt = items.split('\n')

    personas, names, name_lookup = None, None, None
    def parsePersonas(txt):
        nonlocal personas, names, name_lookup
        personas = [t for i in txt if (t := i.strip())]
        if len(personas) == 0:
            print("\033[91mNo personas!\033[0m")
            return False

        names = [NAME_RE.match(it).group(1) for it in personas]
        name_lookup = {
            nam.lower(): idx for idx, it in enumerate(personas) for m in NAME_RE.finditer(it) for nam in m.groups() if nam is not None
        }
        return True
    if not parsePersonas(pstxt):
        return

    if init:
        print("\033[37mCtrl+G to list commands\033[0m")
    per = 0
    wp = SavePrinter()
    offs = randint(0, len(COLS)-1)

    def prompt():
        return f"\033[1;38;5;{COLS[(per+offs)%len(COLS)]}m{names[per]} > \033[0m"

    helpstatus = 0
    def handle(k, dat):
        nonlocal per, helpstatus, offs
        ohs = helpstatus
        helpstatus = 0
        if k == "\t":
            per = (per+1) % len(personas)
            dat['prompt'] = prompt()
            return 1
        if k == "stab":
            per -= 1
            if per < 0:
                per += len(personas)
            dat['prompt'] = prompt()
            return 1
        if len(k) != 2:
            return 0

        if k == "^U":
            offs = randint(0, len(COLS)-1)
            dat['prompt'] = prompt()
            return 1
        if k == "^E":
            edit_file((PERSONAS_FILE,), extra="Put all personas on new lines")
            items = dir.cat((PERSONAS_FILE,))
            if items is None:
                return -2
            pstxt = items.split('\n')
            if not parsePersonas(pstxt):
                return -2
            per = per % len(personas)
            dat['prompt'] = prompt()
            return 1
        if k == "^P":
            return 1

        out = None
        if k == "^G":
            out = HELPS[ohs][1:-1]
            helpstatus = (ohs+1)%len(HELPS)
        elif k == "^T":
            out = choice(TOPICS)

        if out is not None:
            wp('\033[36m'+out+'\033[0m\n\3'+wp.last.rpartition('\3')[-1])
            return 2
        return 0

    try:
        while True:
            inp = newinp(
                prompt(), wp, handle=handle
            )
            if inp is None:
                return
            wp(prompt()+inp)
            wp.release()
    except (KeyboardInterrupt, EOFError):
        wp()

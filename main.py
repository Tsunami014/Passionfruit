import os
import sys
from cmds import COMMANDS
from read import SavePrinter
import difflib
import dir
import re

if getattr(sys, "frozen", False):
    base = os.path.dirname(sys.executable)
else:
    base = os.path.dirname(os.path.abspath(__file__))
os.chdir(base)

os.system("")  # lets Windows terminals understand ANSI escape codes

PARSE_CMD_RE = re.compile(r'"((?:\\\\|\\"|[^"])+)"|([^ ]+)')
def parse_cmd(buf):
    return [it for m in PARSE_CMD_RE.finditer(buf) for it in m.groups() if it is not None]

def getSuggest(txt, end):
    suggest = ''
    fail = False
    if s := txt.lstrip():
        cmd, *args = parse_cmd(s)
        if cmd in COMMANDS:
            desc = COMMANDS[cmd][1].lstrip('-')[1:]
        else:
            desc = "Unknown command!"
            fail = True
        if end:
            if s[-1] == ' ' or len(args) > 0:
                if not fail:
                    argopts = COMMANDS[cmd][2]
                    if argopts is False:
                        if len(args) != 0:
                            desc = "Too many arguments!"
                            fail = True
                    elif argopts is not None:
                        if len(args) == 0 or s[-1] == ' ':
                            out = argopts(args+[''])
                        else:
                            out = argopts(args)
                        if out and out[0] == '\3':
                            desc = out
                            fail = True
                        elif args:
                            suggest = (out or '')[len(args[-1]):]
                        else:
                            suggest = out or ''
            else:
                for c in sorted(COMMANDS.keys()):
                    if c.startswith(cmd):
                        suggest = c[len(cmd):]
                        break
    else:
        desc = None
    return suggest, fail, desc

def extra(txt):
    suggest, fail, desc = getSuggest(txt.replace('\5', '', 1), txt[-1] == '\5')
    col = f"\033[{91 if fail else (95 if desc is not None else 37)}m"
    pth = dir.nicePth()
    return (
        f"\033[92m{pth}\033[0m {col}$\033[0m "
        +txt+'\3'+
        (f"\033[37m{suggest}\033[0m\n{' '*(3+len(pth))}{col}└─ "+desc if desc is not None else "\n")
    )

h = None
def handle(k, dat):
    global h
    if k == "\t":
        suggest, _, __ = getSuggest(dat['buf'], dat['pos'] == len(dat['buf']))
        if suggest:
            dat['buf'] += suggest
            dat['pos'] = len(dat['buf'])
        return 1
    if k == "up" and h:
        h -= 1
        dat['buf'] = history[h]
        dat['pos'] = len(dat['buf'])
        return 1
    if k == "down" and h < len(history):
        h += 1
        dat['buf'] = history[h] if h < len(history) else ""
        dat['pos'] = len(dat['buf'])
        return 1
    return 0

print("Run 'help' for a list of all posible commands")
history = []
while True:
    buf = ""
    pos = 0
    h = len(history)
    wp = SavePrinter()
    try:
        out = input(wp=wp, handle=handle, extra=extra)
    except KeyboardInterrupt:
        out = ""
    except EOFError:
        out = "exit"
    wp(wp.last.rpartition('\3')[0])

    out = out.strip()
    if not out:
        continue
    cmd, *args = parse_cmd(out)
    if cmd == "exit":
        break
    history.append(out)

    try:
        repeated = False
        if cmd == "repeat":
            if len(args) == 0:
                print("\033[91mNo command provided!\033[0m")
            elif args[0] not in COMMANDS:
                cmd = args[0] # To make it error below with that as the command
            else:
                fn = COMMANDS[args[0]][0]
                args = args[1:]
                if out := fn(args):
                    print(out)
                if fn.__code__.co_argcount > 1:
                    nfn = lambda a: fn(a, False)
                else:
                    nfn = fn
                while True:
                    if out := nfn(args):
                        print(out)

        if not repeated:
            if cmd in COMMANDS:
                if out := COMMANDS[cmd][0](args):
                    print(out)
            else:
                print("  Command not found:\033[1m",cmd, end="\033[0m\n")
                closest = difflib.get_close_matches(cmd, COMMANDS.keys(), n=1, cutoff=0.6)
                if closest:
                    print("  Did you mean:\033[1m", closest[0], end="\033[0m\n")
                else:
                    print("  Run 'help' for a list of all posible commands")
    except (KeyboardInterrupt, EOFError):
        pass

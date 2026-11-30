from read import WrapPrinter, wait, read_key
from .edit import edit_file
from string import ascii_letters, digits
import dir

from random import shuffle

GROUPS_FILE = '/groups.txt'
ITEMS_FILE = '/items.txt'
USABLE = list(ascii_letters+digits)
INSTRUCT_COL = "\033[95m"
GROUPS_COL = "\033[91m"
ITEMS_COL = "\033[94m"
def main(grps):
    groups = []
    items = None
    def editItems():
        nonlocal items
        edit_file((ITEMS_FILE,), extra="Put all items/people/objects to categorise on new lines")
        its = dir.cat((ITEMS_FILE,))
        if its is None:
            print("\033[91mNo items!\033[0m")
            raise KeyboardInterrupt
        items = [t for i in its.split('\n') if (t := i.strip())]
        if len(items) == 0:
            print("\033[91mNo items!\033[0m")
            raise KeyboardInterrupt
        itset = set(items)
        for i in range(len(groups)):
            groups[i][1] = [it for it in groups[i][1] if it in itset]
    editItems()

    def end(groups, items):
        nones = [i for i in items if all(i not in li for _, li in groups)]
        displgs = groups
        if nones:
            displgs = groups.copy()+[('No group', nones)]
        return '\n'.join(
            f" \033[1m{nam}\033[0m\n"+(
                '\n'.join(
                    f"  {'└' if idx == mx else '├'}─ "+i for idx, i in enumerate(conts)
                ) if (mx := len(conts)-1) >= 0 else "   \033[37m(No items)\033[0m"
            ) for nam, conts in displgs
        )

    groupIdx = lambda k: next((idx for idx, g in enumerate(groups) if g[0] == k), None)

    wp = WrapPrinter()
    itemsfullhelp = True
    def chooseItems(grp, origcur):
        nonlocal itemsfullhelp
        shuffle(items)
        sel = 0
        curs = set(origcur)
        while True:
            print(end='\033[2J\033[H')
            wp(
                f"Select items for '{grp}'{INSTRUCT_COL}{' (Ctrl+G: Show help)' if not itemsfullhelp else ''}\n"
                  +('  Tab/space: Toggle select  Ctrl+G: Hide help\n'
                  '  Enter: Save and exit  Ctrl+C: Exit without saving\n'
                  '\n' if itemsfullhelp else '')
                +'\033[0m'+'\n'.join([
                    ('\033[1m>\5' if idx == sel else ' ')+('\033[93m*\033[39m' if it in curs else ' ')+it+'\033[0m'
                    for idx, it in enumerate(items)
                ])
            )
            k = read_key()
            if k in ("^C", "^D"):
                return origcur
            elif k == '^G':
                itemsfullhelp = not itemsfullhelp
            elif k in ('down', 'right'):
                sel = min(len(items)-1, sel+1)
            elif k in ('up', 'left'):
                sel = max(0, sel-1)
            elif k in ('\t', ' '):
                if (curit := items[sel]) in curs:
                    curs.remove(curit)
                else:
                    curs.add(curit)
                sel = min(len(items)-1, sel+1)
            elif k in ('\n', '\r'):
                return tuple(sorted(curs))

    def groupDispl(groups):
        if not groups:
            return GROUPS_COL+"No groups"
        return "Groups:\n"+GROUPS_COL+\
            '\n'.join(' '+nam for nam, _ in groups)

    fullhelp = True
    try:
        print(end='\033[?1049h\033[2J\033[H', flush=True)
        cmd = ''
        while True:
            if cmd == '':
                print(end='\033[2J\033[H')
                wp((
                    f"> {cmd}\5{INSTRUCT_COL}"
                    "\n  Ctrl+C: preview/exit  Tab: edit items"
                    "\n  Ctrl+G: Hide help"
                    "\n  Or type a name to add/edit group"
                    "\n\033[0m"+groupDispl(groups)+'\033[0m'
                ) if fullhelp else (
                    f"> {cmd}\5{INSTRUCT_COL}\n  Ctrl+G: Show help"
                    "\n\033[0m"+groupDispl(groups)+'\033[0m'
                ))
                k = wait(wait_for=USABLE+['^G', '^C','^D', '\t'], special=True)
                if k == '\t':
                    editItems()
                elif k == '^G':
                    fullhelp = not fullhelp
                elif k in ('^C', '^D'):
                    wp('Ctrl+C again to quit, anything else to return\nPreview:\n'+end(groups, items))
                    k = read_key()
                    if k in ('^C', '^D'):
                        break
                else:
                    cmd += k
            else:
                conts = [n for n, _ in groups if n.startswith(cmd.lstrip('dr'))]
                if not conts:
                    wp(
                        f"> {cmd}\5"
                        f"\n{GROUPS_COL}No groups matching{INSTRUCT_COL}  "+(
                            "(Ctrl+G: Hide help)"
                            "\n  Enter: Create group"
                            "\n  Ctrl+C: Clear command"
                            if fullhelp else
                            "(Ctrl+G: Show help)"
                        )+"\033[0m"
                    )
                    k = wait(wait_for=list(USABLE)+['^G', '^C','^D', '\n','\r', 'bs'], special=True)
                    if k in ('\n', '\r'):
                        groups.append([cmd, []])
                        groups.sort(key=lambda x: x[0])
                        continue
                elif len(conts) == 1:
                    idx = groupIdx(conts[0])
                    if its := groups[idx][1]:
                        itstxt = f"{len(its)} items in group:\n"+ITEMS_COL+\
                            '\n'.join(' '+i for i in its)+'\033[0m'
                    else:
                        itstxt = "Empty group"
                    wp(
                        f"> {cmd}\5\033[90m"+groups[idx][0][len(cmd):]+INSTRUCT_COL+(
                            "\n  Enter: Edit contents"
                            "\n  Ctrl+R: Rename group  Ctrl+X: Remove group"
                            "\n  Ctrl+C: Clear command  Ctrl+G: Hide help"
                            if fullhelp else
                            "\n  Ctrl+G: Show help"
                        )+"\n\033[0m"+itstxt
                    )
                    k = wait(wait_for=list(USABLE)+['^G', '^C','^D', '\n','\r', '^R', '^X', 'bs'], special=True)
                    if k == '^R':
                        try:
                            nname = input(f"New group name for '{groups[idx][0]}' (Ctrl+C to cancel)\n> ", wp=wp)
                            groups[idx][0] = nname
                            groups.sort(key=lambda x: x[0])
                            cmd = nname
                        except (KeyboardInterrupt, EOFError):
                            pass
                        continue
                    if k == '^X':
                        groups.pop(idx)
                        cmd = ""
                        continue
                    if k in ('\n', '\r'):
                        nam, curits = groups[idx]
                        groups[idx] = [nam, chooseItems(nam, curits)]
                        continue
                else:
                    wp(
                        f"> {cmd}\5\n  {INSTRUCT_COL}Ctrl+C: Clear command\033[0m"
                        "\n"+groupDispl(groups)+'\033[0m'
                    )
                    k = wait(wait_for=list(USABLE)+['^G', '^C','^D', 'bs'], special=True)
                if k == 'bs':
                    cmd = cmd[:-1]
                elif k == '^G':
                    fullhelp = not fullhelp
                elif k in ('^C', '^D'):
                    cmd = ""
                else:
                    cmd += k
    finally:
        print(end='\033[?1049l', flush=True)
        if len(items) != 0:
            print(end(groups, items))

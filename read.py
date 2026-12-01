import builtins
import shutil
import math
import re

class _Getch:
    """Gets a single character from standard input.  Does not echo to the
screen."""
    def __init__(self):
        try:
            self.impl = _GetchWindows()
        except ImportError:
            self.impl = _GetchUnix()

    def __call__(self): return self.impl()

class _GetchUnix:
    def __init__(self):
        import sys
        import tty

    def __call__(self):
        import termios
        import sys
        import tty
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return ch

class _GetchWindows:
    def __init__(self):
        import msvcrt

    def __call__(self):
        import msvcrt
        return msvcrt.getch()


getch = _Getch()

def read_key():
    """Returns a single character, caret notation like '^C', or a name like 'up', 'bs'."""
    ch = getch()
    if isinstance(ch, bytes):  # Windows
        if ch in (b"\x00", b"\xe0"):
            return {
                b"H": "up", b"P": "down", b"K": "left", b"M": "right",
                b"s": "cleft", b"t": "cright", b"S": "del", b"\x0f": "stab"
            }.get(getch(), "")
        ch = ch.decode(errors="ignore")
        if ch == "\x08":
            return "bs"
        if ch == "\x7f":
            return "cbs"
    else:  # Unix / macOS
        if ch == "\x1b" and getch() == "[":
            seq = ""
            while not (seq[-1:].isalpha() or seq[-1:] == "~"):
                seq += getch()
            return {
                "A": "up", "B": "down", "C": "right", "D": "left",
                "1;5C": "cright", "1;5D": "cleft", "3~": "del", "Z": "stab"
            }.get(seq, "")
        if ch == "\x7f":
            return "bs"
        if ch == "\x08":
            return "cbs"

    if ch == "\x1f":
        return "^/" # Same as ^_
    # Map Ctrl+A (\x01) through Ctrl+_ (\x1f) to ^A..^Z, ^\, ^], ^^
    if len(ch) == 1 and 1 <= ord(ch) <= 30 and ch not in ("\t", "\r", "\n"):
        return f"^{chr(ord(ch) + 64)}"
    return ch

def wait(*prints, wait_for='\r\n', special=False):
    if prints:
        print(*prints, end="", flush=True)
    while True:
        k = read_key()
        if (special or len(k) == 1) and k in wait_for:
            return k
        elif k == "^C":
            print("^C")
            raise KeyboardInterrupt
        elif k == "^D":
            print("^D")
            raise EOFError

WP_Repl_Re = re.compile(r'\033\[[0-9;]+m')
class WrapPrinter:
    """Prints multiple lines of text and remembers how much they wrapped.
    \\5 inserts the cursor at that position.
    \\3 is not printed, and can be used for anything.
    This only works if this is the last thing being printed, there are no ansi in the text apart from colours, and there is no text on the same line as where this starts.
    This handles clearing old text, no need for you to do that manually
    """
    __slots__ = ['oldtxt']
    def __init__(self):
        self.oldtxt = ""

    @staticmethod
    def _getlndiff(txt, curidx, mxwid):
        lastnl = txt.rfind('\n', 0, curidx)
        col = (curidx-lastnl-1) % mxwid
        lndiff = -1
        for ln in txt[curidx-col:].replace('\5', '', 1).split('\n'):
            lndiff += max(math.ceil(len(ln)/mxwid), 1)
        return lndiff, col

    def __call__(self, *parts, end="\n"):
        mxwid = shutil.get_terminal_size().columns
        if (cursidx := self.oldtxt.rfind('\5')) != -1:
            lndiff, _ = self._getlndiff(self.oldtxt, cursidx, mxwid)
            lndiff = -1-lndiff
        else:
            if (lastln := len(self.oldtxt) - self.oldtxt.rfind('\n') - 1) > 0:
                lndiff = int(lastln % mxwid == 0)-1
            else:
                lndiff = -1

        for ln in self.oldtxt.replace('\5', '', 1).split('\n'):
            lndiff += max(math.ceil(len(ln)/mxwid), 1)

        up = '' if lndiff <= 0 else f'\033[{lndiff}A'
        pref = up+'\r\033[J'

        ntxt = ' '.join(parts)+end
        ntxt = ntxt.replace('\5', '', ntxt.count('\5')-1)
        vis = WP_Repl_Re.sub('', ntxt.replace('\3', '')).rstrip('\5')
        if (cursidx := vis.rfind('\5')) != -1:
            curslndiff, col = self._getlndiff(vis, cursidx, mxwid)
            up = '' if curslndiff <= 0 else f'\033[{curslndiff}A'
            right = '' if col <= 0 else f'\033[{col}C'
            print(pref+ntxt.replace('\5', '', 1)+'\r'+up+right, end="", flush=True)
        else:
            if (lastln := len(vis) - vis.rfind('\n') - 1) > 0:
                wrap = ' \r' if lastln % mxwid == 0 else ''
            else:
                wrap = ''
            print(pref+ntxt+wrap, end="", flush=True)
        self.oldtxt = vis

    def release(self):
        self.oldtxt = ""

class SavePrinter(WrapPrinter):
    """Saves the current text in `self.last`"""
    __slots__ = ['last']
    def __init__(self):
        super().__init__()
        self.last = None

    def __call__(self, *parts, end="\n"):
        ntxt = ' '.join(parts)+end
        self.last = ntxt
        super().__call__(ntxt, end='')

    def release(self):
        super().release()
        self.last = None


def newinp(prompt="", wp=None, start="", *, handle=None, extra=None):
    if wp is None:
        wp = WrapPrinter()
    buf = start
    pos = len(start)
    skipnxt = False
    while True:
        if not skipnxt:
            full = prompt+buf[:pos]+'\5'+buf[pos:]
            if extra is not None:
                full = extra(full)
            wp(full, end="")
        else:
            skipnxt = False
        k = read_key()
        if handle is not None:
            dat = {
                'buf': buf,
                'pos': pos,
                'prompt': prompt
            }
            code = handle(k, dat)
            buf, pos, prompt = dat['buf'], dat['pos'], dat['prompt']
            if code == -2:
                return None
            elif code == -1:
                break
            elif code == 1:
                continue
            elif code == 2:
                skipnxt = True
                continue
        if k in ("\r", "\n"):
            wp(full.replace('\5', '', 1))
            break
        elif k == "^C":
            wp(full.replace('\5', '^C', 1))
            raise KeyboardInterrupt
        elif k == "^D":
            wp(full.replace('\5', '^D', 1))
            raise EOFError
        elif k == "bs" and pos:
            buf, pos = buf[:pos - 1] + buf[pos:], pos - 1
        elif k == "del":
            buf = buf[:pos] + buf[pos + 1:]
        elif k in ("cbs", "cleft"): # jump / delete back one word
            i = pos
            while i and buf[i - 1] == " ":
                i -= 1
            while i and buf[i - 1] != " ":
                i -= 1
            buf, pos = (buf[:i] + buf[pos:], i) if k == "cbs" else (buf, i)
        elif k == "cright":
            while pos < len(buf) and buf[pos] == " ":
                pos += 1
            while pos < len(buf) and buf[pos] != " ":
                pos += 1
        elif k == "left":
            pos = max(0, pos - 1)
        elif k == "right":
            pos = min(len(buf), pos + 1)
        elif k == "\t":
            buf, pos = buf[:pos] + '    ' + buf[pos:], pos + 4
        elif len(k) == 1 and k.isprintable():
            buf, pos = buf[:pos] + k + buf[pos:], pos + 1
    return buf

builtins.input = newinp

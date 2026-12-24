"""Keep Sheik as Sheik and Zelda as Zelda for a whole game (GALE01 revision 2 only).

Melee starts the transformation in four functions, one each for Zelda and Sheik on the ground and in the
air. Each code below replaces the first instruction of one of them with `blr` (return), so a down special
does nothing: no animation, no change of character, no other effect.

Source: written for this project. No published code was found. Addresses are from the Melee decompilation,
config/GALE01/symbols.txt at commit cf1955f4cc84b60289d83509cea5031749318946 (github.com/doldecomp/melee).
"""
import os

TITLE = "$No Zelda or Sheik Transform"
CODE = TITLE + """
04114160 4E800020
04114224 4E800020
0413AEE0 4E800020
0413AFA4 4E800020
"""  # ftSk_SpecialLw_Enter, ftSk_SpecialAirLw_Enter, ftZd_SpecialLw_Enter, ftZd_SpecialAirLw_Enter


def add_code(console, title, code):
    ini = os.path.join(console._get_dolphin_home_path(), "GameSettings", "GALE01r2.ini")
    text = open(ini).read()
    if text.count("[Gecko_Enabled]\n") != 1 or text.count("[Gecko]\n") != 1:
        raise RuntimeError("GALE01r2.ini is not laid out as expected")
    text = text.replace("[Gecko_Enabled]\n", f"[Gecko_Enabled]\n{title}\n")
    text = text.replace("[Gecko]\n", f"[Gecko]\n{code}")
    open(ini, "w").write(text)


def install(backend):
    make_console = backend.make_console

    def console(*args):
        c = make_console(*args)
        add_code(c, TITLE, CODE)
        return c

    backend.make_console = console

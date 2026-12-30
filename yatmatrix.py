#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Joshua von den Hoff

"""
yatmatrix, yet another terminal matrix.

Simulating the classic 'digital rain' from The Matrix in your terminal,
in 256 colors with many details and fun effects!
Strongly inspired by the amazing cmatrix, unimatrix and xmatrix.

Minimal requirements:
  - Unix-like system
  - Python >= 3.7
  - Terminal with 256 colors
Optional:
  - CJK font for Japanese characters
No installations needed. It's just a single Python file using only standard libraries.

Many features:
  - 'Rain' mode for a downpour of glyphs
  - 'Write' mode for busy shifting and writing
  - 'Loop' mode which cycles between modes on a timer
  - Customizable glyph sets including katakana and different alphabets
  - Different speeds, ranging from 15 to 60 'fps'
  - Different colors, 5 classic and 5 fancy ones
  - Movie inspired extras for fans of The Matrix
  - and many more details for you to enjoy :)

Tons of configuration:
    (Almost) Everything has a setting and is made to be easily tweaked.
    Rain streaks too short? Screen is too busy? Just change it in the next section.

Help:
    Run with -h or --help for all your starting options and a key legend.

I hope you have fun with it!

This is free software, licensed under GPL-3.0-or-later: https://www.gnu.org/licenses/gpl-3.0.html
"""

__version__ = "1.0.0"

import argparse
import os
import select
import signal
import sys
import termios
import time
import tty
import unicodedata
from math import hypot, sqrt
from random import choice, choices, randint, random, sample, triangular, uniform

# =================================================================================================
#  (1) SETTINGS - Everything meant to be tweaked is here
# =================================================================================================

# Here is the place to change (almost) everything about the looks,
# from simple spawn chances, to fully self-made terminal messages.
# If there is a design choice you don't like, chances are it's here to tweak.
# Some settings change deeper mechanics. I'd recommend leaving them as is.

# --- Clocks and speed ----------------------------------------------------------------------------
# There are two separate clocks so that the digital rain can be sped up and down
# independently of all other logic.
# The 'mode clock' determines 'rain' and 'write' rate and changes with the speed levels.
# It's measured in 'ticks' per second.
# The 'base clock' determines everything else and is fixed.
# It's measured in 'beats' per second.
BASE_RATE = 30                              # Steps of the base clock per second
BEAT = 1 / BASE_RATE                        # The seconds per beat
# Possible steps of the mode clock per second.
SPEED_RATES = (15, 20, 25, 30, 35, 40, 45, 50, 55, 60)
DEFAULT_SPEED = 4                           # The default speed level (index counted from 1)
TICK_RATE = SPEED_RATES[DEFAULT_SPEED - 1]  # Steps of the mode clock per second at default speed
TICK = 1 / TICK_RATE                        # The seconds per tick

# --- Cell shapes ---------------------------------------------------------------------------------
# Terminal cells are usually rectangular, twice as tall as they are wide.
# This is important for making circles. No reason to change it, unless you find a square terminal.
CELL_SHAPE = 2.0                            # Cell height / cell width

# --- Glyph sets ----------------------------------------------------------------------------------
# All about the characters that will be drawn.
# Inspired by what's seen in The Matrix, chosen to be more or less tall and angular.
# Feel free to change to your preferences! Only use half-width characters though.

# The glyph set is assembled at start by simply merging the chosen parts.
# That means all characters end up being equally likely.
# For example when using K and L, 'ｶ' and 'Q' have the same chance to appear.
# To change the balance, pick however many times you want a set to be in your pool.
KATAKANA = "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾏﾐﾑﾒﾓﾗﾘﾙﾚﾛ"     # A subset of angular katakana
LATIN = "ABCDEFGHIKLMNOPQRSTUVWXYZ"             # Without J, for a nice 25 character set
GREEK = "ΓΛΞΠΣ"
CYRILLIC = "БЖИШЯ"
DIGITS = "0123456789"
SYMBOLS = "-+=<>:;|[]"

# Letters for the character sets.
GLYPH_SETS = {"K": KATAKANA, "L": LATIN, "G": GREEK, "C": CYRILLIC, "D": DIGITS, "S": SYMBOLS}
# You can add characters to your pool in the terminal directly as well:
# Just use -e 'xyz' to make your set, then add it to -g with this letter.
EXTRA_SET = "E"
MAX_EXTRA = 100                     # The most characters -e takes, just for sanity
# Presets are just premade pools. They can also include custom characters.
# For example 'binary' is really just -e '01' -g E.
PRESETS = {"classic": ("LDS", ""), "modern": ("KKLGCDS", ""), "binary": ("E", "01")}
DEFAULT_PRESET = "classic"          # Used if nothing is chosen ('modern' needs CJK font)

# --- Color sets ----------------------------------------------------------------------------------
# All the colors for the glyphs as well as the background.
# They are numbers of the 256-color palette.

# Names for the color set positions, from brightest to darkest.
SHADE1, SHADE2, SHADE3, SHADE4, SHADE5, SHADE6, SHADE7, SHADE8, SHADE9 = range(1, 10)

# The 10 color sets. The order is:
#   SHADE1      front head
#   SHADE2      back head
#   SHADE3      front leader
#   SHADE4      back leader
#   SHADE5-9    normal colors, from brightest to darkest.
# The head is the bright start of a streak, the leader is the afterglow right behind it.
# The first five are standard colors, the next five also change hue in interesting ways.
GREEN = (231, 151, 120, 71, 46, 40, 34, 28, 22)         # Green (the best)
CYAN = (231, 152, 123, 73, 51, 44, 37, 30, 23)          # Cyan, since blue is too dark
MAGENTA = (231, 182, 213, 133, 201, 164, 127, 90, 53)   # Magenta, why not
RED = (231, 181, 203, 167, 196, 160, 124, 88, 52)       # Red, the 'hacker' one
YELLOW = (231, 187, 228, 143, 226, 184, 142, 100, 58)   # Yellow, for completeness
PHOSPHOR = (231, 193, 156, 113, 118, 70, 65, 65, 239)   # Burning out green, like an old CRT
AURORA = (231, 157, 47, 41, 51, 39, 99, 61, 54)         # Green and cyan, darkening into violet
SYNTHWAVE = (231, 75, 219, 26, 199, 163, 91, 55, 18)    # Retro style pink to blue
FIRE = (231, 229, 227, 178, 208, 202, 160, 124, 88)     # Orange to red for fiery rain
GOLD = (231, 230, 229, 228, 229, 220, 214, 178, 130)    # Golden code, like Matrix programs

# Names for the color sets.
HUES = {"green": GREEN, "cyan": CYAN, "magenta": MAGENTA, "red": RED, "yellow": YELLOW,
        "phosphor": PHOSPHOR, "aurora": AURORA, "synthwave": SYNTHWAVE, "fire": FIRE, "gold": GOLD}
DEFAULT_HUE = "green"               # Used if nothing is chosen
BACKGROUND = 16                     # The background color that can be set (16 is black)

# --- Recoloring ----------------------------------------------------------------------------------
# Changing colors and background is done by an animation:
# From a point on screen, a fuzzy/sharp circle spreads to the edges.
# You can change its looks here, or set the times to 0 to make it instant.
# Hint: Instant speed sends all changes at once, possibly causing a short lag.

RECOLOR_TIME = 1.2                  # Seconds until all characters have the new color
RECOLOR_SPREAD = 0.5                # The 'fuzziness' of the circle
                                    # 0 means a sharp edge, 1 means completely random
RECOLOR_START = (None, None)        # Where the circle starts (from top, from left)
                                    # Example: (0.5, 0.5) -> middle, (0, 1) -> top right corner
                                    # None means random
RECOLOR_BACK_TIME = 0.3             # \
RECOLOR_BACK_SPREAD = 0.0           #  Same for the background change
RECOLOR_BACK_START = (0.5, 0.5)     # /

# --- Notification --------------------------------------------------------------------------------
# Shows a brief notification in the corner when you change something via keypress.
NOTICE_TIME = 1.5                   # How many seconds a notification is shown
NOTICE_COLOR = 231                  # Its color

# --- Starting mode -------------------------------------------------------------------------------
DEFAULT_MODE = "loop"  # Used if nothing is chosen ("rain", "write", "loop" or "message")

# --- Rain mode -----------------------------------------------------------------------------------
# Streaks raining from top to bottom. Two layers that give a depth illusion, with the front layer
# being brighter and faster.
# The values for each layer:
#   speed       streak speed range, in cells per tick
#   spawn       new streaks spawned per second for each column
#   fade        shades at the end of the tail, brightest to darkest
#   flicker     how often the head changes the glyph (1 means every tick, 2 every other)
#   head        shade of the head
#   head_len    length of the head
#   leader      shade of the leader
#   leader_len  length of the leader
#   normal      shade of the rest, the 'base' color
#   bold        bold characters (True or False)
BACK_LAYER = {"speed": (0.25, 0.5), "spawn": 0.15, "bold": False, "flicker": 2,
              "head": SHADE2, "head_len": 1, "leader": SHADE4, "leader_len": 2,
              "normal": SHADE8, "fade": (SHADE9,)}
FRONT_LAYER = {"speed": (0.5, 1.0), "spawn": 0.1, "bold": True, "flicker": 1,
               "head": SHADE1, "head_len": 1, "leader": SHADE3, "leader_len": 2,
               "normal": SHADE5, "fade": (SHADE6, SHADE7)}
LAYERS = (BACK_LAYER, FRONT_LAYER)  # Drawn in this order, the second covers the first
# Fade gradient of the tail.
# Small values -> faster fading, high values -> slower fading. 1 is linear.
FADE_CURVE = 2.0

EASE_STEPS = 10         # Lowers the streak spawns at the start for a gradual buildup
                        # The number is the steps until 100%, one step per second
                        # For example 4 means 25% at 0s, 50% at 1s...100% at 3s
                        # 1 for no easing in
TRAIL_LEN = (5, 40)     # Minimum and maximum lengths of a streak (without head)
TRAIL_COMMON = 15       # The most common length
                        # Chance gets lower (linearly) from this towards both ends of TRAIL_LEN
                        # This is basically a cheap approximation of a normal distribution

# --- Write mode ----------------------------------------------------------------------------------
# Every now and then something works on a column: either a slider, or a number of writers.
# These are mutually exclusive.
# Sliders move a column up or down, writers write new characters into it.
# Speeds are fixed:
# Sliders move each tick, writers write every other tick with a blinking block in between.
# Similar to rain mode:
#   head        shade of the head
#   head_len    length of the head
#   leader      shade of the leader
#   leader_len  length of the leader
#   normal      shade of the rest, the 'base' color
#   bold        bold characters (True or False)
WRITE = {"head": SHADE1, "head_len": 1, "leader": SHADE3, "leader_len": 2,
         "normal": SHADE5, "bold": True}
SLIDE = {"normal": SHADE8, "bold": False}   # For the streaks started by a slide

WRITER_CURSOR = "█"     # The writers' blinking block character
WRITE_SPAWN = 0.06      # How often per second a column starts being written
SLIDE_SPAWN = 0.18      # How often per second a column starts sliding
SLIDE_REVERSE = 0.05    # Chance that a slide actually goes up
WRITER_REVERSE = 0.10   # Chance that a writer actually goes up
WRITE_TIME = (40, 60)   # The write time a column gets, counted in characters
                        # Each writer gets a random cell (the streak's center), at a random time
                        # Writers are shortened to fit into WRITE_TIME
WRITER_LEN = (4, 40)    # How many characters a single writer writes
FLASHER_LEN = (2, 8)    # How many times a flasher 'writes' (They are unmoving writers)
EXTEND_CHANCE = 0.9     # Chance that a slider extends a streak instead of drawing an empty cell
                        # Note: High chances make the screen more 'clumped'
START_CHANCE = 0.01     # Chance that a slider starts a new streak instead of drawing an empty cell
MIN_EXTEND_LENGTH = 3   # The minimum length that sliding guarantees for streaks
                        # If a streak is smaller than this value, it will always be extended
SCALE_ROWS = 40         # Helper value for the next settings, which all scale with terminal height
                        # 40 then means 'on a 40 cells high terminal', height 20 would halve them
WRITERS = 1.0           # How many writers a column gets when it's written on
                        # 1 means exactly 1, fractions add a chance accordingly
                        # 1.2 means definitely one and another one with a 20% chance
FLASHERS = 3.0          # And the same for flashers, which are writers that stay in place
SLIDE_LEN = (4, 40)     # How many rows a column slides in total

# --- Terminal messages ---------------------------------------------------------------------------
# Play a number of custom lines like in a terminal! ...in a terminal.
# I promise it's neat.

# The messages come one after another, in their order.
# Each is (text, waits, style), where:
#   text    the text to type. {name} gets replaced by the name chosen with -n
#   waits   seconds waited before typing the character
#           waits and text (excluding {name}) MUST be the same length
#   style   options to set for this message

# The default style of all messages, where:
#   delay   seconds waited between typing characters
#   hold    seconds a message stays before moving on
#   cursor  enable/disable a blinking cursor
#   blink   seconds the cursor is on, then off. 0 means always on.
MESSAGE_STYLE = {"delay": 0.1, "hold": 3.0, "cursor": True, "blink": 0.33}

# The set of messages.
MESSAGES = (
    ("Wake up, {name}...",
     #  W   a   k   e   _   u   p   ,   _  {}   .   .   .
     (2.0,  0,  0,  0,  0,  0,  0,  0,  0,      0,  0,  0),
     {}),
    ("The Matrix has you...",
     #  T   h   e   _   M   a   t   r   i   x   _   h   a   s   _   y   o   u   .   .   .
     (  0, .6, .6, .6,  0,  0,  0,  0, .5, .5,  0,  0,  0, .3, .3,  0,  0,  0, .3, .1,  0),
     {}),
    ("Follow the white rabbit.",
     # F  o  l  l  o  w  _  t  h  e  _  w  h  i  t  e  _  r  a  b  b  i  t  .
     ( 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
     {}),
    ("Knock, knock, {name}.",
     #  K   n   o   c   k   ,   _   k   n   o   c   k   ,   _  {}   .
     ( .1,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,  0,      0),
     {"delay": 0.0, "cursor": False}),
)
# Some name presets. Tuples of text and waits.
NEO = ("Neo", (0, 0, 0))                        # The one and only
MISSING = ("<None>", (1.0, 0, 0, 0, 0, 0))      # For things that are not there, like spoons
# The names that -n recognizes and has presets for.
NAMES = {"Neo": NEO, "The One": NEO, "Spoon": MISSING, "spoon": MISSING}

DEFAULT_NAME = "Neo"                # Used if nothing is chosen
MESSAGE_MARGIN = (3, 5)             # Margins of the 'terminal' (top and bottom, left and right)
MAX_NAME = 20                       # Maximum name length, for sanity
MESSAGE_SHADE = SHADE5              # The shade of the text
MESSAGE_BOLD = True                 # ...in bold
MESSAGE_CURSOR = "█"                # The 'cursor' character

# --- 'System Failure' ----------------------------------------------------------------------------
# Part of the loop mode. Can also be forced in rain/write with 's'.
# While rain runs out, write freezes, dims, and shows the dramatic message.
# Just like in the first movie!

FAILURE_TEXT = "SYSTEM FAILURE"     # The message
FAILURE_SHADE = SHADE5              # Its shade
FAILURE_BOLD = True                 # ...in bold
FAILURE_BORDER = SHADE1             # The shade of the border
FAILURE_FREEZE = 2.0                # Seconds the screen 'freezes' first
FAILURE_SWEEP = 1.2                 # Seconds that the super movie-accurate dimming effect takes
FAILURE_DRAIN = 1.0                 # ...and when it's cut off to 'crash' into the message
FAILURE_DIM_STEP = 1.0              # Beats until a cell goes to its next shade

# Which shades each shade dims down through.
# It ends at around half the brightness for all shades, measured for the default green.
FAILURE_DIM = {
    SHADE1: (SHADE2, SHADE4),
    SHADE2: (SHADE7,),
    SHADE3: (SHADE6, SHADE7),
    SHADE4: (SHADE8,),
    SHADE5: (SHADE6, SHADE7),
    SHADE6: (SHADE7, SHADE8),
    SHADE7: (SHADE8,),
    SHADE8: (SHADE9,),
}
FAILURE_HOLD = 4.0                  # Seconds the message stays on screen
FAILURE_LINGER = 0.2                # Seconds the message lingers after the screen cleared

# --- Loop mode -----------------------------------------------------------------------------------
LOOP_RAIN = 60.0                    # Seconds of rain
LOOP_WRITE = 60.0                   # Seconds of write

# =================================================================================================
#  (2) Terminal escape sequences
# =================================================================================================

# Building the escape codes sent to the terminal. Drawing a frame takes 3 things:
# - A code to change the cursor position
# - A code to change the drawing color
# - A character to write on the cursor position
# This could easily be done by curses, but the program uses its own logic.
# The reason being that curses is well optimized for reasonable terminal programs.
# However, the digital rain is a bad fit in concept. Terminals write left to right,
# the Matrix code streaks go from top to bottom. Every color change is a new instruction,
# and that happens constantly from left to right, so curses sends a lot of instructions.
# That is why this program's logic uses one trick especially:
# Grouping the instructions by color, then going through all rows once per color.
# That reduces the instructions sent to the terminal tremendously, which is the biggest
# performance gain in the whole program since the writing is by far the most expensive part.
#
# All the codes used here, each one starts with ESC:
#   {y};{x}H            cursor to row y and column x, counted from 1
#   H                   cursor to the top left
#   {x}G                cursor to column x in the same row
#   2J                  clear the screen
#   ?1049h, ?1049l      alternate screen on, off
#   ?25h, ?25l          cursor visible, hidden
#   ?7h, ?7l            automatic line wrap on, off
#   ?2026h, ?2026l      synchronized drawing on, off
#   0m                  reset colors and bold
#   1m, 22m             bold on, off
#   38;5;{n}m           text color n
#   48;5;{n}m           background color n
#   49m                 default background of the terminal
# The m codes set the look of all text written after them. Several can be sent as one,
# with ; in between and a single m at the end: 1;38;5;46m is bold and green.

ESC = "\x1b["                           # Escape character and [, the start of every code
# Added to a shade to get its bold version. Therefore also half the length of CODES.
BOLD = 10
OWN_BACK = f"{ESC}49m"                  # The default background color of the terminal
CLEAR = f"{ESC}2J"
ENTER = f"{ESC}?1049h{ESC}?25l{ESC}?7l" # Sent once at the start
# The terminal draws everything between these at once, which avoids flickering.
SYNC_ON, SYNC_OFF = f"{ESC}?2026h", f"{ESC}?2026l"
# Sent once at the end, and sets everything back to normal.
# It starts with ending the sync, in case the program was stopped in the middle of a frame.
LEAVE = f"{ESC}?2026l{ESC}0m{ESC}2J{ESC}H{ESC}?7h{ESC}?25h{ESC}?1049l"

def color_codes(colors, custom_back):
    """Compute escape codes for all current colors to put into CODES. Used at start and on recolor.
    Resulting list is then:
    0: the empty cells' color, 1-9: default colors, 10: the notice's color, 11-19: bold colors"""
    codes = [""] * (2 * BOLD)
    background = f"48;5;{BACKGROUND}" if custom_back else "49"
    codes[0] = f"{ESC}{background}m"
    # Empty cells don't need 'bold', so that position is free for the notice.
    codes[BOLD] = f"{ESC}1;38;5;{NOTICE_COLOR};{background}m"
    for shade, color in enumerate(colors, 1):
        codes[shade] = f"{ESC}22;38;5;{color};{background}m"
        codes[shade + BOLD] = f"{ESC}1;38;5;{color};{background}m"
    return codes

def blank(rows, cols, custom_back):
    """Return the sequence that clears the screen. Used at start and on resize."""
    if not custom_back:
        # CLEAR fills the screen with the last used background color, which can still be black
        # when resizing during a background change. So set it to the default first.
        return OWN_BACK + CLEAR
    # Not every terminal clears with the current color, so write spaces instead.
    spaces = "".join(f"{ESC}{y + 1};1H" + " " * cols for y in range(rows))
    return f"{ESC}48;5;{BACKGROUND}m{spaces}"

# =================================================================================================
#  (3) Shared variables and functions
# =================================================================================================

CODES = []                  # The color codes in use, built by color_codes()
GLYPHS = []                 # The characters in use, built by glyph_pool()

def count_for(expected):
    """For an expected value, roll an actual outcome.
    Example: 0.4 -> 0 (60%) or 1 (40%). 2.8 -> 2 (20%) or 3 (80%)."""
    return int(expected) + (random() < expected % 1)

def shade_index(shade, bold):
    """Return the position of a shade in CODES, either normal or bold."""
    return shade + (BOLD if bold else 0)

# =================================================================================================
#  (4) Canvas - the framebuffers
# =================================================================================================

# The Canvas class keeps two screen 'frames' in memory: The current and the last.
# The modes write their picture into the current one, diff() will measure against the last one
# to figure out which changes actually occurred, and builds the code sequence for only those.
# Each frame is two flat lists. The characters and the shades.
# (Coordinates are implied by list position: row * columns + column)
# An empty cell is defined as character ' ' and shade 0.

class Canvas:
    """Two framebuffers: the current frame (new_chars, new_shades)
    and the last one (old_chars, old_shades)."""

    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols
        n = rows * cols
        self.old_chars, self.old_shades = [" "] * n, [0] * n
        self.clear()

    def clear(self):
        """Empty the current frame."""
        n = self.rows * self.cols
        self.new_chars, self.new_shades = [" "] * n, [0] * n

    def put(self, row, col, text, shade):
        """Write into the current frame."""
        if 0 <= row < self.rows:
            for k, c in enumerate(text):
                if 0 <= col + k < self.cols:
                    i = row * self.cols + col + k
                    self.new_chars[i] = c
                    self.new_shades[i] = 0 if c == " " else shade   # Spaces are always empty color

    def diff(self):
        """Return the escape code sequence that turns the old frame into the new one.
        Then set the current frame as the last one and create a new current frame."""
        # Local variables are slightly more efficient, and these are used a lot.
        cols = self.cols
        new_chars, new_shades = self.new_chars, self.new_shades
        old_chars, old_shades = self.old_chars, self.old_shades
        # Group the changed cells by shade: {shade: [indices]}.
        groups = {}
        for i in range(len(new_shades)):
            if new_chars[i] != old_chars[i] or new_shades[i] != old_shades[i]:
                groups.setdefault(new_shades[i], []).append(i)

        out = []
        at, row = -1, -1    # Cursor position as index and row, -1 forces a jump
        for shade, cells in groups.items():
            out.append(CODES[shade])
            for i in cells:
                if i != at:                             # A direct neighbor needs no jump
                    y, x = divmod(i, cols)
                    # Within a row, only the column needs to change.
                    out.append(f"{ESC}{x + 1}G" if y == row else f"{ESC}{y + 1};{x + 1}H")
                    row = y
                out.append(new_chars[i])
                # Line wrap is off, so force a jump once the cursor passed the last column.
                at = i + 1 if (i + 1) % cols else -1

        self.old_chars, self.old_shades = new_chars, new_shades
        self.clear()

        return "".join(out)

# Note: Each time, the entire frame is painted from scratch, then compared cell by cell.
#       This could also be done with 'damage tracking', to only track cells that change.
#       However, that would drastically increase the code complexity as each function would need
#       to report its changes and given that Python is only roughly 10% of the CPU cost,
#       it is simply not worth it, no matter the potential performance gain.

# =================================================================================================
#  (5) Recoloring glyphs and background
# =================================================================================================

# Changes the glyphs' hues and the background color.
# It does so with a fancy animation: A circle that starts from a point on screen and spreads out.
# The background change starts from the center, and recolors with a sharp edge,
# the hue change starts randomly and with a fuzzy edge, where all cell changes get a random delay.
#
# The animations actually have a performance purpose: Changing all colors at once is a big writing
# operation and can lag the animation. This way, it spreads the cost over time.
# It works by adding all new colors to CODES (0-19: the old codes, 20-39: the new codes),
# then overwriting the current frame (after the mode), for all cells that are 'turned' now.
# Once it's fully changed (or interrupted by a new recolor) it removes the old codes,
# which shifts the new colors onto the old positions.

class Recolor:
    """Animated recoloring. Runs on top of the current mode until all cells have changed,
    then replaces all old colors in CODES with the new ones."""

    OFFSET = 2 * BOLD        # Where the new codes start in CODES

    def __init__(self, canvas, codes, background=False):
        CODES.extend(codes)
        self.rows, self.cols = canvas.rows, canvas.cols
        self.background = background
        self.beats = 0                          # Time since started
        self.turned = []                        # The cells turned into the new color so far
        if background:
            seconds, spread, start = RECOLOR_BACK_TIME, RECOLOR_BACK_SPREAD, RECOLOR_BACK_START
        else:
            seconds, spread, start = RECOLOR_TIME, RECOLOR_SPREAD, RECOLOR_START
        total = seconds * BASE_RATE                             # Time to recolor in beats
        self.grow_beats = max(1, round((1 - spread) * total))   # Number of beats the circle grows
        self.wait = round(spread * total)           # Longest random wait a cell can get
        self.end = self.grow_beats + self.wait      # Last beat a cell can turn
        # For each beat, a list of the cells that turn then.
        self.due = [[] for _ in range(self.end + 1)]
        down, across = start
        # The starting cell, random if the setting is None.
        self.y = randint(0, self.rows - 1) if down is None else int(down * (self.rows - 1))
        self.x = randint(0, self.cols - 1) if across is None else int(across * (self.cols - 1))
        # The distance from the start to the farthest corner, in normalized cell distance.
        far = hypot(max(self.y, self.rows - 1 - self.y),
                    max(self.x, self.cols - 1 - self.x) / CELL_SHAPE)
        self.reach = far + 1                    # One more, to be safe from rounding

    def beat(self):
        """Move one beat further: increment the timer, grow the circle, turn due cells."""
        self.beats += 1
        if self.beats <= self.end:
            if self.beats <= self.grow_beats:
                self.grow()
            self.turned += self.due[self.beats]

    def grow(self):
        """Find the cells newly inside the circle, and set when those will turn."""
        k, cols = self.beats, self.cols
        inner = self.reach * (k - 1) / self.grow_beats if k > 1 else -1.0   # The radius last beat
        outer = self.reach * k / self.grow_beats                            # The radius this beat
        for y in range(self.rows):
            dy = abs(y - self.y)        # Distance from this row to the circle center
            if dy <= outer:
                # Use Pythagoras to find out for this row, how wide the row inside the circle is:
                #   wide^2 = outer^2 - dy^2
                #
                #            < wide >  (circle intersection)
                # X---------┌─────────X    <- this row
                #         ^ │       ╱
                #        dy │     ╱
                #         v │   ╱ outer (radius)
                #           │ ╱
                #           X
                #    (circle center)
                #
                # 'near' is last beat's row width, 'wide' is current width.
                wide = int(CELL_SHAPE * sqrt(outer ** 2 - dy ** 2))
                near = int(CELL_SHAPE * sqrt(inner ** 2 - dy ** 2)) if dy <= inner else -1
                for dx in range(near + 1, wide + 1):
                    # Symmetrically to left and right, but the middle only once.
                    for x in ((self.x - dx, self.x + dx) if dx else (self.x,)):
                        if 0 <= x < cols:
                            self.due[k + randint(0, self.wait)].append(y * cols + x)

    def over(self):
        """Return True if the recoloring is finished."""
        return self.beats > self.end

    def paint(self, canvas):
        """Overwrite the new shades of the turned cells on the current frame."""
        new_shades, offset, background = canvas.new_shades, self.OFFSET, self.background
        for i in self.turned:
            if new_shades[i] or background:     # Empty cells still have a background to draw
                new_shades[i] += offset

    def finish(self, canvas):
        """Remove the old codes from CODES and update old_shades.
        Unturned cells are set to -1, so diff() recolors them."""
        offset, background, old = self.OFFSET, self.background, canvas.old_shades
        del CODES[:offset]
        # Turned cells already show the new colors, so they don't need a redraw.
        # Any unturned cells still have the old colors. They get -1, forcing
        # diff() to send them now (except empty cells in hue changes).
        canvas.old_shades = [s - offset if s >= offset else -1 if s or background else 0
                             for s in old]

# =================================================================================================
#  (6) Rain mode
# =================================================================================================

# The first of the two main modes. Streaks falling from top to bottom, in two layers:
# a slower and darker one in the back and a faster and brighter one in front, to indicate depth.
# Streaks have a color gradient from head to tail, their head changes character randomly,
# otherwise each streak has a fixed character for every cell it passes.
# Streaks of the same layer never run into each other: A new one only gets a column
# where it is slow enough to not catch up with the one before it.
# All streaks are kept in nested lists, oldest first.
# Example:
# ├─ [0] BACK_LAYER
# │   ├─ [0] column 0: [Streak, Streak]
# │   ├─ [1] column 1: []
# │   └─ ...
# └─ [1] FRONT_LAYER
#     ├─ [0] column 0: [Streak]
#     └─ ...

def ease_in(ticks, steps):
    """Return a factor between 0 and 1 to let spawn chances 'ease in'.
    Example: 4 steps: 0s -> 0.25, 1s -> 0.5, 2s -> 0.75, 3s -> 1.0."""
    return min(1.0, (ticks // TICK_RATE + 1) / steps)

def make_ramp(trail, layer):
    """Compute the shades of a streak, from head to tail."""
    ramp = [layer["head"]] * layer["head_len"] + [layer["leader"]] * layer["leader_len"]
    shades = (layer["normal"],) + layer["fade"]     # Shades of the tail, bright to dark
    rest = trail + 1 - len(ramp)                    # Length of the tail, behind head and leader
    for k in range(rest):
        # Position in the tail, from 0 to 1, measured from the middle of each cell.
        p = (k + 0.5) / rest
        # Power function to keep the normal color for longer, moving the fading towards the end.
        ramp.append(shades[int(p ** FADE_CURVE * len(shades))])
    return [shade_index(shade, layer["bold"]) for shade in ramp]

class Streak:
    """A single streak of the rain."""

    def __init__(self, rows, layer, speed):
        # Random length from a triangular distribution: minimum, maximum, most common.
        self.trail = round(triangular(TRAIL_LEN[0], TRAIL_LEN[1], TRAIL_COMMON))
        self.head = 0.0                             # Head position, moves in fractional steps
        self.speed = speed
        self.head_glyph = choice(GLYPHS)            # The flickering glyph at the head
        self.since = 0                              # Ticks since the head moved, for the flicker
        self.glyphs = choices(GLYPHS, k=rows)       # The fixed glyphs for each cell
        self.ramp = make_ramp(self.trail, layer)

class MatrixRain:
    """The 'rain' mode, holding all the streaks."""

    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols
        self.columns = [[[] for _ in range(cols)] for _ in LAYERS]  # The nested lists as described
        self.ticks = 0                                              # Ticks since start
        self.flushing = False                                       # If True, no new streaks spawn

    def step(self):
        """Move all streaks further, remove old ones and spawn new ones."""
        self.ticks += 1
        ease = ease_in(self.ticks, EASE_STEPS)
        for i, layer in enumerate(LAYERS):
            every = layer["flicker"]                # Ticks between two glyph changes of the head
            # The speed limit of each free column.
            # A new streak within the limit never catches up with the one before it.
            limits = {}
            for x, streaks in enumerate(self.columns[i]):
                for s in streaks:
                    row = int(s.head)               # Remember the head position (on the grid)
                    s.head += s.speed
                    s.since = 0 if int(s.head) != row else s.since + 1
                    # The head gets a new glyph when it moves, and while it waits, every few ticks.
                    if s.since % every == 0 and s.head < self.rows:
                        s.head_glyph = choice(GLYPHS)
                # Remove streaks that have left the screen completely, the oldest are first.
                while streaks and int(streaks[0].head) - streaks[0].trail >= self.rows:
                    del streaks[0]
                if not streaks:
                    limits[x] = layer["speed"][1]   # Nothing in the way, so every speed fits
                elif int(streaks[-1].head) - streaks[-1].trail > 0:
                    # The newest streak has fully entered the screen, so there is room for another.
                    # That one may reach the bottom only once the newest one has left the screen.
                    last = streaks[-1]
                    ticks = (self.rows - (last.head - last.trail)) / last.speed
                    limits[x] = (self.rows - 1) / ticks
            if self.flushing:
                continue
            # The spawn rate is per second and column, TICK turns it into a rate per tick.
            for _ in range(count_for(layer["spawn"] * ease * self.cols * TICK)):
                speed = uniform(*layer["speed"])
                fits = [x for x, top in limits.items() if speed <= top]
                if fits:
                    x = choice(fits)
                    del limits[x]                   # The column is taken now
                    self.columns[i][x].append(Streak(self.rows, layer, speed))

    def empty(self):
        """Return True if there are no streaks at the moment."""
        return not any(streaks for columns in self.columns for streaks in columns)

    def paint(self, canvas):
        """Draw the streaks into the current frame."""
        new_chars, new_shades = canvas.new_chars, canvas.new_shades
        rows, cols = self.rows, self.cols
        for columns in self.columns:
            for x, streaks in enumerate(columns):
                for s in streaks:
                    head = int(s.head)
                    y0 = max(head - s.trail, 0)         # First visible cell of the streak
                    y1 = min(head, rows - 1)            # Last visible cell of the streak
                    i = y0 * cols + x                   # Position in the flat lists
                    for y in range(y0, y1 + 1):
                        new_chars[i] = s.glyphs[y]
                        new_shades[i] = s.ramp[head - y]
                        i += cols                       # One cell down
                    if head < rows:
                        new_chars[head * cols + x] = s.head_glyph

# Note: Many digital rains have 'flashers'. Cells that constantly cycle through characters.
#       This was tested multiple times but always dropped, because this mode is already very busy.
#       Just a few are not noticeable enough and too many cost too much performance.
#       However, they are a good fit for the next mode...

# =================================================================================================
#  (7) Write mode
# =================================================================================================

# The second of the two main modes. The screen is static, but gets changed in two ways:
# - Writers add new characters to a column, one after the other, under a blinking block cursor.
#   The new characters are bright, but fade quickly to the normal color.
#   Some writers, called flashers, stay on the same cell.
# - Sliders move an entire column and can fill the new cells with characters,
#   extending streaks or starting new dimmer streaks for visual flair.
# Only one of the two can happen on a column at once.

class Writer:
    """A single writer in a column. Moves down, up, or stays in place (flasher)."""

    def __init__(self, x, count, step, wait):
        self.x, self.y = x, None    # Column and cell, place() sets the cell at the start
        self.step = step            # 1 is down, -1 is up, 0 is a flasher
        self.left = count           # Number of characters still to write
        self.block = False          # True shows the cursor block, switches every tick
        self.wait = wait            # Ticks to wait before starting

class MatrixWrite:
    """The 'write' mode, holding the grid, the writers and the sliders."""

    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols
        # A list of cells for each column. An empty cell is None, all others are
        # (glyph, born). Born is the tick it was written at, or None if a slider started it.
        self.cells = [[None] * rows for _ in range(cols)]
        self.writers = []                   # All current writers, including the waiting ones
        self.sliding = {}                   # All current sliders with steps left and direction
        self.ticks = 0                      # Ticks since start
        layer = WRITE
        self.shades = tuple(shade_index(layer[part], layer["bold"])
                            for part in ("head", "leader", "normal"))
        # Times 2, because a writer needs two ticks for each character.
        self.head_end = layer["head_len"] * 2                            # Length of head in ticks
        self.leader_end = (layer["head_len"] + layer["leader_len"]) * 2  # Head and leader together
        self.slide_shade = shade_index(SLIDE["normal"], SLIDE["bold"])
        self.scale = rows / SCALE_ROWS          # For the settings that scale with terminal height

    def step(self):
        """Move all current writers and sliders, and start new ones."""
        self.ticks += 1
        busy = set(self.sliding) | {w.x for w in self.writers}
        free = [x for x in range(self.cols) if x not in busy]
        spawn = WRITE_SPAWN + SLIDE_SPAWN
        # Chance that a new change is a slide (0 if nothing spawns, to avoid dividing by 0).
        slide_chance = SLIDE_SPAWN / spawn if spawn else 0
        count = count_for(spawn * self.cols * TICK)     # How many changes to start on this tick
        for x in sample(free, min(count, len(free))):
            if random() < slide_chance:
                # Number of steps a slide gets, at least one.
                left = max(1, round(randint(*SLIDE_LEN) * self.scale))
                self.sliding[x] = (left, random() < SLIDE_REVERSE)
            else:
                self.start_writing(x)
        for x, (_, up) in self.sliding.items():
            self.slide(x, up)
        # Take one step off each slider, and only keep the ones that have steps left.
        self.sliding = {x: (left - 1, up) for x, (left, up) in self.sliding.items() if left > 1}
        # Let all writers do their step, and only keep the ones that are not finished.
        self.writers = [w for w in self.writers if self.write(w)]

    def start_writing(self, x):
        """Start writing on a column: roll its writers, with their lengths and start times."""
        span = randint(*WRITE_TIME)         # How long the column is written on, in characters
        # List of all writers to start. 1 for the moving ones, 0 for the flashers.
        steps = [1] * count_for(WRITERS * self.scale) + [0] * count_for(FLASHERS * self.scale)
        for step in steps:
            # Roll a length, never longer than the span.
            count = min(randint(*(WRITER_LEN if step else FLASHER_LEN)), span)
            # Random start time, from 0 to the last moment it still ends in the span.
            # Times 2, because a writer needs two ticks for each character.
            wait = randint(0, span - count) * 2
            self.writers.append(Writer(x, count, step, wait))

    def place(self, w):
        """Pick the cell a writer starts at. Return False if a flasher finds none, else True."""
        if w.step:          # Writers
            # Pick the center of the streak, then move up by half its length to get the start.
            # It leans towards the top, since the sliders carry everything down.
            w.y = int(self.rows * min(random(), random())) - w.left // 2
            if random() < WRITER_REVERSE:
                w.y, w.step = self.rows - 1 - w.y, -1           # 'Flip' start and direction
        else:               # Flashers
            # List all the cells that are not empty and not from a streak started by a slider.
            # (On empty cells it would leave solitary characters, and on dim ones it looks odd.)
            taken = [y for y, cell in enumerate(self.cells[w.x]) if cell and cell[1] is not None]
            if not taken:
                return False
            w.y = choice(taken)
        return True

    def write(self, w):
        """Do one step of a writer. Return False if it is finished, else True."""
        if w.wait:
            w.wait -= 1
            return True
        if w.y is None and not self.place(w):
            return False        # Without a place, the writer gets dropped
        w.block = not w.block   # Alternate between the block and writing the next character
        if w.block:
            return True
        if 0 <= w.y < self.rows:
            self.cells[w.x][w.y] = (choice(GLYPHS), self.ticks)
        w.y += w.step
        w.left -= 1
        # Finished when all characters are written, or when off the screen.
        return w.left > 0 and (w.y >= 0 if w.step < 0 else w.y < self.rows)

    def slide(self, x, up):
        """Move a whole column one cell up or down, and fill the new cell."""
        column = self.cells[x]
        new = self.new_end(column, up)
        if not up:
            del column[-1]
            column.insert(0, new)
        else:
            del column[0]
            column.append(new)

    def new_end(self, column, up):
        """Roll the new cell of a sliding column. Return None if it stays empty."""
        # The cells next to the new one, the closest first.
        near = column[-MIN_EXTEND_LENGTH:][::-1] if up else column[:MIN_EXTEND_LENGTH]
        beside = near[0]        # The direct neighbor
        if beside:
            # Streaks that are shorter than the minimum always get extended.
            chance = EXTEND_CHANCE if None not in near else 1
            # The new cell gets the same color as its streak. None stays None (the dimmer shade),
            # otherwise born is set far enough back to get the normal shade from the start.
            born = None if beside[1] is None else self.ticks - self.leader_end
        else:
            chance, born = START_CHANCE, None
        return (choice(GLYPHS), born) if random() < chance else None

    def paint(self, canvas):
        """Draw the grid into the current frame."""
        new_chars, new_shades = canvas.new_chars, canvas.new_shades
        cols = self.cols
        now = self.ticks
        head, leader, normal = self.shades
        slide_shade = self.slide_shade
        head_end, leader_end = self.head_end, self.leader_end
        for x, column in enumerate(self.cells):
            i = x
            for cell in column:
                if cell is not None:
                    glyph, born = cell
                    new_chars[i] = glyph
                    if born is None:            # From a streak started by a slider
                        new_shades[i] = slide_shade
                    else:                       # All others get their shade by age
                        age = now - born
                        new_shades[i] = (head if age < head_end
                                         else leader if age < leader_end else normal)
                i += cols                       # One cell down
        # The cursor blocks go on top of the characters.
        for w in self.writers:
            if w.block and 0 <= w.y < self.rows:
                i = w.y * cols + w.x
                new_chars[i] = WRITER_CURSOR
                new_shades[i] = head

# Note: The colors work in a pretty unique way... Each cell stores when it was written,
#       and its shade is calculated from its age, every frame. Simple, but a bit wasteful.
#       Instead, the writers could recolor the last few characters they wrote.
#       But this saves maybe 10% of the Python cost, which is around 1% of the full cost,
#       so it is not worth the rework and added complexity.

# =================================================================================================
#  (8) 'System Failure' mode
# =================================================================================================

# An imitation of the 'system failure' at the end of The Matrix.
# The last mode's final picture freezes, and then dims from top left to bottom right,
# using an ordered dithering. This gets interrupted, the picture goes back to full brightness,
# and a message appears in the center of the screen. Just like in the movie.
# This is a one-off mode. After it is done, Show decides what comes next.

DITHER = ((0, 2),       # A 2x2 Bayer matrix for ordered dithering
          (3, 1))       # Delays a cell's dimming by 0-3 steps

class SystemFailure:
    """The 'system failure' mode, giving a movie-like 'failure' animation."""

    FREEZE = round(FAILURE_FREEZE * BASE_RATE)                  # Beats the freeze takes
    DRAIN = round(FAILURE_DRAIN * BASE_RATE)                    # Beats the dimming takes
    CLEARED = FREEZE + DRAIN + round(FAILURE_HOLD * BASE_RATE)  # Beats until the picture is gone
    LENGTH = CLEARED + round(FAILURE_LINGER * BASE_RATE)        # Beats until everything is over

    def __init__(self, animation):
        self.beats = 0      # Time since started
        # Draw the last mode's final picture again and save it.
        self.frozen = Canvas(animation.rows, animation.cols)
        animation.paint(self.frozen)

    def resize(self):
        """Drop the picture, because it no longer fits the screen."""
        self.frozen = None

    def beat(self):
        """Move one beat further."""
        self.beats += 1

    def over(self):
        """Return True if the 'system failure' is finished."""
        return self.beats >= self.LENGTH

    def paint(self, canvas):
        """Draw the picture and message into the current frame."""
        elapsed = self.beats - self.FREEZE      # Beats since the dimming began (negative before)
        if self.frozen and self.beats < self.CLEARED:
            canvas.new_chars[:] = self.frozen.new_chars
            canvas.new_shades[:] = self.frozen.new_shades
            if 0 <= elapsed < self.DRAIN:
                self.dim(canvas, elapsed)
        if elapsed >= self.DRAIN:
            width = len(FAILURE_TEXT)
            # Draw the message in a centered box. The border adds 2 rows and 2 columns.
            top, left = (canvas.rows - 3) // 2, (canvas.cols - width - 2) // 2
            canvas.put(top, left, "┌" + "─" * width + "┐", FAILURE_BORDER)
            canvas.put(top + 1, left, "│" + " " * width + "│", FAILURE_BORDER)
            canvas.put(top + 1, left + 1, FAILURE_TEXT, shade_index(FAILURE_SHADE, FAILURE_BOLD))
            canvas.put(top + 2, left, "└" + "─" * width + "┘", FAILURE_BORDER)

    def dim(self, canvas, elapsed):
        """Dim the picture in a wave from top left to bottom right, with a dithered edge."""
        cols, new_shades = canvas.cols, canvas.new_shades
        far = canvas.rows - 1 + (cols - 1) / CELL_SHAPE     # Distance to the bottom right corner
        sweep = FAILURE_SWEEP * BASE_RATE                   # Beats to reach 'far'
        for i, s in enumerate(new_shades):
            if s:
                y, x = divmod(i, cols)
                # Beats since the wave reached this cell (negative if it has not yet).
                since = elapsed - (y + x / CELL_SHAPE) / far * sweep
                # FAILURE_DIM only has normal shades, so remove BOLD here and add it back later.
                levels = FAILURE_DIM.get(s % BOLD)
                if since >= 0 and levels:
                    # Number of steps to dim. The dithering lets neighbors dim at different times.
                    step = int(since / FAILURE_DIM_STEP) - DITHER[y % 2][x % 2]
                    if step >= 0:       # Only if its delay is already over
                        # The shade for this step, at most the darkest, with BOLD added back.
                        new_shades[i] = levels[min(step, len(levels) - 1)] + s - s % BOLD

# =================================================================================================
#  (9) Terminal message mode
# =================================================================================================

# A little, configurable 'typing' mode. It mimics someone typing on a terminal,
# with a blinking cursor, variable typing speed per character and custom username support.
# Used to display the famous messages at the start of the Matrix movie,
# but it can print pretty much any text.
# This mode writes all of its messages from the settings in a row. The messages are called 'pages'.
# It can cycle, although that is not the most interesting use of this program.

def message_letters(text, waits, name):
    """Return a message as a list of letters and their waits, with the username filled in."""
    # The letters and waits of the name. Without a preset in NAMES, all waits are 0.
    name_text, name_waits = NAMES.get(name, (name, (0,) * len(name)))
    named = list(zip(name_text, name_waits))
    waits = iter(waits)
    pieces = text.split("{name}")
    letters = [(c, next(waits)) for c in pieces[0]]     # Pair each letter with its wait
    for piece in pieces[1:]:
        letters += named + [(c, next(waits)) for c in piece]
    return letters

class TerminalMessages:
    """The 'terminal message' mode, holding all pages with the start times of their letters."""

    def __init__(self, messages, name):
        self.beats = 0      # Time since started
        self.pages = []     # Start, text, letter times and cursor settings of each message
        t = 0.0             # Time in beats, added up over all messages
        for template, waits, new_settings in messages:
            style = {**MESSAGE_STYLE, **new_settings}   # The message overwrites the defaults
            start = round(t)    # When the page starts
            text = ""           # Its text so far, grows letter by letter
            times = []          # When each letter appears
            for c, wait in message_letters(template, waits, name):
                if text:        # The delay starts with the second letter
                    t += style["delay"] * BASE_RATE
                t += wait * BASE_RATE
                text += c
                times.append(round(t))      # Only rounded here, so the errors don't add up
            t += style["hold"] * BASE_RATE
            self.pages.append((start, text, times, style["cursor"],
                               round(style["blink"] * BASE_RATE)))
        self.length = round(t)      # Beats until everything is over

    def beat(self):
        """Move one beat further."""
        self.beats += 1

    def over(self):
        """Return True if all messages are finished."""
        return self.beats >= self.length

    def paint(self, canvas):
        """Draw the letters typed so far and the cursor into the current frame."""
        # Find the current page by counting how many after the first have already started.
        page = sum(1 for p in self.pages[1:] if p[0] <= self.beats)
        start, text, times, cursor, blink = self.pages[page]
        top, left = MESSAGE_MARGIN
        width = max(canvas.cols - 2 * left, 1)
        height = max(canvas.rows - 2 * top, 1)
        shade = shade_index(MESSAGE_SHADE, MESSAGE_BOLD)
        # Number of letters typed so far.
        typed = sum(1 for moment in times if moment <= self.beats)
        # Text that is too long for the screen continues on a new, empty one.
        screen = typed // width // height
        for i, c in enumerate(text[:typed]):
            line, col = divmod(i, width)        # Automatic line wrap
            if line // height == screen:        # Only the letters on this screen
                canvas.put(top + line % height, left + col, c, shade)
        # When the last letter was typed. The blinking starts over from there.
        last = times[typed - 1] if typed else start
        # Always on if 'blink' is 0, otherwise on and off for 'blink' beats each.
        if cursor and (not blink or (self.beats - last) % (2 * blink) < blink):
            line, col = divmod(typed, width)
            canvas.put(top + line % height, left + col, MESSAGE_CURSOR, shade)

# =================================================================================================
#  (10) The 'Show' - handles what is on the screen
# =================================================================================================

# 'Show' is the connector between the main loop and the different parts to run.
# It is basically an interface/adapter, but with its own logic and states.
# Main computes and sends info to Show, and Show figures out what should happen
# on screen, and calls the modes to do that.
#
# Only one part is on screen at a time: the messages, a 'system failure', or an animation
# (rain or write). Main calls beat() on every step of the base clock, which moves messages
# and 'system failures', and tick() on every step of the mode clock, which moves the animations.
# Both return True if they moved what is on screen, so main knows when to draw a new frame.

ANIMATIONS = {"rain": MatrixRain, "write": MatrixWrite}
KEY_MODES = {"r": "rain", "w": "write", "l": "loop", "t": "message"}

class Show:
    """The connector between the main loop and the modes. Decides what is on the screen."""

    def __init__(self, mode, text, name):
        self.scene = None           # The animation to play, "rain" or "write"
        self.animation = None       # The MatrixRain or MatrixWrite object, if it's on screen
        self.messages = None        # The TerminalMessages object, if it's on screen
        self.failure = None         # The SystemFailure object, if it's on screen
        self.mode = None            # The chosen mode: "rain", "write", "loop" or "message"
        self.beats = 0              # Beats of the base clock since program start
        self.size = None            # The screen size (rows, columns)
        self.deadline = None        # The beat at which loop mode ends its rain or write
        self.name = name            # The name for {name} in the messages
        self.with_messages = text   # True if loop mode also shows the messages (-t)
        self.start(mode)
        # With -t, rain and write mode show the messages once at the start.
        if text and mode in ANIMATIONS:
            self.start_messages()

    def start(self, mode):
        """Start a mode from the beginning (rain, write, loop or message)."""
        self.mode = mode
        self.deadline = None
        self.animation = None
        self.messages = None
        self.failure = None
        # Loop mode starts with rain. And message mode defaults to rain if there are no messages.
        self.scene = mode if mode in ANIMATIONS else "rain"
        if mode == "message" or mode == "loop" and self.with_messages:
            self.start_messages()

    def start_messages(self):
        """Start the messages, and stop everything else."""
        self.messages = TerminalMessages(MESSAGES, self.name) if MESSAGES else None
        self.animation = self.failure = None

    def resize(self, rows, cols):
        """Set the new screen size, and restart the animation to fit it."""
        self.size = (rows, cols)
        # Rain that is already running out counts as finished, so the next part starts.
        running_out = (self.scene == "rain" and self.animation is not None
                       and self.animation.flushing)
        self.animation = None       # tick() creates a new one with the new size
        if self.failure:
            self.failure.resize()
        if running_out:
            self.next_part()

    def beat(self):
        """Move one beat further. Return True if a new frame is needed."""
        self.beats += 1
        if self.messages:
            self.messages.beat()
            if self.messages.over():
                self.messages = None
                if self.mode == "message":
                    self.start_messages()
            return True
        if self.failure:
            self.failure.beat()
            if self.failure.over():
                self.next_part()
            return True
        # In loop mode, move on when the time for rain or write is up.
        if self.animation and self.deadline is not None and self.beats >= self.deadline:
            self.skip()
            # A 'system failure' needs a new frame, but rain that starts to run out does not.
            return bool(self.failure)
        return False

    def tick(self):
        """Move one tick further. Return True if a new frame is needed."""
        if self.messages or self.failure:
            return False        # Messages and 'system failures' only move in beat()
        if self.animation is None:
            self.animation = ANIMATIONS[self.scene](*self.size)
            # None means this part just started. After a resize, the old deadline still counts.
            if self.mode == "loop" and self.deadline is None:
                seconds = LOOP_RAIN if self.scene == "rain" else LOOP_WRITE
                self.deadline = self.beats + round(seconds * BASE_RATE)
        self.animation.step()
        if self.scene == "rain" and self.animation.flushing and self.animation.empty():
            self.next_part()
        return True

    def paint(self, canvas):
        """Draw what is on the screen now."""
        if self.messages:
            self.messages.paint(canvas)
        elif self.failure:
            self.failure.paint(canvas)
        elif self.animation:
            self.animation.paint(canvas)

    def skip(self):
        """Skip to loop mode's next part. Rain runs out first, write ends in a 'system failure'."""
        if self.messages:
            self.messages = None        # Rain is next
        elif self.failure:
            self.next_part()            # Rain is next, with -t the messages first
        elif self.animation:
            self.deadline = None        # Otherwise beat() would skip again right away
            if self.scene == "write":
                self.fail()
            elif self.animation.flushing:
                self.next_part()        # The rain is already running out, so cut it short
            else:
                self.animation.flushing = True

    def fail(self):
        """End the animation with a 'system failure'."""
        self.failure = SystemFailure(self.animation)        # Saves its final picture
        self.animation = None

    def next_part(self):
        """End the current part. Loop mode goes on to the next one, all other modes start over."""
        self.animation = self.failure = self.deadline = None
        if self.mode == "loop":
            if self.scene == "write":
                self.scene = "rain"
                if self.with_messages:
                    self.start_messages()
            elif self.scene == "rain":
                self.scene = "write"

    def key(self, k):
        """Handle the keys r, w, l, t, f, s and space. Return the new mode if one was started."""
        k = chr(k).lower()      # Turn the key code into a lowercase letter
        running = self.animation
        if k in KEY_MODES:
            self.start(KEY_MODES[k])
            return KEY_MODES[k]
        elif self.mode == "loop":
            if k == " ":
                self.skip()
        # f and s only work outside of loop mode.
        elif k == "f" and running and self.scene == "rain":
            self.animation.flushing = True
        elif k == "s" and running:
            self.fail()

# =================================================================================================
#  (11) Command line argument handler
# =================================================================================================

# Used once at the start of the program, to handle the optional arguments.
# On bad input, it stops the program and gives a message.

def glyph_pool(sets, extra=""):
    """Return all characters of the chosen sets as one list, to put into GLYPHS."""
    return list("".join(extra if letter == EXTRA_SET else GLYPH_SETS[letter] for letter in sets))

def usable(c):
    """Return True if a character is usable: printable, no space, no lone accent, half-width."""
    return (c.isprintable() and c != " " and not unicodedata.category(c).startswith("M")
            and unicodedata.east_asian_width(c) not in ("W", "F"))

# Printed as the last part of -h/--help.
KEY_LEGEND = """\
key legend:
  r, w, l, t  starts rain, write, loop or message mode
  f           (in rain) stops new streaks until screen emptied, then restarts
  s           (in rain or write) does a 'system failure', then restarts
  space       (in loop) continues with next part
  1-9, 0      changes colors with 1 to 0, after pressing n it sets the speeds
  n           switches the digits to pick speeds or colors
  + -         increases and decreases speed
  b           switches between default and black background
  q           quits (Ctrl-C works too)"""

# Printed by -v/--version.
VERSION_TEXT = f"""\
yatmatrix {__version__}
Copyright (C) 2027 Joshua von den Hoff
License GPLv3+: GNU GPL version 3 or later <https://gnu.org/licenses/gpl.html>
This is free software: you are free to change and redistribute it under the
terms of the license. There is NO WARRANTY, to the extent permitted by law."""

def options():
    """Read and check the command line options. Wrong ones stop the program with a message."""
    ap = argparse.ArgumentParser(
        description="Matrix digital rain in the terminal, with many details and fun effects.",
        epilog=KEY_LEGEND,                                      # Printed after the options
        formatter_class=argparse.RawDescriptionHelpFormatter)   # Raw keeps the key legend's format

    levels = len(SPEED_RATES)
    ap.add_argument("-s", "--speed", type=int, choices=range(1, levels + 1),
                    default=DEFAULT_SPEED, metavar="LEVEL",
                    help=f"speed level 1-{levels}: {SPEED_RATES[0]}-{SPEED_RATES[-1]}"
                         f" ticks a second (default {DEFAULT_SPEED})")
    ap.add_argument("-m", "--mode", type=str.lower, choices=KEY_MODES.values(),
                    default=DEFAULT_MODE, metavar="MODE",
                    help=f"modes: {', '.join(KEY_MODES.values())} (default {DEFAULT_MODE})")
    ap.add_argument("-g", "--glyphs", metavar="SETS",
                    help="glyph sets: K katakana, L latin, G greek, C cyrillic, D digits, "
                         f"S symbols, {EXTRA_SET} extra set; a letter twice counts twice")
    ap.add_argument("-e", "--extra", metavar="CHARS",
                    help="extra glyphs of your own, each one cell wide. "
                         f"Can be used alone, or added to -g/--glyphs with {EXTRA_SET}")
    presets = ", ".join(f"{name} (-g {sets}" + (f" -e {extra})" if extra else ")")
                        for name, (sets, extra) in PRESETS.items())
    ap.add_argument("-p", "--preset", type=str.lower, choices=PRESETS, metavar="PRESET",
                    help=f"glyph preset: {presets} (default {DEFAULT_PRESET})")
    ap.add_argument("-c", "--color", type=str.lower, choices=HUES, default=DEFAULT_HUE,
                    metavar="COLOR", help=f"the color: {', '.join(HUES)} (default {DEFAULT_HUE})")
    ap.add_argument("-b", "--back", action="store_true", help="a black background")
    ap.add_argument("-n", "--name", default=DEFAULT_NAME,
                    help=f"the name in the messages (default {DEFAULT_NAME})")
    ap.add_argument("-t", "--text", action="store_true",
                    help="the terminal messages at the start, and in every round of the loop")
    ap.add_argument("-v", "--version", action="version", version=VERSION_TEXT,
                    help="show the version and license, and exit")
    args = ap.parse_args()

    def unusable(chars, spaces=False):
        """Return all characters that are not usable. Spaces are fine if spaces is True."""
        return "".join(c for c in chars if not (usable(c) or (spaces and c == " ")))

    if args.glyphs is None and args.extra is None:
        sets, extra = PRESETS[args.preset or DEFAULT_PRESET]
    elif args.preset:
        ap.error("argument -p/--preset: not allowed with -g/--glyphs or -e/--extra")
    else:
        # Without -g, the extra set is the only one. With it, lowercase letters work too.
        sets = EXTRA_SET if args.glyphs is None else args.glyphs.upper()
        # Merge letters that come in two parts (like 'é') into one character.
        extra = unicodedata.normalize("NFC", args.extra or "")
        if len(extra) > MAX_EXTRA:
            ap.error(f"argument -e/--extra: too many characters: {len(extra)} "
                     f"(at most {MAX_EXTRA})")
        bad_chars = unusable(extra)
        if bad_chars:
            ap.error(f"argument -e/--extra: unusable characters: {bad_chars!r}")
        unknown = "".join(c for c in sets if c not in GLYPH_SETS and c != EXTRA_SET)
        if unknown:
            ap.error(f"argument -g/--glyphs: unknown sets: {unknown!r}")
        if args.extra is None and EXTRA_SET in sets:
            ap.error("argument -g/--glyphs: extra set needs characters from -e/--extra")
        if args.extra is not None and EXTRA_SET not in sets:
            ap.error("argument -e/--extra: never used, add extra set to -g/--glyphs")
    args.pool = glyph_pool(sets, extra)

    if not args.pool:
        ap.error("no glyphs to use")
    # Same as for the extra set.
    args.name = unicodedata.normalize("NFC", args.name)
    if not args.name.strip():
        ap.error("argument -n/--name: name is empty")
    if len(args.name) > MAX_NAME:
        ap.error(f"argument -n/--name: too many characters: {len(args.name)} (at most {MAX_NAME})")
    bad_chars = unusable(args.name, spaces=True)
    if bad_chars:
        ap.error(f"argument -n/--name: unusable characters: {bad_chars!r}")
    return args

# =================================================================================================
#  (12) Main function and entry point
# =================================================================================================

# The full program runs in three parts:
# Setup:
# - Read the options
# - Save the terminal's settings
# - Create the Show object
# - Switch the terminal to raw mode and the alternate screen
# Main loop:
# ┌─> 1. Check the window size, and resize everything if it changed
# │   2. Move everything one step further if a clock is due
# │   3. If needed, draw a new frame and send the changes
# └── 4. Wait until the next clock is due, and handle key presses in the meantime
# End:
# - Give the terminal its old settings back, even after a crash or a termination

def terminal_size():
    """Return the terminal size, but at least 2x2, since smaller ones can crash some math."""
    s = os.get_terminal_size(sys.stdout.fileno())
    return max(s.lines, 2), max(s.columns, 2)

def next_time(due, period, now):
    """Return when a clock is due next. If it has fallen behind, count from now instead."""
    due += period
    return due if due >= now else now + period

def main():
    """Set everything up, run until stopped, and clean up. Return the exit code."""
    args = options()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        sys.exit(f"{os.path.basename(sys.argv[0])}: run it in a terminal")

    speed = args.speed
    hue = args.color
    custom_back = args.back
    hues = list(HUES)
    # [:] changes the shared lists themselves. A plain = would only create local ones.
    GLYPHS[:] = args.pool
    CODES[:] = color_codes(HUES[hue], custom_back)
    fd = sys.stdin.fileno()
    out = sys.stdout.buffer
    old_settings = termios.tcgetattr(fd)        # Restored at the end

    def send(s):
        """Send a string to the terminal."""
        out.write(s.encode())
        out.flush()

    # When terminated from outside, exit normally, so that 'finally' can clean up.
    def bail(signum, _):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, bail)
    signal.signal(signal.SIGHUP, bail)

    # *drumroll* Start the show! Or create it rather.
    show = Show(args.mode, text=args.text, name=args.name)

    try:
        tty.setraw(fd)      # Keys arrive right away and don't show up on screen
        send(ENTER)

        period = 1 / SPEED_RATES[speed - 1]             # Seconds per tick at the current speed
        size = None                                     # Screen size, set in the first round
        canvas = None                                   # Canvas object, set in the first round
        recolor = None                                  # Recolor object, if one is running
        color_digits = True                             # True if digits pick colors, not speeds
        notice = ""                                     # Text of the notification
        notice_left = 0                                 # Beats left to show it
        notice_beats = round(NOTICE_TIME * BASE_RATE)   # Beats it is shown in total
        clearing = ""                                   # Clears the screen with the next frame
        next_tick = next_beat = time.monotonic()        # When each clock is due next

        while True:
            current = terminal_size()
            if current != size:
                size, canvas = current, Canvas(*current)
                clearing = blank(*current, custom_back)
                show.resize(*current)
                # A running recolor no longer fits the screen, so finish it at once.
                if recolor:
                    recolor = None
                    CODES[:] = color_codes(HUES[hue], custom_back)
            now = time.monotonic()
            # Only draw if something on screen moved.
            draw = False
            if now >= next_beat:
                if show.beat():
                    draw = True
                if recolor:
                    recolor.beat()
                if notice_left:
                    notice_left -= 1
                next_beat = next_time(next_beat, BEAT, now)
            if now >= next_tick:
                if show.tick():
                    draw = True
                next_tick = next_time(next_tick, period, now)
            if draw:
                show.paint(canvas)
                if notice_left and len(notice) <= canvas.cols:
                    # BOLD is also the position of the notice's color in CODES.
                    canvas.put(canvas.rows - 1, 0, notice, BOLD)
                if recolor:
                    if recolor.over():
                        recolor.finish(canvas)
                        recolor = None
                    else:
                        recolor.paint(canvas)
                update = clearing + canvas.diff()
                clearing = ""
                if update:
                    send(SYNC_ON + update + SYNC_OFF)

            # Wait until the next clock is due, and handle key presses in the meantime.
            while True:
                wait = min(next_tick, next_beat) - time.monotonic()
                # Check wait first, as select does not handle negative numbers.
                if wait <= 0 or not select.select([fd], [], [], wait)[0]:
                    break
                data = os.read(fd, 1)
                # No data means the terminal is gone.
                if not data:
                    return 0
                # Drop all other bytes. Special keys send several, and held keys pile up.
                termios.tcflush(fd, termios.TCIFLUSH)
                k = data[0]
                # Ctrl-C is a normal key in raw mode. 130 is its usual exit code.
                if k == 3:
                    return 130
                if k in b"qQ":
                    return 0
                # Switch the digits between colors and speeds.
                if k in b"nN":
                    color_digits = not color_digits
                    notice = "[0-9: colors]" if color_digits else "[0-9: speeds]"
                    notice_left = notice_beats
                # Color change with digits, 0 is the tenth color.
                elif k in b"0123456789" and color_digits:
                    n = b"1234567890".index(k)
                    if n < len(hues):
                        notice, notice_left = f"[color: {hues[n]}]", notice_beats
                        if hues[n] != hue:
                            if recolor:
                                recolor.finish(canvas)
                            hue = hues[n]
                            recolor = Recolor(canvas, color_codes(HUES[hue], custom_back))
                # Speed change with +, - or digits, 0 is level 10.
                elif k in b"+-0123456789":
                    if k in b"+-":
                        speed += 1 if k == ord("+") else -1
                    else:
                        speed = k - ord("0") or 10
                    speed = max(1, min(len(SPEED_RATES), speed))
                    period = 1 / SPEED_RATES[speed - 1]
                    notice, notice_left = f"[speed: {speed}]", notice_beats
                # Background change.
                elif k in b"bB":
                    if recolor:
                        recolor.finish(canvas)
                    custom_back = not custom_back
                    recolor = Recolor(canvas, color_codes(HUES[hue], custom_back),
                                      background=True)
                    notice, notice_left = (f"[back: {'black' if custom_back else 'default'}]",
                                           notice_beats)
                # Show handles all other keys.
                else:
                    started = show.key(k)
                    if started:
                        notice, notice_left = f"[mode: {started}]", notice_beats
    # An interrupt from outside, for example with kill -INT.
    except KeyboardInterrupt:
        return 130

    finally:
        # Restore the terminal's settings.
        try:
            send(LEAVE)
            termios.tcflush(fd, termios.TCIFLUSH)
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        # If the terminal is already gone.
        except (OSError, termios.error):
            pass

# Program entry point. sys.exit sends the exit code back.
if __name__ == "__main__":
    sys.exit(main())

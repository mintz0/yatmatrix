# yatmatrix

**Yet another terminal matrix.** The 'digital rain' from The Matrix in your terminal, in 256 colors with lovingly hand-tuned details, fun extra effects and one or two secrets from the movie!

![Rain mode in fullscreen, all glyphs](clips/banner.avif)

## Install

This program only requires:
- A Unix-like system
- a terminal with 256 colors
- Python >= 3.7
- (optionally) a CJK font

All methods assume you have `~/.local/bin/` and it is in your `PATH`.

### Using curl

```sh
curl -L -o ~/.local/bin/yatmatrix \
  https://github.com/mintz0/yatmatrix/releases/latest/download/yatmatrix.py
chmod +x ~/.local/bin/yatmatrix
```

### Using git clone

```sh
git clone https://github.com/mintz0/yatmatrix.git
cd yatmatrix
ln -s "$PWD/yatmatrix.py" ~/.local/bin/yatmatrix
```

### Using pipx

```sh
pipx install git+https://github.com/mintz0/yatmatrix
```

## Features

### Two main modes

**Rain** and **write**. Rain is the classic mode, a downpour of glyphs. Write is a more static, shifting and writing focused one. By default they take turns, with a timer.

![Rain mode and write mode](clips/modes.avif)

### Extra animations

**Terminal messages** and **'System failure'**, for fans of the first movie. The messages of course come from the beginning of the movie, while the 'System failure' is from the final scene.

![Terminal message and 'System failure' example](clips/extras.avif)

### Colors

The program can use the terminal's default background color, or draw all characters with an opaque black. It also has a total of 10 different character colorsets to choose from.
Both can also be changed live. The change spreads over the screen bit by bit, which also keeps the CPU cost low.

![Recoloring example for background and characters](clips/recolor.avif)

There are 5 classic colors: green, cyan, magenta, red and yellow. And 5 more fancy alternatives: phosphor, aurora, synthwave, fire and gold.

![All 10 choosable colors](clips/colors.avif)

## Example usage

```sh
# For a standard digital rain, using ASCII characters only.
yatmatrix -m rain

# For the full experience: black background, terminal messages,
# and all glyphs, cycling through all modes.
yatmatrix -btp modern

# Like the first command, but using the 'decaying' phosphor color
# and using braille symbols
yatmatrix -m rain -c phosphor -e '⡇⡏⡗⡞⡟⡧⡯⡷⡼⡽⡾⡿⢧⢯⢳⢷⢸⢹⢺⢻⢼⢽⢾⢿⣇⣏⣗⣞⣟⣧⣯⣳⣷⣸⣹⣺⣻⣼⣽⣾⣿'
```

Note that the `modern` characters need a font with Japanese characters.

## Options

| Option | What it does | Default |
|---|---|---|
| `-m`, `--mode` | `rain`, `write`, `loop` or `message` | `loop` |
| `-s`, `--speed` | Speed level `1` to `10`, which is 15 to 60 ticks a second | `4` |
| `-c`, `--color` | `green`, `cyan`, `magenta`, `red`, `yellow`, `phosphor`, `aurora`, `synthwave`, `fire` or `gold` | `green` |
| `-b`, `--back` | A black background | off |
| `-p`, `--preset` | Glyph preset: `classic` (`-g LDS`), `modern` (`-g KKLGCDS`) or `binary` (`-g E -e 01`) | `classic` |
| `-g`, `--glyphs` | Glyph sets: `K` katakana, `L` latin, `G` greek, `C` cyrillic, `D` digits, `S` symbols, `E` your own. A letter twice counts twice | |
| `-e`, `--extra` | Glyphs of your own, each one cell wide. Used alone, or added to `-g` with `E` | |
| `-t`, `--text` | The terminal messages at the start, and in every round of the loop | off |
| `-n`, `--name` | The name in the messages | `Neo` |
| `-v`, `--version` | Show the version and license | |
| `-h`, `--help` | Show the help | |

## Keys

| Key | What it does |
|---|---|
| `r` `w` `l` `t` | Start rain, write, loop or message mode |
| `space` | Continue with the next part (in loop) |
| `1` to `9`, `0` | Change the color, or the speed after pressing `n` |
| `n` | Switch the digits between colors and speeds |
| `+` `-` | Faster, slower |
| `b` | Switch between default and black background |
| `f` | Stop new streaks until the screen is empty, then restart (in rain) |
| `s` | 'System failure', then restart (in rain or write) |
| `q` | Quit (`Ctrl-C` works too) |

## About

As a huge fan of The Matrix and cmatrix, I wanted to take the 'digital rain' and create my own modern, detailed, fine-tuned and customizable interpretation of it, with minimal setup and maximal enjoyment.

My goal was to use more of what a terminal can do, by using 256 colors instead of the usual 16. Every somewhat recent terminal should support that, and this brings much more visual fidelity. One of the main ideas was bringing multiple streak layers, to simulate depth.

From this point on the project then got way out of hand. The number of features kept piling up. It now includes a second full mode, a loop that cycles through the modes, extra modes/animations, recoloring effects and so so many small things that took a truly unreasonable amount of tweaking for every single value until I was satisfied with it.
By the way, you can change all of these values to your own taste. They're at the top of yatmatrix.py, and everything is explained there.

Another subject I dived into was optimization.
Drawing in the terminal is always inefficient, so it was a balancing act of having this be a screensaver, not a stress-tester. That quickly turned into:
how efficient can I have this reasonably be? And the largest performance issue was definitely the amount of instructions sent to the terminal. So after many, many hours of testing, this program uses its own way of drawing, using color grouped writing for efficiency. That takes far fewer instructions and keeps it smooth, even with a lot going on.

This has been an absolute passion project of mine for the last few months now, and I can keep on rambling about it, but it's definitely too much already for an overview here.
All in all, I hope this program can bring some joy to you and you can enjoy it as much as I enjoyed creating (and finally finishing!) it.
Have fun!

### Credits

This project is heavily inspired by the amazing [cmatrix](https://github.com/abishekvashok/cmatrix) (the original one), [unimatrix](https://github.com/will8211/unimatrix) (a more featured alternative, also in Python) and [xmatrix](https://www.jwz.org/xscreensaver/) (which the 'write' mode and cycling ideas came from).

## AI disclosure

AI was used as a tool throughout the development, to help clean up, standardize and optimize the code. It also helped to fix the math, correct edge cases, squash bugs, do a *lot* of testing... and speed up other time-consuming stuff.

All ideas, logic and decisions are my own. I carefully took apart and analyzed every change suggested by AI before I implemented anything.

## License

This is free software under the [GPL-3.0-or-later](LICENSE). You are free to change and redistribute it under the license.
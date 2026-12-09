#!/bin/bash
# A mock Claude Code screen for judging a profile: bold headings (Terminal's bold colour),
# code in Claude Code's default code colour, diffs, dim text, italics, look-alike glyphs
# and the 16 ANSI colours. The window's label is printed last so it never scrolls away.
E=$'\e'; B="$E[1m"; R="$E[0m"; DIM="$E[2m"; CODE="$E[38;2;177;185;249m"; GRAY="$E[38;2;153;153;153m"
clear
printf "❯ Which of the two layouts should the guide use? I lean toward…\n\n"
printf "  - ${B}One page per topic:${R} see ${CODE}docs/topics/index.md${R}.\n"
printf "  - ${B}One long page:${R} easier to search, harder to link.\n\n"
printf "${B}Question 2: where the examples live${R}\n\n"
printf "Each example stays beside the page that uses it, edited in place.\n"
printf "${E}[3mItalic: the review would decide which layout suits us.${R}\n\n"
printf "${E}[48;2;61;1;0m- old line removed${R}\n${E}[48;2;2;40;0m+ new line added${R}\n\n"
printf "${GRAY}ctx 45%%  5h 16%%  7d 71%%${R}   ${DIM}dimmed text${R}\n\n"
printf "0O oO 1lI| rn m  {}[]() => != <= -> ===  ─│╭╮ ⏺ ✳ ↓ …\n"
for i in 0 1 2 3 4 5 6 7; do printf "$E[4${i}m  $R"; done; printf "  "
for i in 0 1 2 3 4 5 6 7; do printf "$E[3${i}m■$R"; done; printf " "
for i in 0 1 2 3 4 5 6 7; do printf "$E[9${i}m■$R"; done; printf "\n"
printf "\n${E}[7m %s ${R}" "$1"

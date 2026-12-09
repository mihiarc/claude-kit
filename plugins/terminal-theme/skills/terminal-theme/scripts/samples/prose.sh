#!/bin/bash
# Paragraphs wrapped to the window, the way a long Claude reply reads. Use it to judge
# letter height, weight and line spacing, which short sample lines hide.
E=$'\e'; B="$E[1m"; R="$E[0m"; CODE="$E[38;2;177;185;249m"
W=$(( $(tput cols) - 2 ))
wrap() { fold -s -w "$W"; }
clear
printf "%s\n\n" "The team agreed to keep one list of terms and link to it from every page that uses them. Before that, each guide carried its own definitions, so the same word could mean two things depending on where a reader first met it." | wrap
printf "${B}One page per topic:${R} %s\n\n" "Everything about one subject sits in one place, which suits readers who arrive from a search. The owner is clear, and each page can change without touching the rest." | wrap
printf "${B}One long page:${R} %s\n\n" "Shared background gets one home, and readers who want the whole picture can read straight through. Comparisons across topics fit naturally, but links into the middle are harder to keep stable." | wrap
printf "%s ${CODE}%s${R} %s\n" "To compare them as we go, each new page could note which layout it fits more naturally. The tally, kept in" "docs/layout-notes.md" ", would show which approach suits us after the first few pages." | wrap
printf "\n${E}[7m %s ${R}" "$1"

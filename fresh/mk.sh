#!/bin/sh
# builds ./triad (or $1); removes the old binary first so a failed build can never be run by mistake
cd "$(dirname "$0")" && o=${1:-triad} && rm -f "$o" && g++ -O3 -march=native -std=c++20 -Wall -Wno-unused -Wno-misleading-indentation -o "$o" $DEF triad.cpp

CXX ?= g++
CXXFLAGS ?= -O2 -march=native -std=c++20 -Wall -Wno-sign-compare -Wno-misleading-indentation

bin/elf: src/elf.cpp
	mkdir -p bin && $(CXX) $(CXXFLAGS) -o $@ $<

.PHONY: test
test: bin/elf
	python3 -m tests.test_core
	python3 experiments/sched_check.py --tries 64

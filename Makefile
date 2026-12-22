CXX ?= g++
CXXFLAGS ?= -O2 -march=native -std=c++20 -Wall -Wno-sign-compare -Wno-misleading-indentation

all: bin/elf bin/mitm bin/hidden bin/rank bin/swap bin/tri

bin/elf: src/elf.cpp
	mkdir -p bin && $(CXX) $(CXXFLAGS) -o $@ $<

bin/mitm: src/mitm.cpp
	mkdir -p bin && $(CXX) $(CXXFLAGS) -o $@ $<

.PHONY: all test bounds
# lower-bound study, see docs/BOUNDS.md
FM = $(CXX) -O3 -march=native -fopenmp -std=c++20 -w
bounds: src/firstmoment.cpp src/exactmin.cpp
	mkdir -p bin runs
	$(FM) -o bin/firstmoment src/firstmoment.cpp
	$(FM) -DML=52 -o bin/firstmoment48 src/firstmoment.cpp
	$(FM) -DDUMPDAG -o bin/firstmoment_dump src/firstmoment.cpp
	$(FM) -DML=52 -DDUMPDAG -o bin/firstmoment48_dump src/firstmoment.cpp
	$(CXX) -O3 -march=native -w -o bin/exactmin src/exactmin.cpp

test: bin/elf
	python3 -m tests.test_core
	python3 experiments/sched_check.py --tries 64

bin/hidden: src/hidden.cpp
	mkdir -p bin && $(CXX) $(CXXFLAGS) -o $@ $<

bin/rank: src/rank.cpp src/mitm.cpp
	mkdir -p bin && $(CXX) $(CXXFLAGS) -o $@ src/rank.cpp

bin/swap: src/swap.cpp src/elf.cpp
	mkdir -p bin && $(CXX) $(CXXFLAGS) -o $@ src/swap.cpp

bin/tri: src/tri.cpp src/elf.cpp
	mkdir -p bin && $(CXX) -O3 -march=native -std=c++20 -w -o $@ src/tri.cpp   # needs AVX-512

# escape annealer (exp 23): the public triwalk.cpp (goodpjw2008/santa-2026-dag-lns-programs, not committed) + our patch
TRIWALK ?= data/raw/santa-2026-dag-lns-programs/triwalk.cpp
bin/melt: $(TRIWALK) src/melt.patch
	mkdir -p bin runs && patch -s -o runs/melt.cpp $(TRIWALK) src/melt.patch && $(CXX) -O3 -march=native -std=c++20 -w -o $@ runs/melt.cpp

.PHONY: test
test: build/test-presentation
	./build/test-presentation

build/test-presentation: tests/presentation.cpp shell/presentation.hpp
	mkdir -p build
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++17 -Wall -Wextra -Wpedantic -I. $< $(LDFLAGS) -o $@

ARCH ?= x86_64

.PHONY: image run smoke
image:
	bash image/build.sh "$(ARCH)"

run:
	bash image/run.sh "$(ARCH)"

smoke:
	python3 tests/boot.py "$(ARCH)"

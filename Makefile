.PHONY: test
test: build/test-presentation
	./build/test-presentation

build/test-presentation: tests/presentation.cpp shell/presentation.hpp
	mkdir -p build
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++17 -Wall -Wextra -Wpedantic -I. $< $(LDFLAGS) -o $@

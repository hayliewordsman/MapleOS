.PHONY: test
test: build/test-presentation
	./build/test-presentation
	python3 tests/deployments.py
	python3 tests/release_tools.py
	python3 tests/branding.py
	python3 tests/alpha.py
	python3 tests/remote_policy.py
	python3 tests/signed_updates.py
	python3 tests/tasks.py
	python3 tests/office_suite.py
	python3 tests/devices.py
	python3 tests/ethernet.py
	python3 tests/mail_transports.py
	python3 tests/provider_checks.py
	python3 tests/keyboard_policy.py
	python3 tests/session_supervisor.py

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

VERSION ?= 0.3-dev
PROFILE ?= desktop
SESSION = python3 image/session/vm.py --arch "$(ARCH)"

.PHONY: session-image session-activate session-run session-rollback session-recovery
session-image:
	bash image/session/build.sh "$(ARCH)" "$(VERSION)"

session-activate:
	$(SESSION) activate "$(VERSION)"

session-run:
	$(SESSION) run --profile "$(PROFILE)"

session-rollback:
	$(SESSION) rollback

session-recovery:
	$(SESSION) run --recovery --profile "$(PROFILE)"

.PHONY: docking-test atomic-image restart-test
restart-test:
	sh tests/session-restart.sh

docking-test:
	sh tests/docking.sh

atomic-image:
	podman build -f image/atomic/Containerfile -t localhost/maplos:candidate .

.PHONY: session-build music-test android-test notes-test
notes-test:
	python3 tests/notes.py

session-build: test
	sh image/atomic/package.sh

music-test:
	python3 tests/music.py

android-test:
	python3 tests/android.py $(ANDROID_PACKAGES)

.PHONY: frame-test
frame-test:
	python3 tests/wine_frame.py

.PHONY: atomic-installer
atomic-installer:
	sh image/installer/build.sh

.PHONY: tablet-test
tablet-test:
	sh tests/docking.sh tablet

.PHONY: keyboard-test
keyboard-test:
	sh tests/docking.sh keyboard

.PHONY: fields-test
fields-test:
	sh tests/docking.sh fields

.PHONY: sym-test
sym-test:
	sh tests/docking.sh sym

.PHONY: apps-test
apps-test:
	dbus-run-session -- sh tests/docking.sh apps

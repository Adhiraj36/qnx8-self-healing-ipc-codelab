# Module 3: sensor -> controller -> actuator.   make [ARCH=aarch64le|x86_64]
ARCH   ?= aarch64le
CC      = qcc -Vgcc_nto$(ARCH)
CFLAGS  = -O2 -Wall -Wextra -Werror
PROGS   = sensor controller actuator

all: $(PROGS:%=build/%)

build/%: %.c pipeline.h
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -rf build

.PHONY: all clean

# Module 2: one program, two processes.   make [ARCH=aarch64le|x86_64]
ARCH   ?= aarch64le
CC      = qcc -Vgcc_nto$(ARCH)
CFLAGS  = -O2 -Wall -Wextra -Werror

all: build/hello_ipc

build/hello_ipc: hello_ipc.c
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -rf build

.PHONY: all clean

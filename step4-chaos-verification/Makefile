# Module 5: step 2's pipeline + the chaos fault injector.   make [ARCH=aarch64le|x86_64]
ARCH   ?= aarch64le
CC      = qcc -Vgcc_nto$(ARCH)
CFLAGS  = -O2 -Wall -Wextra -Werror -I$(STEP2)
STEP2   = ../step2-realtime-pipeline

all: build/sensor build/controller build/actuator build/chaos

build/%: $(STEP2)/%.c $(STEP2)/pipeline.h
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $<

build/chaos: chaos.c $(STEP2)/pipeline.h
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -rf build

.PHONY: all clean

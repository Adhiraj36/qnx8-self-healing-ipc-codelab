# Module 4: step 2's pipeline + hamwatch, plus QNX's own ham and hamctrl from the SDP.
#   make [ARCH=aarch64le|x86_64]       (needs the SDP environment: QNX_TARGET must be set)
ARCH   ?= aarch64le
CC      = qcc -Vgcc_nto$(ARCH)
CFLAGS  = -O2 -Wall -Wextra -Werror -I$(STEP2)
STEP2   = ../step2-realtime-pipeline
SDP     = $(QNX_TARGET)/$(ARCH)

all: build/sensor build/controller build/actuator build/hamwatch build/ham build/hamctrl build/libham.so.2

build/%: $(STEP2)/%.c $(STEP2)/pipeline.h
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $<

# libham.a is linked statically, so the VM needs no extra library for hamwatch itself.
build/hamwatch: hamwatch.c $(STEP2)/pipeline.h
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $< -Wl,-Bstatic -lham -Wl,-Bdynamic

# HAM isn't in the default VM image: ship it with our programs (hamctrl needs libham.so.2).
build/ham build/hamctrl:
	@mkdir -p build
	cp $(SDP)/usr/sbin/$(@F) $@
build/libham.so.2:
	@mkdir -p build
	cp $(SDP)/usr/lib/libham.so.2 $@

clean:
	rm -rf build

.PHONY: all clean

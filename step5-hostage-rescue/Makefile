# Module 6: a server that holds its client hostage, and QNX's server-monitor from the SDP.
#   make [ARCH=aarch64le|x86_64]       (needs the SDP environment: QNX_TARGET must be set)
ARCH   ?= aarch64le
CC      = qcc -Vgcc_nto$(ARCH)
CFLAGS  = -O2 -Wall -Wextra -Werror -I$(STEP2)
STEP2   = ../step2-realtime-pipeline
SDP     = $(QNX_TARGET)/$(ARCH)

all: build/holder build/client build/server-monitor

build/%: %.c $(STEP2)/pipeline.h
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $<

# server-monitor isn't in the default VM image: ship it with our programs.
build/server-monitor:
	@mkdir -p build
	cp $(SDP)/sbin/server-monitor $@

clean:
	rm -rf build

.PHONY: all clean

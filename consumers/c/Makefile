CC ?= gcc
CFLAGS ?= -std=c11 -Wall -Wextra -Werror -O2
LDFLAGS ?= -ldl

ROOT := ../..
OUT_DIR := $(ROOT)/target/consumers-c
BIN := $(OUT_DIR)/run
SO := $(ROOT)/target/release/libstoch_abi.so
VECTORS := $(ROOT)/crates/stoch-core/vectors.kv

.PHONY: all build test clean

all: build

build: $(BIN) $(SO)

$(BIN): run.c stoch_abi.h
	@mkdir -p $(OUT_DIR)
	$(CC) $(CFLAGS) -o $(BIN) run.c $(LDFLAGS)

$(SO):
	cd $(ROOT) && cargo build --release --offline -p stoch-abi

test: $(BIN) $(SO)
	$(BIN) --so $(SO) --vectors $(VECTORS)

clean:
	rm -rf $(OUT_DIR)

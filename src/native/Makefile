CC := gcc
BIN_DIR := bin

# Hardened production build flags (CIS / OpenSSF Compiler Hardening Guide)
HARDENED_CFLAGS := -O2 -std=c11 -Wall -Wextra -Wpedantic -Wconversion -Werror=format-security \
                   -fstack-protector-strong -D_FORTIFY_SOURCE=2 -fPIE \
                   -fcf-protection=full -fno-strict-overflow
HARDENED_LDFLAGS := -pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack

# Intentionally unhardened build strictly for local educational comparison
VULN_CFLAGS := -O0 -std=c11 -w -DVULNERABLE_BUILD -fno-stack-protector -U_FORTIFY_SOURCE -no-pie
VULN_LDFLAGS := -no-pie -Wl,-z,norelro -Wl,-z,execstack

.PHONY: all clean

all: $(BIN_DIR)/telemetry_parser_hardened $(BIN_DIR)/telemetry_parser_vuln

$(BIN_DIR):
	mkdir -p $(BIN_DIR)

$(BIN_DIR)/telemetry_parser_hardened: telemetry_parser.c | $(BIN_DIR)
	$(CC) $(HARDENED_CFLAGS) $< -o $@ $(HARDENED_LDFLAGS)
	chmod 0555 $@

$(BIN_DIR)/telemetry_parser_vuln: telemetry_parser.c | $(BIN_DIR)
	$(CC) $(VULN_CFLAGS) $< -o $@ $(VULN_LDFLAGS)
	chmod 0555 $@

clean:
	chmod -f 0755 $(BIN_DIR)/* 2>/dev/null || true
	rm -rf $(BIN_DIR)

/*
 * Aegis Telemetry Frame Parser (Educational Memory-Safety & Binary Hardening Target)
 * CYC386 Secure Software Design & Development - COMSATS University Islamabad
 * Authors: Shaharyar Khan (FA23-BCT-037), Kamal Shah (FA23-BCT-036)
 *
 * Dual-build target:
 *   1. VULNERABLE_BUILD (-DVULNERABLE_BUILD):
 *      Contains intentional, non-weaponized C memory safety defects reachable
 *      from web-submitted telemetry frames:
 *        (a) Stack buffer overflow via unbounded strcpy into 64-byte stack buffer
 *        (b) Format string defect via user-controlled tag passed to snprintf
 *        (c) 16-bit integer overflow in count * item_size calculation
 *   2. Default Hardened Build:
 *      Enforces strict bounds checks, constant format string specifiers,
 *      checked multiplication (__builtin_mul_overflow), input allowlisting,
 *      and explicit_bzero memory scrubbing. Compiled with PIE, Full RELRO,
 *      Stack Canaries, NX, and _FORTIFY_SOURCE=2.
 *
 * Input protocol (via stdin or argv[1]):
 *   MAGIC|COUNT|ITEM_SIZE|TAG|PAYLOAD
 *   Example valid frame: AEGIS1|4|16|sensor-alpha|0123456789abcdef
 */

#define _GNU_SOURCE
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define EXPECTED_MAGIC "AEGIS1"
#define MAX_INPUT_LINE 4096
#define MAX_FRAME_BYTES 1024
#define TAG_BUF_SIZE 64
#define PAYLOAD_BUF_SIZE 128

static int parse_u32(const char *s, uint32_t *out) {
    if (!s || *s == '\0') return -1;
    char *end = NULL;
    unsigned long val = strtoul(s, &end, 10);
    if (end == s || *end != '\0' || val > 0xFFFFFFFFUL) return -1;
    *out = (uint32_t)val;
    return 0;
}

#ifdef VULNERABLE_BUILD

/* Intentionally insecure parser for controlled local red-team demonstration. */
static int process_frame_vuln(char *line) {
    char *magic = strtok(line, "|");
    char *count_s = strtok(NULL, "|");
    char *size_s = strtok(NULL, "|");
    char *tag = strtok(NULL, "|");
    char *payload = strtok(NULL, "\n");

    if (!magic || !count_s || !size_s || !tag || !payload) {
        printf("{\"status\":\"error\",\"reason\":\"malformed_frame\"}\n");
        return 1;
    }

    if (strcmp(magic, EXPECTED_MAGIC) != 0) {
        printf("{\"status\":\"error\",\"reason\":\"bad_magic\"}\n");
        return 1;
    }

    /* Defect 1: Integer overflow via 16-bit truncation */
    uint16_t count = (uint16_t)atoi(count_s);
    uint16_t item_size = (uint16_t)atoi(size_s);
    uint16_t total_bytes = (uint16_t)(count * item_size);
    if (total_bytes > MAX_FRAME_BYTES) {
        printf("{\"status\":\"rejected\",\"reason\":\"frame_too_large\",\"computed_bytes\":%u}\n", total_bytes);
        return 2;
    }

    /* Defect 2: Format string vulnerability (user-controlled tag as format) */
    uint32_t stack_canary_marker = 0xDEADBEEFU;
    char formatted_tag[128];
    (void)stack_canary_marker;
    snprintf(formatted_tag, sizeof(formatted_tag), tag);

    /* Defect 3: Stack buffer overflow via unbounded strcpy */
    volatile uint32_t guard_flag = 0x41414141U;
    char payload_buf[64];
    strcpy(payload_buf, payload);

    int corrupted = (guard_flag != 0x41414141U) ? 1 : 0;
    printf("{\"status\":\"parsed_vuln\",\"build\":\"vulnerable\",\"tag\":\"%s\",\"computed_bytes\":%u,\"payload_len\":%zu,\"adjacent_guard_hex\":\"0x%08x\",\"memory_corrupted\":%s}\n",
           formatted_tag, (unsigned)total_bytes, strlen(payload_buf),
           (unsigned)guard_flag, corrupted ? "true" : "false");
    return corrupted ? 3 : 0;
}

#else

/* Hardened zero-trust telemetry parser */
static int is_safe_tag(const char *tag, size_t max_len) {
    size_t len = strnlen(tag, max_len + 1);
    if (len == 0 || len > max_len) return 0;
    for (size_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)tag[i];
        if (!(isalnum(c) || c == '-' || c == '_' || c == '.')) {
            return 0;
        }
    }
    return 1;
}

static int is_safe_payload(const char *payload, size_t max_len) {
    size_t len = strnlen(payload, max_len + 1);
    if (len == 0 || len > max_len) return 0;
    for (size_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)payload[i];
        if (!(isprint(c) && c != '"' && c != '\\' && c != '|' && c != '%')) {
            return 0;
        }
    }
    return 1;
}

static char *next_field(char **cursor, char delim) {
    if (!cursor || !*cursor) return NULL;
    char *start = *cursor;
    char *p = strchr(start, delim);
    if (p) {
        *p = '\0';
        *cursor = p + 1;
    } else {
        *cursor = NULL;
    }
    return start;
}

static int process_frame_hardened(char *line) {
    /* Strip trailing newline/CR safely */
    size_t line_len = strnlen(line, MAX_INPUT_LINE);
    while (line_len > 0 && (line[line_len - 1] == '\n' || line[line_len - 1] == '\r')) {
        line[--line_len] = '\0';
    }
    if (line_len == 0 || line_len >= MAX_INPUT_LINE - 1) {
        printf("{\"status\":\"rejected\",\"code\":\"INPUT_LENGTH_VIOLATION\",\"build\":\"hardened\"}\n");
        return 2;
    }

    char *cursor = line;
    char *magic = next_field(&cursor, '|');
    char *count_s = next_field(&cursor, '|');
    char *size_s = next_field(&cursor, '|');
    char *tag = next_field(&cursor, '|');
    char *payload = cursor;

    if (!magic || !count_s || !size_s || !tag || !payload) {
        printf("{\"status\":\"rejected\",\"code\":\"MALFORMED_FRAME\",\"build\":\"hardened\"}\n");
        return 2;
    }

    if (strncmp(magic, EXPECTED_MAGIC, sizeof(EXPECTED_MAGIC)) != 0) {
        printf("{\"status\":\"rejected\",\"code\":\"INVALID_MAGIC\",\"build\":\"hardened\"}\n");
        return 2;
    }

    /* Mitigation 1: Strict unsigned 32-bit parsing and overflow-checked multiply */
    uint32_t count = 0;
    uint32_t item_size = 0;
    if (parse_u32(count_s, &count) != 0 || parse_u32(size_s, &item_size) != 0) {
        printf("{\"status\":\"rejected\",\"code\":\"INVALID_NUMERIC_FIELD\",\"build\":\"hardened\"}\n");
        return 2;
    }
    if (count == 0 || item_size == 0) {
        printf("{\"status\":\"rejected\",\"code\":\"ZERO_DIMENSION\",\"build\":\"hardened\"}\n");
        return 2;
    }
    uint32_t total_bytes = 0;
    if (__builtin_mul_overflow(count, item_size, &total_bytes) || total_bytes > MAX_FRAME_BYTES) {
        printf("{\"status\":\"rejected\",\"code\":\"INTEGER_OVERFLOW_OR_LIMIT\",\"build\":\"hardened\"}\n");
        return 2;
    }

    /* Mitigation 2: Format string prevention via allowlist + constant specifier */
    if (!is_safe_tag(tag, TAG_BUF_SIZE - 1)) {
        printf("{\"status\":\"rejected\",\"code\":\"FORMAT_OR_INVALID_TAG\",\"build\":\"hardened\"}\n");
        return 2;
    }
    char formatted_tag[TAG_BUF_SIZE];
    memset(formatted_tag, 0, sizeof(formatted_tag));
    snprintf(formatted_tag, sizeof(formatted_tag), "%s", tag);

    /* Mitigation 3: Bounded copy preventing stack buffer overflow */
    if (!is_safe_payload(payload, PAYLOAD_BUF_SIZE - 1)) {
        printf("{\"status\":\"rejected\",\"code\":\"PAYLOAD_BOUNDS_OR_CHAR_VIOLATION\",\"build\":\"hardened\"}\n");
        return 2;
    }
    size_t payload_len = strnlen(payload, PAYLOAD_BUF_SIZE - 1);
    char payload_buf[PAYLOAD_BUF_SIZE];
    memset(payload_buf, 0, sizeof(payload_buf));
    memcpy(payload_buf, payload, payload_len);
    payload_buf[payload_len] = '\0';

    printf("{\"status\":\"accepted\",\"build\":\"hardened\",\"tag\":\"%s\",\"computed_bytes\":%u,\"payload_len\":%zu}\n",
           formatted_tag, total_bytes, payload_len);

    /* Mitigation 4: Scrub sensitive stack buffers before return */
    explicit_bzero(formatted_tag, sizeof(formatted_tag));
    explicit_bzero(payload_buf, sizeof(payload_buf));
    return 0;
}

#endif

int main(int argc, char **argv) {
    char input[MAX_INPUT_LINE];
    memset(input, 0, sizeof(input));

    if (argc >= 2) {
        size_t len = strnlen(argv[1], MAX_INPUT_LINE);
        if (len >= MAX_INPUT_LINE) {
            printf("{\"status\":\"rejected\",\"code\":\"ARG_TOO_LONG\"}\n");
            return 2;
        }
        memcpy(input, argv[1], len);
        input[len] = '\0';
    } else {
        if (!fgets(input, sizeof(input), stdin)) {
            printf("{\"status\":\"rejected\",\"code\":\"EMPTY_INPUT\"}\n");
            return 2;
        }
    }

#ifdef VULNERABLE_BUILD
    return process_frame_vuln(input);
#else
    return process_frame_hardened(input);
#endif
}

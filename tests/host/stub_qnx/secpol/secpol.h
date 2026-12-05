/*
 * tests/host/stub_qnx/secpol/secpol.h (T-11 step 3b; plan Q-P5 "R352 D"): a test-only stand-in for QNX's
 * secpol/secpol.h, first on the include path of tests/host/t11_spawn_host.c and nothing else. Declarations only, for
 * lab_spawn.h's __typeof__ of the functions it reaches through dlsym (the driver's dlsym stand-in gives its own);
 * SECPOL_INVALID_TYPE is the value QNX 8.0's header documents for "no type ID" (0xffffffffu).
 */
#ifndef T11_STUB_SECPOL_H
#define T11_STUB_SECPOL_H

#include <stdint.h>

typedef struct secpol_file_s secpol_file_t;

#define SECPOL_INVALID_TYPE 0xffffffffu
#define SECPOL_USE_AS_DEFAULT 0x1u

secpol_file_t *secpol_open(const char *path, uint32_t flags);
uint32_t secpol_resolve_name(secpol_file_t *handle, const char *name, uint32_t flags);

#endif /* T11_STUB_SECPOL_H */

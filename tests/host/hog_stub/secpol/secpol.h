/* Host stub (T-07 tests only, not QNX): the three libsecpol declarations target/runner/hog.c reaches through dlopen.
 * On the host dlopen("libsecpol.so.1") fails, so the hog prints type=? with its errno (the path a missing libsecpol
 * takes on the target too). */
#ifndef HOG_STUB_SECPOL_H
#define HOG_STUB_SECPOL_H
#include <stdint.h>
typedef struct secpol_file secpol_file_t;
#define SECPOL_USE_AS_DEFAULT 1u
secpol_file_t *secpol_open(const char *path, uint32_t flags);
uint32_t secpol_type_id(void);
const char *secpol_get_type_name(secpol_file_t *handle, uint32_t type_id);
#endif

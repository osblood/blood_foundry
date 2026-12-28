/* One call that does what the Rust `zstd::encode_all` does: a stream of unknown length, so the
   frame does not hold the content size, in one thread and without a checksum. */
#include <stddef.h>
#include "zstd.h"

size_t foundry_zstd_bound(size_t n) { return ZSTD_compressBound(n) + 64; }

/* The bytes written to `out`, or 0 when it failed (`out` too small, no memory, a bad level). */
size_t foundry_zstd_compress(const unsigned char *in, size_t n, unsigned char *out, size_t cap, int level) {
    ZSTD_CCtx *ctx = ZSTD_createCCtx();
    if (!ctx) return 0;
    ZSTD_inBuffer src = { in, n, 0 };
    ZSTD_outBuffer dst = { out, cap, 0 };
    size_t left = ZSTD_CCtx_setParameter(ctx, ZSTD_c_compressionLevel, level);
    while (!ZSTD_isError(left) && src.pos < src.size) {
        size_t before = src.pos + dst.pos;
        left = ZSTD_compressStream2(ctx, &dst, &src, ZSTD_e_continue);
        if (src.pos + dst.pos == before) break;
    }
    int ok = !ZSTD_isError(left) && src.pos == src.size;
    if (ok) {
        ZSTD_inBuffer none = { NULL, 0, 0 };
        do {
            left = ZSTD_compressStream2(ctx, &dst, &none, ZSTD_e_end);
        } while (!ZSTD_isError(left) && left != 0 && dst.pos < dst.size);
        ok = left == 0;
    }
    ZSTD_freeCCtx(ctx);
    return ok ? dst.pos : 0;
}

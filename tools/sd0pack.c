// SD0 packer, optimal parse. gcc -O2 -shared -o sd0pack.dll sd0pack.c   (see sd0.py for the format)
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8;
__declspec(dllexport) int sd0_pack(const u8 *d, int n, u8 *out) {
    int *head = malloc(65536 * 4 * 4), *prev = malloc((n + 1) * 4), *cost = malloc((n + 2) * 4), *len = malloc((n + 1) * 4), *arg = malloc((n + 1) * 4);
    short *ml = malloc((n + 1) * 2), *mo = malloc((n + 1) * 2); int i;
    memset(head, 255, 65536 * 4 * 4);
    for (i = 0; i < n; i++) {
        ml[i] = 0; mo[i] = 0; prev[i] = -1;
        if (i + 3 <= n) {
            unsigned h = (d[i] * 0x9E5F1u ^ d[i + 1] * 0x1F35u ^ d[i + 2] * 0x3u) & 0x3FFFF; int q = head[h], m = n - i < 271 ? n - i : 271, best = 0;
            while (q >= 0 && i - q <= 4095) {
                if (!best || d[q + best] == d[i + best]) { int l = 0; while (l < m && d[q + l] == d[i + l]) l++; if (l > best) { best = l; mo[i] = i - q; if (best == m) break; } }
                q = prev[q];
            }
            if (best >= 3) ml[i] = best;
            prev[i] = head[h]; head[h] = i;
        }
    }
    cost[n] = 0;
    // arg: 0 literal, -1 run of one byte, -2 plain run, else distance
    for (i = n - 1; i >= 0; i--) {
        int c = 9 + cost[i + 1], l = 1, a = 0, k, r = 1;
        while (r < 18 && i + r < n && d[i + r] == d[i]) r++;
        for (k = 3; k <= r; k++) if (17 + cost[i + k] < c) c = 17 + cost[i + k], l = k, a = -1;
        for (k = 3; k <= ml[i]; k++) { int w = k < 16 ? 17 : 25; if (w + cost[i + k] < c) c = w + cost[i + k], l = k, a = mo[i]; }
        for (k = 18; k <= 4113 && i + k <= n; k = k < 64 ? k + 1 : k * 2) if (17 + 8 * k + cost[i + k] < c) c = 17 + 8 * k + cost[i + k], l = k, a = -2;
        if (i + 1 < n && arg[i + 1] == -2 && len[i + 1] < 4113 && 8 + cost[i + 1] < c) c = 8 + cost[i + 1], l = len[i + 1] + 1, a = -2;
        cost[i] = c; len[i] = l; arg[i] = a;
    }
    int p = 12, f = 0, b = 8;
    for (i = 0; i < n; i += len[i]) {
        int l = len[i], a = arg[i];
        if (b == 8) { f = p++; out[f] = 0; b = 0; }
        if (a) out[f] |= 1 << b;
        b++;
        if (!a) out[p++] = d[i];
        else if (a == -1) { out[p++] = (l - 3) << 4 | 1; out[p++] = d[i]; }
        else if (a == -2) { int v = l - 18; out[p++] = (v & 15) << 4 | 2; out[p++] = v >> 4; memcpy(out + p, d + i, l); p += l; }
        else if (l < 16) { out[p++] = (a & 15) << 4 | l; out[p++] = a >> 4; }
        else { out[p++] = (a & 15) << 4; out[p++] = a >> 4; out[p++] = l - 16; }
    }
    while (p & 3) out[p++] = 0;
    free(head); free(prev); free(cost); free(len); free(arg); free(ml); free(mo); return p;
}
// Packs d[0..n) keeping the pieces ("tokens") of the original packed file p (unpacked size on) wherever the contents did not change, so that
// a patch holds only the changed text. map[i] = place of byte i in the original contents, -1 = new. Pieces come in groups of 8 behind a flag
// byte: after a change the count is brought back in step by splitting copies, so the packed bytes that follow are the original ones again.
typedef struct { int at, len, src, size, flag; } tok;   // place in the contents, length, place in p, bytes in p, flag bit
__declspec(dllexport) int sd0_splice(const u8 *d, int n, const u8 *p, int on, const int *map, u8 *out) {
    tok *T = malloc((on + 9) * sizeof(tok)); int *S = malloc((on + 1) * 4), nt = 0, o = 0, q = 12, i, k;
    for (i = 0; i <= on; i++) S[i] = -1;
    while (o < on) {
        int f = p[q++];
        for (k = 0; k < 8 && o < on; k++, f >>= 1) {
            tok t; t.at = o; t.src = q; t.flag = f & 1;
            if (!(f & 1)) t.len = t.size = 1;
            else { int c = p[q] & 15, v = p[q] >> 4 | p[q + 1] << 4; if (c == 2) t.len = v + 18, t.size = 2 + t.len; else if (c == 1) t.len = (p[q] >> 4) + 3, t.size = 2; else if (!c) t.len = p[q + 2] + 16, t.size = 3; else t.len = c, t.size = 2; }
            S[o] = nt; T[nt++] = t; q += t.size; o += t.len;
        }
    }
    int *head = malloc(0x40000 * 4), *prev = malloc((n + 1) * 4), *cost = malloc((n + 2) * 4), *len = malloc((n + 1) * 4), *arg = malloc((n + 1) * 4); short *ml = calloc(n + 1, 2), *mo = calloc(n + 1, 2); u8 *seen = calloc(n + 1, 1);
    memset(head, 255, 0x40000 * 4);
    for (i = 0; i < n; i++) { prev[i] = -1; if (i + 3 <= n) { unsigned h = (d[i] * 0x9E5F1u ^ d[i + 1] * 0x1F35u ^ d[i + 2] * 0x3u) & 0x3FFFF; prev[i] = head[h]; head[h] = i; } }
    // keep[i]: token of the original that can stand at place i, else -1
    int *keep = malloc((n + 1) * 4);
    for (i = 0; i < n; i++) {
        keep[i] = -1; int t = map[i] < 0 ? -1 : S[map[i]]; if (t < 0) continue;
        int l = T[t].len, ok = i + l <= n; for (k = 1; ok && k < l; k++) ok = map[i + k] == map[i] + k;
        if (ok && T[t].flag) { const u8 *x = p + T[t].src; int c = x[0] & 15, v = x[0] >> 4 | x[1] << 4; if (c != 1 && c != 2) { ok = v > 0 && v <= i; for (k = 0; ok && k < l; k++) ok = d[i + k] == d[i + k - v]; } }
        if (ok) keep[i] = t;
    }
    int w = 12, F = 0, cnt = 0, a, e;
#define FLAG(x) { if (!(cnt & 7)) { F = w++; out[F] = 0; } if (x) out[F] |= 1 << (cnt & 7); cnt++; }
    for (a = 0; a < n;) {
        int t = keep[a];
        if (t >= 0 && !((t ^ cnt) & 7)) { FLAG(T[t].flag); memcpy(out + w, p + T[t].src, T[t].size); w += T[t].size; a += T[t].len; continue; }
        for (e = a + 1;; e++) {   // end of the changed part: the next place from which 6 original pieces in a row can stand
            for (; e < n; e++) { int j = e, r = 0; while (r < 6 && j < n && keep[j] >= 0) j += T[keep[j]].len, r++; if (r == 6 || j >= n && r) break; }
            if (e > n) e = n;
            for (i = a; i < e; i++) if (!seen[i]) {
                seen[i] = 1; int m = n - i < 271 ? n - i : 271, best = 0, z = prev[i];
                while (z >= 0 && i - z <= 4095) { if (!best || d[z + best] == d[i + best]) { int l = 0; while (l < m && d[z + l] == d[i + l]) l++; if (l > best) { best = l; mo[i] = i - z; if (best == m) break; } } z = prev[z]; }
                if (best >= 3) ml[i] = best;
            }
            cost[e] = 0; int num = 0, room = 0;
            for (i = e - 1; i >= a; i--) {
                int c = 9 + cost[i + 1], l = 1, g = 0, r = 1;
                while (r < 18 && i + r < e && d[i + r] == d[i]) r++;
                for (k = 3; k <= r; k++) if (17 + cost[i + k] < c) c = 17 + cost[i + k], l = k, g = -1;
                for (k = 3; k <= ml[i] && i + k <= e; k++) { int b = k < 16 ? 17 : 25; if (b + cost[i + k] < c) c = b + cost[i + k], l = k, g = mo[i]; }
                for (k = 18; k <= 4113 && i + k <= e; k = k < 64 ? k + 1 : k * 2) if (17 + 8 * k + cost[i + k] < c) c = 17 + 8 * k + cost[i + k], l = k, g = -2;
                if (i + 1 < e && arg[i + 1] == -2 && len[i + 1] < 4113 && 8 + cost[i + 1] < c) c = 8 + cost[i + 1], l = len[i + 1] + 1, g = -2;
                cost[i] = c; len[i] = l; arg[i] = g;
            }
            for (i = a; i < e; i += len[i]) { num++; if (arg[i] && arg[i] != -2) room += len[i] - 3; }
            int need = e < n ? (keep[e] - cnt - num) & 7 : 0;
            if (need > room) continue;
            for (i = a; i < e;) {
                int l = len[i], g = arg[i];
                while (need && g && g != -2 && l > 3) { FLAG(0); out[w++] = d[i++]; l--; need--; }
                FLAG(g != 0);
                if (!g) out[w++] = d[i];
                else if (g == -1) { out[w++] = (l - 3) << 4 | 1; out[w++] = d[i]; }
                else if (g == -2) { int v = l - 18; out[w++] = (v & 15) << 4 | 2; out[w++] = v >> 4; memcpy(out + w, d + i, l); w += l; }
                else if (l < 16) { out[w++] = (g & 15) << 4 | l; out[w++] = g >> 4; }
                else { out[w++] = (g & 15) << 4; out[w++] = g >> 4; out[w++] = l - 16; }
                i += l;
            }
            a = e; break;
        }
    }
    while (w & 3) out[w++] = 0;
    free(T); free(S); free(head); free(prev); free(cost); free(len); free(arg); free(ml); free(mo); free(seen); free(keep); return w;
}

/* Unit test of the RRMPolicyRatio budget logic (nr_slice_slot_init / nr_slice_slot_avail).
 * The two functions are extracted from openair2/LAYER2/NR_MAC_gNB/nr_slice_quota.c at build
 * time (see run_unit_test.sh) so no OAI MAC headers are needed. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "openair2/LAYER2/NR_MAC_gNB/nr_slice_quota.h"
#include "extracted_budget.c"

static nr_slice_quota_dir_t mk(int n, const int r[][3]) {
  nr_slice_quota_dir_t q = {0};
  q.n_slices = n;
  for (int i = 0; i < n; i++) { q.s[i].id = i + 1; q.s[i].min_ratio = r[i][0]; q.s[i].max_ratio = r[i][1]; q.s[i].ded_ratio = r[i][2]; }
  return q;
}
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); return 1; } else printf("ok   %s\n", #c); } while (0)

int main(void) {
  nr_slice_slot_t st;
  /* A: max cap only. 106 PRB, slice0 max 20% -> 21 PRB */
  { const int r[][3] = {{0, 20, 0}, {0, 100, 0}}; nr_slice_quota_dir_t q = mk(2, r); nr_slice_slot_init(&q, 106, &st);
    CHECK(nr_slice_slot_avail(&st, 0, 106, false) == 21);
    st.used[0] = 15; CHECK(nr_slice_slot_avail(&st, 0, 91, false) == 6);
    CHECK(nr_slice_slot_avail(&st, 1, 91, false) == 91); }
  /* B: dedicated 30% for slice0 is never usable by others, even when slice0 is idle */
  { const int r[][3] = {{0, 100, 30}, {0, 100, 0}}; nr_slice_quota_dir_t q = mk(2, r); nr_slice_slot_init(&q, 106, &st);
    CHECK(nr_slice_slot_avail(&st, 1, 106, false) == 106 - 31);
    CHECK(nr_slice_slot_avail(&st, -1, 106, false) == 106 - 31);  /* unsliced UE too */
    CHECK(nr_slice_slot_avail(&st, 0, 106, false) == 106); }
  /* C: min 50% for slice0: protected in pass 0 only while slice0 has demand */
  { const int r[][3] = {{50, 100, 0}, {0, 100, 0}}; nr_slice_quota_dir_t q = mk(2, r); nr_slice_slot_init(&q, 106, &st);
    st.demand[0] = true;
    CHECK(nr_slice_slot_avail(&st, 1, 106, true) == 106 - 53);   /* pass 0: keep slice0's min */
    CHECK(nr_slice_slot_avail(&st, 1, 106, false) == 106);       /* pass 1: min no longer reserved */
    st.demand[0] = false;
    CHECK(nr_slice_slot_avail(&st, 1, 106, true) == 106);        /* no demand -> shared */
    st.demand[0] = true; st.used[0] = 40;
    CHECK(nr_slice_slot_avail(&st, 1, 66, true) == 66 - 13); }   /* only the unmet part is kept */
  /* D: min and max both capped; max < remaining */
  { const int r[][3] = {{10, 30, 5}, {20, 40, 0}}; nr_slice_quota_dir_t q = mk(2, r); nr_slice_slot_init(&q, 100, &st);
    st.demand[0] = st.demand[1] = true;
    CHECK(st.min[0] == 10 && st.ded[0] == 5 && st.cap[1] == 40);
    CHECK(nr_slice_slot_avail(&st, 1, 100, true) == 40);         /* cap 40 < 100-10 */
    CHECK(nr_slice_slot_avail(&st, 0, 100, true) == 30); }
  printf("ALL PASSED\n");
  return 0;
}

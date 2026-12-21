/* Slice-quota xApp for the OAI gNB (FlexRIC SLICE SM, ran_func_slice.c on the agent side).
 *
 * Policy string per slice (TS 28.541 RRMPolicyRatio + optional UL proactive grant):
 *   "<id>:<min>,<max>,<ded>[,<sst>[,<sd hex>[,<ul_grant_period_slots>[,<ul_grant_prb>]]]]"
 * several separated by ';'. Ratios in % of carrier PRBs.
 *
 * One-shot mode (env):
 *   SQ_DIR      dl | ul | both                (default dl)
 *   SQ_SLICES   policy string                 (empty -> no ADD)
 *   SQ_DEL      "<id>,<id>"                   delete these ids in SQ_DIR
 *   SQ_ASSOC    "auto" (i-th UE by RNTI -> i-th slice) or "<rnti hex>:<id>;..."
 *   SQ_MONITOR  seconds to keep printing indications (default 5)
 *   SQ_IND      slice indication period 1_ms|2_ms|5_ms|10_ms (default 5_ms, 10_ms in server mode)
 *
 * Server mode: SQ_SERVER_PORT=<udp port> (after the one-shot actions, if any). One command per
 * datagram, reply to the sender:
 *   set <dl|ul|both> <policy string>     -> "ok"
 *   del <dl|ul|both> <id,id,...>         -> "ok"
 *   assoc <rnti hex>:<id>;...            -> "ok"
 *   get                                  -> JSON of the latest slice indication
 *   ping                                 -> "pong"
 *   kpm [since_us]                       -> per-slice E2SM-KPM history (needs SQ_KPM), JSON:
 *        {"now_us":N,"slices":{"<sst>":[[t_us,n_ue,prb_dl,prb_ul,thp_dl_kbps,thp_ul_kbps],...]}}
 *        one row per 1 s indication, values summed over the slice's UEs, newest 30 rows after since_us
 *
 * KPM observation: SQ_KPM="<sst>,<sd hex>;..." (e.g. "1,ffffff;2,112233;3,334455") subscribes E2SM-KPM REPORT
 * style 4 (S-NSSAI condition, 1 s) for each slice ONCE at start and keeps the subscriptions for the server's
 * lifetime. Observation and control in one long-lived xApp: FlexRIC 2.0.0 does not survive xApp churn well
 * (a vanished xApp's subscriptions keep failing in the RIC and stall new subscriptions and controls).
 * Malformed commands -> "err <reason>". The gNB logs accepted/rejected policies ([SLICEQ]).
 */
#include "../../../../src/xApp/e42_xapp_api.h"
#include "../../../../src/util/alg_ds/alg/defer.h"
#include "../../../../src/util/time_now_us.h"
#include "../../../../src/sm/slice_sm/slice_sm_id.h"
#include "../../../../src/util/e.h"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static pthread_mutex_t mtx = PTHREAD_MUTEX_INITIALIZER;
static uint16_t rntis[64];
static int n_rntis = 0;
static char last_json[8192] = "{}";
static _Atomic int n_ind = 0;
static _Atomic bool stop = false;
static bool quiet = false;

static void on_sig(int s) { (void)s; stop = true; }

static int json_dir(char* b, size_t n, const char* name, const ul_dl_slice_conf_t* c)
{
  int k = snprintf(b, n, "\"%s\":[", name);
  for (uint32_t i = 0; i < c->len_slices && (size_t)k < n; i++) {
    char lab[96] = {0};
    memcpy(lab, c->slices[i].label, c->slices[i].len_label < 95 ? c->slices[i].len_label : 95);
    k += snprintf(b + k, n - k, "%s{\"id\":%u,\"label\":\"%s\"}", i ? "," : "", c->slices[i].id, lab);
  }
  k += snprintf(b + k, n - k, "]");
  return k;
}

static void sm_cb_slice(sm_ag_if_rd_t const* rd)
{
  assert(rd->type == INDICATION_MSG_AGENT_IF_ANS_V0 && rd->ind.type == SLICE_STATS_V0);
  slice_ind_msg_t const* m = &rd->ind.slice.msg;
  int k = atomic_fetch_add(&n_ind, 1);
  char js[8192];
  int p = snprintf(js, sizeof(js), "{\"tstamp_us\":%ld,", m->tstamp);
  p += json_dir(js + p, sizeof(js) - p, "dl", &m->slice_conf.dl);
  p += snprintf(js + p, sizeof(js) - p, ",");
  p += json_dir(js + p, sizeof(js) - p, "ul", &m->slice_conf.ul);
  p += snprintf(js + p, sizeof(js) - p, ",\"ues\":[");
  for (uint32_t i = 0; i < m->ue_slice_conf.len_ue_slice && (size_t)p < sizeof(js); i++)
    p += snprintf(js + p, sizeof(js) - p, "%s{\"rnti\":\"%04x\",\"dl\":%d,\"ul\":%d}", i ? "," : "",
                  m->ue_slice_conf.ues[i].rnti, (int)m->ue_slice_conf.ues[i].dl_id, (int)m->ue_slice_conf.ues[i].ul_id);
  snprintf(js + p, sizeof(js) - p, "]}");
  pthread_mutex_lock(&mtx);
  n_rntis = 0;
  for (uint32_t i = 0; i < m->ue_slice_conf.len_ue_slice && i < 64; i++)
    rntis[n_rntis++] = m->ue_slice_conf.ues[i].rnti;
  memcpy(last_json, js, sizeof(js));
  pthread_mutex_unlock(&mtx);
  if (!quiet && k % 200 == 0) { // ~1 s at 5 ms
    printf("[xApp] SLICE ind #%d %s\n", k, js);
    fflush(stdout);
  }
}

typedef struct { uint32_t id; char label[96]; } sq_t;

static int parse_slices(const char* env, sq_t* out, int max)
{
  if (!env || !*env) return 0;
  char buf[1024]; snprintf(buf, sizeof(buf), "%s", env);
  int n = 0; char* save = NULL;
  for (char* tok = strtok_r(buf, ";", &save); tok && n < max; tok = strtok_r(NULL, ";", &save)) {
    while (*tok == ' ') tok++;
    char* colon = strchr(tok, ':');
    if (!colon) return -1;
    *colon = 0;
    out[n].id = atoi(tok);
    snprintf(out[n].label, sizeof(out[n].label), "rrm:%s", colon + 1);
    n++;
  }
  return n;
}

static void fill_conf(ul_dl_slice_conf_t* c, const sq_t* s, int n)
{
  const char* name = "PF";
  c->len_sched_name = strlen(name);
  c->sched_name = malloc(c->len_sched_name);
  memcpy(c->sched_name, name, c->len_sched_name);
  c->len_slices = n;
  c->slices = n ? calloc(n, sizeof(fr_slice_t)) : NULL;
  for (int i = 0; i < n; i++) {
    fr_slice_t* f = &c->slices[i];
    f->id = s[i].id;
    f->len_label = strlen(s[i].label);
    f->label = malloc(f->len_label);
    memcpy(f->label, s[i].label, f->len_label);
    f->len_sched = 2;
    f->sched = malloc(2);
    memcpy(f->sched, "PF", 2);
    f->params.type = SLICE_ALG_SM_V0_NVS; // carrier only; the label holds the policy
    f->params.u.nvs.conf = SLICE_SM_NVS_V0_CAPACITY;
    f->params.u.nvs.u.capacity.u.pct_reserved = 0.0f;
  }
}

static int cmp_u16(const void* a, const void* b) { return (int)*(uint16_t*)a - (int)*(uint16_t*)b; }

static global_e2_node_id_t node;

static int parse_dir(const char* d, bool* dl, bool* ul)
{
  if (!strcmp(d, "dl")) { *dl = true; *ul = false; }
  else if (!strcmp(d, "ul")) { *dl = false; *ul = true; }
  else if (!strcmp(d, "both")) { *dl = *ul = true; }
  else return -1;
  return 0;
}

static int do_add(bool dl, bool ul, const char* slices)
{
  sq_t sl[8];
  const int n = parse_slices(slices, sl, 8);
  if (n <= 0) return -1;
  slice_ctrl_req_data_t c = {0};
  c.msg.type = SLICE_CTRL_SM_V0_ADD;
  fill_conf(&c.msg.u.add_mod_slice.dl, sl, dl ? n : 0);
  fill_conf(&c.msg.u.add_mod_slice.ul, sl, ul ? n : 0);
  control_sm_xapp_api(&node, SM_SLICE_ID, &c);
  free_slice_ctrl_msg(&c.msg);
  for (int i = 0; i < n; i++) printf("[xApp] ADD %s%s slice %u %s\n", dl ? "dl" : "", ul ? "ul" : "", sl[i].id, sl[i].label);
  return 0;
}

static int do_del(bool dl, bool ul, const char* idlist)
{
  uint32_t ids[8]; int k = 0;
  char buf[128]; snprintf(buf, sizeof(buf), "%s", idlist);
  char* save = NULL;
  for (char* t = strtok_r(buf, ",", &save); t && k < 8; t = strtok_r(NULL, ",", &save)) ids[k++] = atoi(t);
  if (k == 0) return -1;
  slice_ctrl_req_data_t c = {0};
  c.msg.type = SLICE_CTRL_SM_V0_DEL;
  if (dl) { c.msg.u.del_slice.len_dl = k; c.msg.u.del_slice.dl = calloc(k, sizeof(uint32_t)); memcpy(c.msg.u.del_slice.dl, ids, k * sizeof(uint32_t)); }
  if (ul) { c.msg.u.del_slice.len_ul = k; c.msg.u.del_slice.ul = calloc(k, sizeof(uint32_t)); memcpy(c.msg.u.del_slice.ul, ids, k * sizeof(uint32_t)); }
  control_sm_xapp_api(&node, SM_SLICE_ID, &c);
  free_slice_ctrl_msg(&c.msg);
  printf("[xApp] DEL %s%s %s\n", dl ? "dl" : "", ul ? "ul" : "", idlist);
  return 0;
}

static int do_assoc(const char* assoc, const sq_t* sl, int n)
{
  slice_ctrl_req_data_t c = {0};
  c.msg.type = SLICE_CTRL_SM_V0_UE_SLICE_ASSOC;
  ue_slice_conf_t* u = &c.msg.u.ue_slice;
  u->ues = calloc(64, sizeof(ue_slice_assoc_t));
  if (strcmp(assoc, "auto") == 0) {
    pthread_mutex_lock(&mtx);
    uint16_t r[64]; int nr = n_rntis; memcpy(r, rntis, sizeof(r));
    pthread_mutex_unlock(&mtx);
    qsort(r, nr, sizeof(uint16_t), cmp_u16);
    for (int i = 0; i < nr && i < n; i++) {
      u->ues[u->len_ue_slice] = (ue_slice_assoc_t){.rnti = r[i], .dl_id = sl[i].id, .ul_id = sl[i].id};
      u->len_ue_slice++;
    }
  } else {
    char buf[256]; snprintf(buf, sizeof(buf), "%s", assoc);
    char* save = NULL;
    for (char* t = strtok_r(buf, ";", &save); t && u->len_ue_slice < 64; t = strtok_r(NULL, ";", &save)) {
      unsigned rnti, id;
      if (sscanf(t, "%x:%u", &rnti, &id) == 2) {
        u->ues[u->len_ue_slice] = (ue_slice_assoc_t){.rnti = rnti, .dl_id = id, .ul_id = id};
        u->len_ue_slice++;
      }
    }
  }
  const int cnt = u->len_ue_slice;
  for (int i = 0; i < cnt; i++) printf("[xApp] ASSOC rnti %04x -> slice %u\n", u->ues[i].rnti, u->ues[i].dl_id);
  if (cnt > 0) control_sm_xapp_api(&node, SM_SLICE_ID, &c);
  free_slice_ctrl_msg(&c.msg);
  return cnt > 0 ? 0 : -1;
}

/* ---------------- KPM observation (one subscription per slice, kept) ---------------- */
#define KPM_MAX_SLICES 4
#define KPM_HIST 180
#define KPM_RAN_FUNC 2
typedef struct { int64_t t_us; int n_ue; double prb_dl, prb_ul, thp_dl, thp_ul; } kpm_rec_t;
typedef struct { int sst; unsigned sd; bool has_sd; int n_ind; int head, len; kpm_rec_t h[KPM_HIST]; } kpm_slice_t;
static kpm_slice_t kpm[KPM_MAX_SLICES];
static int n_kpm = 0;
static int cur_sst; static unsigned cur_sd; static bool cur_has_sd;   /* slice being subscribed (gen_kpm_subs) */

static test_info_lst_t kpm_filter_snssai(void)
{
  test_info_lst_t dst = {0};
  dst.test_cond_type = S_NSSAI_TEST_COND_TYPE;
  dst.S_NSSAI = TRUE_TEST_COND_TYPE;
  dst.test_cond = calloc(1, sizeof(test_cond_e));
  *dst.test_cond = EQUAL_TEST_COND;
  dst.test_cond_value = calloc(1, sizeof(test_cond_value_t));
  dst.test_cond_value->type = OCTET_STRING_TEST_COND_VALUE;
  dst.test_cond_value->octet_string_value = calloc(1, sizeof(byte_array_t));
  const size_t len = cur_has_sd ? 4 : 1;          /* SST only, or SST + SD */
  dst.test_cond_value->octet_string_value->len = len;
  dst.test_cond_value->octet_string_value->buf = calloc(len, sizeof(uint8_t));
  uint8_t* b = dst.test_cond_value->octet_string_value->buf;
  b[0] = cur_sst;
  if (cur_has_sd) { b[1] = (cur_sd >> 16) & 0xff; b[2] = (cur_sd >> 8) & 0xff; b[3] = cur_sd & 0xff; }
  return dst;
}

static kpm_act_def_format_1_t kpm_act_def_frm_1(ric_report_style_item_t const* report_item)
{
  kpm_act_def_format_1_t ad = {0};
  const size_t sz = report_item->meas_info_for_action_lst_len;
  ad.meas_info_lst_len = sz;
  ad.meas_info_lst = calloc(sz, sizeof(meas_info_format_1_lst_t));
  for (size_t i = 0; i < sz; i++) {
    meas_info_format_1_lst_t* m = &ad.meas_info_lst[i];
    m->meas_type.type = NAME_MEAS_TYPE;
    m->meas_type.name = copy_byte_array(report_item->meas_info_for_action_lst[i].name);
    m->label_info_lst_len = 1;
    m->label_info_lst = ecalloc(1, sizeof(label_info_lst_t));
    m->label_info_lst[0].noLabel = ecalloc(1, sizeof(enum_value_e));
    *m->label_info_lst[0].noLabel = TRUE_ENUM_VALUE;
  }
  ad.gran_period_ms = 1000;
  ad.cell_global_id = NULL;
#if defined KPM_V2_03 || defined KPM_V3_00
  ad.meas_bin_range_info_lst_len = 0;
  ad.meas_bin_info_lst = NULL;
#endif
  return ad;
}

static kpm_sub_data_t kpm_gen_subs(kpm_ran_function_def_t const* rf)
{
  kpm_sub_data_t sub = {0};
  sub.ev_trg_def.type = FORMAT_1_RIC_EVENT_TRIGGER;
  sub.ev_trg_def.kpm_ric_event_trigger_format_1.report_period_ms = 1000;
  sub.sz_ad = 1;
  sub.ad = calloc(1, sizeof(kpm_act_def_t));
  ric_report_style_item_t* const ri = &rf->ric_report_style_list[0];
  sub.ad->type = FORMAT_4_ACTION_DEFINITION;
  sub.ad->frm_4.matching_cond_lst_len = 1;
  sub.ad->frm_4.matching_cond_lst = calloc(1, sizeof(matching_condition_format_4_lst_t));
  sub.ad->frm_4.matching_cond_lst[0].test_info_lst = kpm_filter_snssai();
  sub.ad->frm_4.action_def_format_1 = kpm_act_def_frm_1(ri);
  return sub;
}

static void kpm_store(int k, sm_ag_if_rd_t const* rd)
{
  if (rd->type != INDICATION_MSG_AGENT_IF_ANS_V0 || rd->ind.type != KPM_STATS_V3_0)
    return;
  kpm_ind_msg_format_3_t const* m3 = &rd->ind.kpm.ind.msg.frm_3;
  kpm_rec_t r = {.t_us = time_now_us()};
  for (size_t i = 0; i < m3->ue_meas_report_lst_len; i++) {
    kpm_ind_msg_format_1_t const* m1 = &m3->meas_report_per_ue[i].ind_msg_format_1;
    r.n_ue++;
    for (size_t j = 0; j < m1->meas_data_lst_len; j++) {
      meas_data_lst_t const* d = &m1->meas_data_lst[j];
      for (size_t z = 0; z < d->meas_record_len && z < m1->meas_info_lst_len; z++) {
        meas_type_t const* t = &m1->meas_info_lst[z].meas_type;
        if (t->type != NAME_MEAS_TYPE) continue;
        meas_record_lst_t const* v = &d->meas_record_lst[z];
        const double x = v->value == INTEGER_MEAS_VALUE ? (double)v->int_val : v->value == REAL_MEAS_VALUE ? v->real_val : 0.0;
        if (!cmp_str_ba("RRU.PrbTotDl", t->name)) r.prb_dl += x;
        else if (!cmp_str_ba("RRU.PrbTotUl", t->name)) r.prb_ul += x;
        else if (!cmp_str_ba("DRB.UEThpDl", t->name)) r.thp_dl += x;
        else if (!cmp_str_ba("DRB.UEThpUl", t->name)) r.thp_ul += x;
      }
    }
  }
  pthread_mutex_lock(&mtx);
  kpm_slice_t* s = &kpm[k];
  if (++s->n_ind > 1) {                   /* the first indication is cumulative since attach: drop it */
    s->h[s->head] = r;
    s->head = (s->head + 1) % KPM_HIST;
    if (s->len < KPM_HIST) s->len++;
  }
  pthread_mutex_unlock(&mtx);
}
static void cb_kpm0(sm_ag_if_rd_t const* rd) { kpm_store(0, rd); }
static void cb_kpm1(sm_ag_if_rd_t const* rd) { kpm_store(1, rd); }
static void cb_kpm2(sm_ag_if_rd_t const* rd) { kpm_store(2, rd); }
static void cb_kpm3(sm_ag_if_rd_t const* rd) { kpm_store(3, rd); }
static void (*const cb_kpm[KPM_MAX_SLICES])(sm_ag_if_rd_t const*) = {cb_kpm0, cb_kpm1, cb_kpm2, cb_kpm3};
static sm_ans_xapp_t kpm_h[KPM_MAX_SLICES];

static int kpm_subscribe(e2_node_connected_xapp_t* n, const char* spec)
{
  if (!spec || !*spec) return 0;
  size_t idx = n->len_rf;
  for (size_t i = 0; i < n->len_rf; i++) if (n->rf[i].id == KPM_RAN_FUNC) idx = i;
  if (idx == n->len_rf || n->rf[idx].defn.type != KPM_RAN_FUNC_DEF_E || n->rf[idx].defn.kpm.ric_report_style_list == NULL) {
    fprintf(stderr, "[xApp] E2 node has no KPM REPORT service; SQ_KPM ignored\n");
    return 0;
  }
  char buf[256]; snprintf(buf, sizeof(buf), "%s", spec);
  char* save = NULL;
  for (char* t = strtok_r(buf, ";", &save); t && n_kpm < KPM_MAX_SLICES; t = strtok_r(NULL, ";", &save)) {
    unsigned sst = 0, sd = 0xffffff;
    if (sscanf(t, "%u,%x", &sst, &sd) < 1) continue;
    cur_sst = sst; cur_sd = sd; cur_has_sd = sd != 0xffffff;
    kpm[n_kpm] = (kpm_slice_t){.sst = sst, .sd = sd, .has_sd = cur_has_sd};
    kpm_sub_data_t sub = kpm_gen_subs(&n->rf[idx].defn.kpm);
    kpm_h[n_kpm] = report_sm_xapp_api(&n->id, KPM_RAN_FUNC, &sub, cb_kpm[n_kpm]);
    free_kpm_sub_data(&sub);
    printf("[xApp] KPM subscription SST %u SD %06x: %s\n", sst, sd, kpm_h[n_kpm].success ? "ok" : "FAILED");
    if (kpm_h[n_kpm].success) n_kpm++;
  }
  fflush(stdout);
  return n_kpm;
}

static int kpm_json(char* b, size_t n, int64_t since)
{
  pthread_mutex_lock(&mtx);
  int k = snprintf(b, n, "{\"now_us\":%ld,\"slices\":{", time_now_us());
  for (int i = 0; i < n_kpm && (size_t)k < n; i++) {
    kpm_slice_t const* s = &kpm[i];
    k += snprintf(b + k, n - k, "%s\"%d\":[", i ? "," : "", s->sst);
    int first = 1, start = s->len > 30 ? s->len - 30 : 0;      /* newest 30 rows at most */
    for (int j = start; j < s->len && (size_t)k < n; j++) {
      kpm_rec_t const* r = &s->h[(s->head - s->len + j + KPM_HIST) % KPM_HIST];
      if (r->t_us <= since) continue;
      k += snprintf(b + k, n - k, "%s[%ld,%d,%.0f,%.0f,%.2f,%.2f]", first ? "" : ",", r->t_us, r->n_ue, r->prb_dl, r->prb_ul,
                    r->thp_dl, r->thp_ul);
      first = 0;
    }
    k += snprintf(b + k, n - k, "]");
  }
  k += snprintf(b + k, n - k, "}}");
  pthread_mutex_unlock(&mtx);
  return k;
}

static void serve(int port)
{
  /* no side effects inside assert(): FlexRIC is built with NDEBUG (Release) */
  int fd = socket(AF_INET, SOCK_DGRAM, 0);
  struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(port), .sin_addr.s_addr = htonl(INADDR_ANY)};
  if (fd < 0 || bind(fd, (struct sockaddr*)&a, sizeof(a)) != 0) {
    perror("[xApp] udp socket/bind");
    exit(1);
  }
  struct timeval tv = {.tv_sec = 1};
  setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
  printf("[xApp] slice-quota server listening on udp/%d\n", port);
  fflush(stdout);
  while (!stop) {
    char cmd[2048]; struct sockaddr_in from; socklen_t fl = sizeof(from);
    ssize_t r = recvfrom(fd, cmd, sizeof(cmd) - 1, 0, (struct sockaddr*)&from, &fl);
    if (r <= 0) continue;
    cmd[r] = 0;
    while (r > 0 && (cmd[r - 1] == '\n' || cmd[r - 1] == '\r' || cmd[r - 1] == ' ')) cmd[--r] = 0;
    static char reply[32768];
    snprintf(reply, sizeof(reply), "err unknown command");
    char verb[16] = {0}, d[8] = {0};
    int off = 0;
    sscanf(cmd, "%15s%n", verb, &off);
    const char* rest = cmd + off;
    while (*rest == ' ') rest++;
    bool dl = false, ul = false;
    if (!strcmp(verb, "ping")) {
      snprintf(reply, sizeof(reply), "pong");
    } else if (!strcmp(verb, "get")) {
      pthread_mutex_lock(&mtx);
      snprintf(reply, sizeof(reply), "%s", last_json);
      pthread_mutex_unlock(&mtx);
    } else if (!strcmp(verb, "set") || !strcmp(verb, "del")) {
      int o2 = 0;
      if (sscanf(rest, "%7s%n", d, &o2) != 1 || parse_dir(d, &dl, &ul)) {
        snprintf(reply, sizeof(reply), "err direction must be dl|ul|both");
      } else {
        const char* arg = rest + o2; while (*arg == ' ') arg++;
        int rc = !strcmp(verb, "set") ? do_add(dl, ul, arg) : do_del(dl, ul, arg);
        snprintf(reply, sizeof(reply), rc ? "err bad %s argument" : "ok", verb);
      }
    } else if (!strcmp(verb, "kpm")) {
      long long since = 0;
      sscanf(rest, "%lld", &since);
      if (n_kpm == 0) snprintf(reply, sizeof(reply), "err no KPM subscriptions (set SQ_KPM)");
      else kpm_json(reply, sizeof(reply), (int64_t)since);
    } else if (!strcmp(verb, "assoc")) {
      snprintf(reply, sizeof(reply), do_assoc(rest, NULL, 0) ? "err bad assoc argument" : "ok");
    }
    sendto(fd, reply, strlen(reply), 0, (struct sockaddr*)&from, fl);
    printf("[xApp] cmd '%s' -> %.60s\n", cmd, reply);
    fflush(stdout);
  }
  close(fd);
}

int main(int argc, char* argv[])
{
  fr_args_t args = init_fr_args(argc, argv);
  init_xapp_api(&args);
  sleep(1);

  e2_node_arr_xapp_t nodes = e2_nodes_xapp_api();
  defer({ free_e2_node_arr_xapp(&nodes); });
  assert(nodes.len > 0);
  printf("[xApp] Connected E2 nodes = %d\n", nodes.len);
  node = nodes.n[0].id;

  const char* dir = getenv("SQ_DIR") ? getenv("SQ_DIR") : "dl";
  bool dl = true, ul = false;
  if (parse_dir(dir, &dl, &ul)) { fprintf(stderr, "SQ_DIR must be dl|ul|both\n"); return 1; }
  const int mon = getenv("SQ_MONITOR") ? atoi(getenv("SQ_MONITOR")) : 5;
  const int port = getenv("SQ_SERVER_PORT") ? atoi(getenv("SQ_SERVER_PORT")) : 0;
  quiet = port > 0 && !getenv("SQ_VERBOSE");

  /* indication period. The FlexRIC SLICE SM accepts ONLY 1_ms|2_ms|5_ms|10_ms (slice_sm_ric.c); anything
   * else hits an assert that NDEBUG removes and subscribes with period 0, which floods E2 (seen: 6 s
   * control round trips, RIC dropping the xApp). A permanent server uses the slowest, 10_ms. */
  const char* ind = getenv("SQ_IND") ? getenv("SQ_IND") : (port > 0 ? "10_ms" : "5_ms");
  if (strcmp(ind, "1_ms") && strcmp(ind, "2_ms") && strcmp(ind, "5_ms") && strcmp(ind, "10_ms")) {
    fprintf(stderr, "SQ_IND must be 1_ms|2_ms|5_ms|10_ms (FlexRIC slice SM), got %s\n", ind);
    return 1;
  }
  sm_ans_xapp_t h = report_sm_xapp_api(&node, SM_SLICE_ID, (void*)ind, sm_cb_slice);
  assert(h.success);
  sleep(1);

  if (getenv("SQ_DEL") && *getenv("SQ_DEL")) do_del(dl, ul, getenv("SQ_DEL"));
  sq_t sl[8];
  const int n = parse_slices(getenv("SQ_SLICES"), sl, 8);
  if (n < 0) { fprintf(stderr, "bad SQ_SLICES\n"); return 1; }
  if (n > 0) do_add(dl, ul, getenv("SQ_SLICES"));
  const char* assoc = getenv("SQ_ASSOC");
  if (assoc && *assoc) do_assoc(assoc, sl, n);

  if (port > 0 && getenv("SQ_KPM"))
    kpm_subscribe(&nodes.n[0], getenv("SQ_KPM"));
  if (port > 0) {
    signal(SIGTERM, on_sig);
    signal(SIGINT, on_sig);
    serve(port);
  } else {
    sleep(mon);
  }
  rm_report_sm_xapp_api(h.u.handle);
  for (int i = 0; i < n_kpm; i++)
    rm_report_sm_xapp_api(kpm_h[i].u.handle);
  sleep(1);
  while (try_stop_xapp_api() == false) usleep(1000);
  printf("[xApp] done, %d slice indications received\n", atomic_load(&n_ind));
  return 0;
}

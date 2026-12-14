/* sensor.c - the real-time client. Every 20 ms it sends a sample down the pipeline, and the
 * reply is due 10 ms after the period starts.   usage: sensor [seconds]   (default 10) */
#include "pipeline.h"

#define PERIOD_NS   20000000u   /* 50 samples a second */
#define DEADLINE_NS 10000000u   /* reply due 10 ms after the period starts */

int main(int argc, char **argv)
{
    unsigned seconds = argc > 1 ? (unsigned)atoi(argv[1]) : 10;
    struct sched_param sp = { .sched_priority = 15 };
    if (SchedSet(0, 0, SCHED_FIFO, &sp) == -1) return perror("SchedSet"), 1;
    setvbuf(stdout, NULL, _IOLBF, 0);
    int coid = -1;
    unsigned ok = 0, late = 0, stalled = 0, down = 0, prio = 0;
    uint64_t worst = 0, release = now_ns();
    for (unsigned n = 1; n <= seconds * 50; n++) {
        release += PERIOD_NS;                       /* absolute release times: no drift */
        struct timespec at = { release / 1000000000u, release % 1000000000u };
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &at, NULL);
        if (coid == -1) coid = name_open("controller", 0);          /* (re)connect by name */
        struct sample s = { .type = MSG_SAMPLE, .value = (int32_t)n };
        uint64_t timeout = DEADLINE_NS;             /* a late reply is useless: wait no longer */
        if (coid == -1) down++;                     /* no controller registered */
        else if (TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, NULL,
                              &timeout, NULL) == -1        /* arms a timeout on the MsgSend */
                 || MsgSend(coid, &s, sizeof s, &s, sizeof s) == -1) {
            if (errno == ETIMEDOUT) stalled++;      /* alive, but no reply in time */
            else { down++; name_close(coid); coid = -1; }           /* it died: reconnect */
        } else {
            uint64_t t = now_ns() - release;        /* response time, from the period start */
            if (t > DEADLINE_NS) late++; else ok++;
            worst = t > worst ? t : worst, prio = s.prio;
        }
        if (n % 50 == 0) {                          /* once a second */
            printf("[sensor] %2us: ok %2u  late %2u  stalled %2u  down %u | worst %7.0f us | "
                   "controller ran at prio %u\n", n / 50, ok, late, stalled, down, worst/1e3, prio);
            ok = late = stalled = down = 0, worst = 0;
        }
    }
}

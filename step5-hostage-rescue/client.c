/* client.c - sends a message every 20 ms, each with a 50 ms kernel timeout, and reports how each
 * one ended whenever that changes (or a wait took 100 ms or more).   usage: client [seconds] */
#include "pipeline.h"

#define PERIOD_NS  20000000u
#define TIMEOUT_NS 50000000u    /* the longest we are willing to wait for any answer */

int main(int argc, char **argv)
{
    unsigned seconds = argc > 1 ? (unsigned)atoi(argv[1]) : 3, answered = 0, timedout = 0, gone = 0;
    struct sched_param sp = { .sched_priority = 15 };
    if (SchedSet(0, 0, SCHED_FIFO, &sp) == -1) return perror("SchedSet"), 1;
    setvbuf(stdout, NULL, _IOLBF, 0);
    int coid = name_open("holder", 0);
    const char *last = "answered";
    uint64_t longest = 0, release = now_ns();
    for (unsigned n = 1; n <= seconds * 50; n++) {
        release += PERIOD_NS;
        struct timespec at = { release / 1000000000u, release % 1000000000u };
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &at, NULL);
        if (coid == -1) { gone++; continue; }      /* the server is gone: nothing restarts it here */
        struct sample s = { .type = MSG_SAMPLE, .value = (int32_t)n };
        uint64_t timeout = TIMEOUT_NS, t0 = now_ns();
        int rc = TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, NULL, &timeout, NULL);
        if (rc != -1) rc = MsgSend(coid, &s, sizeof s, &s, sizeof s);
        uint64_t ms = (now_ns() - t0) / 1000000;
        const char *how = rc != -1 ? "answered" : errno == ETIMEDOUT ? "ETIMEDOUT" : strerror(errno);
        if (rc != -1) answered++;
        else if (errno == ETIMEDOUT) timedout++;
        else gone++, name_close(coid), coid = -1;  /* not a timeout: the server died */
        if (strcmp(how, last) || ms >= 100)
            printf("[client] message %u: %s after %llu ms\n", n, how, (unsigned long long)ms);
        last = how, longest = ms > longest ? ms : longest;
    }
    printf("[client] %u messages: %u answered, %u timed out, %u server gone | longest wait %llu ms\n",
           seconds * 50, answered, timedout, gone, (unsigned long long)longest);
}

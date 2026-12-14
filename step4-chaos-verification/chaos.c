/*
 * chaos.c - fault injector for Module 5.
 *
 *   chaos flood <prio> [seconds]   8 SCHED_RR threads at <prio> MsgSend to the controller nonstop
 *   chaos hog   <prio> [seconds]   one SCHED_FIFO busy loop per CPU at <prio>; sends no messages
 *
 * Both run for 2 s unless told otherwise. Each thread watches the clock itself, so the
 * tool stops on time even when its own threads have every CPU.
 */
#include <pthread.h>
#include <sys/syspage.h>
#include "pipeline.h"

static int flood, prio;
static uint64_t until;
static unsigned sent, served_at;

static void *worker(void *arg)
{
    struct sched_param sp = { .sched_priority = prio };
    pthread_setschedparam(pthread_self(), flood ? SCHED_RR : SCHED_FIFO, &sp);
    int coid = flood ? name_open("controller", 0) : -1;
    struct sample m = { .type = MSG_FLOOD };
    while (now_ns() < until) {
        if (coid != -1 && MsgSend(coid, &m, sizeof m, &m, sizeof m) == 0) {
            __atomic_fetch_add(&sent, 1, __ATOMIC_RELAXED);
            served_at = m.prio;                     /* the controller's priority while serving us */
        }
    }
    return arg;
}

int main(int argc, char **argv)
{
    if (argc < 3) return fprintf(stderr, "usage: chaos flood|hog <prio> [seconds]\n"), 1;
    flood = !strcmp(argv[1], "flood");
    prio = atoi(argv[2]);
    int seconds = argc > 3 ? atoi(argv[3]) : 2, n = flood ? 8 : _syspage_ptr->num_cpu;
    until = now_ns() + seconds * 1000000000ull;

    pthread_t t[64];
    for (int i = 0; i < n && i < 64; i++) pthread_create(&t[i], NULL, worker, NULL);
    for (int i = 0; i < n && i < 64; i++) pthread_join(t[i], NULL);
    if (flood)
        printf("[chaos] flood: %d threads at prio %d sent %u messages in %d s; "
               "the controller served them at prio %u\n", n, prio, sent, seconds, served_at);
    else
        printf("[chaos] hog: %d threads (1 per CPU) spun at prio %d for %d s\n", n, prio, seconds);
    return 0;
}

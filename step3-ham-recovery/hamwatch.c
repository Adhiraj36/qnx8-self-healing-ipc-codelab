/*
 * hamwatch.c - puts the controller under QNX's High Availability Manager (HAM), then times
 * every recovery.
 *
 * HAM starts the controller. Each time it dies, HAM runs our two actions in order: pulse
 * us (we start a stopwatch), then restart it. The clock stops when a new controller is
 * registered under its name and answering connections.
 *
 * usage: hamwatch [--pitfall]   (--pitfall leaves out the priority fix explained in Module 4)
 */
#include <ha/ham.h>
#include <limits.h>
#include <unistd.h>
#include "pipeline.h"

#define DEATH_PULSE (_PULSE_CODE_MINAVAIL + 1)

static pid_t controller_pid(pid_t old)      /* wait up to 1 s for a controller that isn't `old` */
{
    for (int i = 0; i < 10000; i++, usleep(100)) {
        struct _server_info si;
        int coid = name_open("controller", 0);
        if (coid == -1) continue;
        int found = ConnectServerInfo(0, coid, &si) == coid && si.pid != old;
        name_close(coid);
        if (found) return si.pid;
    }
    return -1;
}

int main(int argc, char **argv)
{
    /* HAM sends its pulses at priority 253, and a thread that receives a pulse takes on its
     * priority. A fixed-priority channel keeps hamwatch at its own priority instead. */
    int pitfall = argc > 1 && !strcmp(argv[1], "--pitfall");
    int chid = ChannelCreate(pitfall ? 0 : _NTO_CHF_FIXED_PRIORITY);
    char path[PATH_MAX];
    if (!realpath("controller", path) || ham_connect(0) == -1) return perror("hamwatch: setup"), 1;

    unsigned keep = HREARMAFTERRESTART;                         /* stay armed after each restart */
    ham_detach_name(0, "controller", 0);                        /* drop a previous run's entry */
    ham_entity_t *e = ham_attach("controller", 0, -1, path, 0); /* pid -1: HAM starts it */
    ham_condition_t *c = e ? ham_condition(e, CONDDEATH, "death", keep) : NULL;
    if (!c || !ham_action_notify_pulse(c, "notify", 0, getpid(), chid, DEATH_PULSE, 0, keep)
        || !ham_action_restart(c, "restart", path, keep))
        return perror("hamwatch: ham_attach/condition/action"), 1;

    setvbuf(stdout, NULL, _IOLBF, 0);
    pid_t pid = controller_pid(0);
    printf("[hamwatch] HAM started the controller (pid %d) and will restart it if it dies\n", pid);
    for (struct _pulse p;;) {
        if (MsgReceivePulse(chid, &p, sizeof p, NULL) == -1 || p.code != DEATH_PULSE) continue;
        uint64_t t0 = now_ns();
        pid_t fresh = controller_pid(pid);
        double ms = (now_ns() - t0) / 1e6;
        struct sched_param sp;
        SchedGet(0, 0, &sp);
        printf("[hamwatch] controller %d died; HAM restarted it as pid %d, serving again in %.2f ms"
               " (hamwatch runs at prio %d)\n", pid, fresh, ms, sp.sched_curpriority);
        pid = fresh;
    }
}

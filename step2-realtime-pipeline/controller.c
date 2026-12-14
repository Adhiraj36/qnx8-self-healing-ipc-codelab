/* controller.c - server for the sensor, client of the actuator.
 * usage: controller [-F]   (-F: fixed-priority channel, i.e. priority inheritance OFF) */
#include "pipeline.h"

int main(int argc, char **argv)
{
    unsigned flags = argc > 1 && !strcmp(argv[1], "-F") ? _NTO_CHF_FIXED_PRIORITY : 0;
    name_attach_t *att = attach("controller", flags);
    if (!att) return perror("controller: attach"), 1;
    int actuator = -1;
    for (struct sample m;;) {
        int rcvid = receive(att, &m);               /* we now run at the sender's priority */
        if (rcvid == -1) return perror("MsgReceive"), 1;
        struct sched_param sp;                      /* report the priority we're running at */
        m.prio = SchedGet(0, 0, &sp) == -1 ? 0 : (uint16_t)sp.sched_curpriority;
        m.value = m.value * 3 + 1;                  /* the "control law" */
        if (actuator == -1) actuator = name_open("actuator", 0);    /* connect on first use */
        if (MsgSend(actuator, &m, sizeof m, &m, sizeof m) == -1 && actuator != -1)
            name_close(actuator), actuator = -1;    /* it went away: reconnect next time */
        MsgReply(rcvid, EOK, &m, sizeof m);         /* (the actuator inherited our priority) */
    }
}

/* holder.c - a server that freezes while it holds a client's message: the "hostage" case.
 * usage: holder [unblock] [n]
 *   unblock: its channel has _NTO_CHF_UNBLOCK, like name_attach()'s and every resource manager's
 *   n:       on message n (default 25) it stops itself (SIGSTOP) after receiving, before replying */
#include <signal.h>
#include "pipeline.h"

int main(int argc, char **argv)
{
    unsigned flags = argc > 1 && !strcmp(argv[1], "unblock") ? _NTO_CHF_UNBLOCK : 0;
    int hold_at = argc > 2 ? atoi(argv[2]) : 25;
    name_attach_t *att = attach("holder", flags);
    if (!att) return perror("holder: attach"), 1;
    setvbuf(stdout, NULL, _IOLBF, 0);
    for (struct sample m;;) {
        int rcvid = receive(att, &m);              /* (receive() skips pulses, unblock pulses too) */
        if (rcvid == -1) return perror("MsgReceive"), 1;
        if (m.value == hold_at) {                  /* we hold the client's message... */
            printf("[holder] message %d received: freezing before the reply\n", m.value);
            raise(SIGSTOP);                        /* ...and stop, until someone sends SIGCONT */
            printf("[holder] thawed: replying to message %d\n", m.value);
        }
        MsgReply(rcvid, EOK, &m, sizeof m);
    }
}

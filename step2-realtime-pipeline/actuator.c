/* actuator.c - the end of the pipeline: "applies" each command and replies. */
#include "pipeline.h"

int main(void)
{
    name_attach_t *att = attach("actuator", 0);
    if (!att) return perror("actuator: attach"), 1;
    for (struct sample m;;) {
        int rcvid = receive(att, &m);
        if (rcvid == -1) return perror("MsgReceive"), 1;
        m.value -= 1;                               /* drive the "motor" */
        MsgReply(rcvid, EOK, &m, sizeof m);
    }
}

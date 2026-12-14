/* pipeline.h - message format and IPC helpers for sensor, controller, actuator (and steps 3-4). */
#pragma once
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/dispatch.h>
#include <sys/neutrino.h>
#include <time.h>

enum { MSG_SAMPLE = _IO_MAX + 1, MSG_FLOOD };   /* above _IO_MAX: never a QNX system message */
/* type: MSG_SAMPLE or MSG_FLOOD. prio: set by the controller, the priority it ran at for us. */
struct sample { uint16_t type, prio; int32_t value; };

static inline uint64_t now_ns(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000u + (uint64_t)ts.tv_nsec;
}

/* Publish a channel as /dev/name/local/<name>. We create it ourselves: the channel name_attach()
 * makes has _NTO_CHF_UNBLOCK set, which lets a frozen server hold clients past their timeouts. */
static inline name_attach_t *attach(const char *name, unsigned chflags)
{
    int chid = ChannelCreate(chflags);
    dispatch_t *dpp = chid == -1 ? NULL : dispatch_create_channel(chid, DISPATCH_FLAG_NOLOCK);
    return dpp ? name_attach(dpp, name, 0) : NULL;
}

/* MsgReceive() until one of our messages arrives, answering QNX housekeeping on the way. */
static inline int receive(name_attach_t *att, struct sample *m)
{
    union { struct _pulse pulse; struct sample msg; } u;
    for (;;) {
        int rcvid = MsgReceive(att->chid, &u, sizeof u, NULL);
        if (rcvid > 0 && u.msg.type == _IO_CONNECT) MsgReply(rcvid, EOK, NULL, 0); /* name_open() */
        else if (rcvid > 0 && u.msg.type <= _IO_MAX) MsgError(rcvid, ENOSYS);    /* not for us */
        else if (rcvid != 0) { *m = u.msg; return rcvid; }     /* ours, or -1; 0 was a pulse */
    }
}

/*
 * hello_ipc.c - QNX native message passing in one file.
 *
 * The parent creates a channel and becomes the SERVER: MsgReceive(), a tiny bit of work,
 * MsgReply(). The child (made with fork) connects to that channel and becomes the CLIENT:
 * MsgSend() blocks it until the reply arrives. The client times 1000 round trips.
 *
 * usage: hello_ipc [hold_ms]
 *   With hold_ms, the server first waits hold_ms before receiving the client's first
 *   message, then hold_ms again before replying to it: long enough to watch the client
 *   sit SEND-blocked, then REPLY-blocked, in `pidin`.
 */
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/neutrino.h>
#include <sys/netmgr.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define ROUNDS 1000

struct msg { int32_t seq, value; };     /* seq -1 means "goodbye" */

static uint64_t now_ns(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000u + (uint64_t)ts.tv_nsec;
}

static int client(pid_t server, int chid)
{
    /* A connection to channel `chid` of process `server` on this node (ND_LOCAL_NODE). */
    int coid = ConnectAttach(ND_LOCAL_NODE, server, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) return perror("ConnectAttach"), 1;
    printf("[client] pid %d connected to the channel: coid %#x\n", getpid(), coid);

    struct msg out = { 0, 21 }, in;
    if (MsgSend(coid, &out, sizeof out, &in, sizeof in) == -1) return perror("MsgSend"), 1;
    printf("[client] first reply: %d (sent 21)\n", in.value);   /* untimed warm-up */

    uint64_t min = UINT64_MAX, max = 0, total = 0;
    for (int i = 1; i <= ROUNDS; i++) {
        out = (struct msg){ i, i };
        uint64_t t0 = now_ns();
        if (MsgSend(coid, &out, sizeof out, &in, sizeof in) == -1) return perror("MsgSend"), 1;
        uint64_t rtt = now_ns() - t0;
        if (in.value != 2 * i) return fprintf(stderr, "bad reply\n"), 1;
        min = rtt < min ? rtt : min;
        max = rtt > max ? rtt : max;
        total += rtt;
    }
    printf("[client] %d round trips: min %.1f us, avg %.1f us, max %.1f us\n",
           ROUNDS, min / 1e3, total / 1e3 / ROUNDS, max / 1e3);
    out.seq = -1;
    MsgSend(coid, &out, sizeof out, NULL, 0);
    return 0;
}

static void server(int chid, unsigned hold_ms)
{
    usleep(hold_ms * 1000);                         /* not receiving yet: client is SEND-blocked */
    for (int first = 1;; first = 0) {
        struct msg m;
        int rcvid = MsgReceive(chid, &m, sizeof m, NULL);   /* blocks until a message comes */
        if (rcvid == -1) { perror("MsgReceive"); return; }
        if (rcvid == 0) continue;                   /* a pulse: nobody to reply to */
        if (first) usleep(hold_ms * 1000);          /* we hold its message: client REPLY-blocked */
        if (m.seq == -1) { MsgReply(rcvid, EOK, NULL, 0); return; }
        m.value *= 2;                               /* the "work" */
        MsgReply(rcvid, EOK, &m, sizeof m);         /* copies the reply and unblocks the client */
    }
}

int main(int argc, char **argv)
{
    setvbuf(stdout, NULL, _IOLBF, 0);   /* whole lines, even into a pipe; nothing left for fork() */
    int chid = ChannelCreate(0);
    if (chid == -1) return perror("ChannelCreate"), 1;
    printf("[server] pid %d created channel %d\n", getpid(), chid);

    pid_t child = fork();
    if (child == -1) return perror("fork"), 1;
    if (child == 0) return client(getppid(), chid);

    server(chid, argc > 1 ? (unsigned)atoi(argv[1]) : 0);
    int status = 0;
    waitpid(child, &status, 0);
    printf("[server] done; client exited with status %d\n", WEXITSTATUS(status));
    return WEXITSTATUS(status);
}

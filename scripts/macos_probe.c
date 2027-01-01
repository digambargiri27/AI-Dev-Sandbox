/* Hosted fixture only. TCP tests use only a parent-owned IPv4 loopback listener. */
#include <arpa/inet.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <sys/ipc.h>
#include <sys/sem.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

static int denied(int error) {
    return error == EACCES || error == EPERM;
}

static int network_test(const char *port_text, int positive) {
    char *end;
    long port = strtol(port_text, &end, 10);
    if (*end || port < 1 || port > 65535) return 16;
    struct sockaddr_in addr = {0};
    addr.sin_len = sizeof(addr);
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);

    int sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock < 0) return 6;  /* Socket denial alone cannot prove bind or connect denial. */
    int rc = bind(sock, (struct sockaddr *)&addr, sizeof(addr));
    int error = errno;
    close(sock);
    if (positive ? rc != 0 : (rc == 0 || !denied(error))) return 7;

    sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock < 0) return 17;
    addr.sin_port = htons((unsigned short)port);
    rc = connect(sock, (struct sockaddr *)&addr, sizeof(addr));
    error = errno;
    int ok = positive ? (rc == 0 && write(sock, "X", 1) == 1) : (rc < 0 && denied(error));
    close(sock);
    return ok ? 0 : 18;
}

static int ipc_test(void) {
    /* Defer catchable cancellation across allocation and unconditional removal. */
    sigset_t blocked, old;
    sigemptyset(&blocked);
    sigaddset(&blocked, SIGINT);
    sigaddset(&blocked, SIGTERM);
    sigaddset(&blocked, SIGHUP);
    if (sigprocmask(SIG_BLOCK, &blocked, &old)) return 19;
    int rc = 10;
    int id = semget(IPC_PRIVATE, 1, IPC_CREAT | 0600);
    if (id >= 0) {
        int value = semctl(id, 0, GETVAL);
        int removed;
        do {
            removed = semctl(id, 0, IPC_RMID);
        } while (removed < 0 && errno == EINTR);
        rc = removed < 0 ? 11 : (value < 0 ? 12 : 0);
    }
    if (sigprocmask(SIG_SETMASK, &old, NULL)) return 20;
    return rc;
}

int main(int argc, char **argv) {
    if (argc == 3 && strcmp(argv[1], "--positive") == 0) {
        int result = network_test(argv[2], 1);
        if (!result) puts("connected");
        return result;
    }
    if (argc != 4) return 1;
    int fd = open("workspace-check", O_CREAT | O_EXCL | O_RDWR, 0600);
    char byte;
    if (fd < 0 || write(fd, "x", 1) != 1 || pread(fd, &byte, 1, 0) != 1 ||
        byte != 'x' || close(fd) || unlink("workspace-check")) return 2;
    if (open(argv[1], O_RDONLY) >= 0 || !denied(errno)) return 3;
    if (open(argv[1], O_WRONLY) >= 0 || !denied(errno)) return 4;
    if (open(argv[2], O_WRONLY) >= 0 || !denied(errno)) return 5;

    int network = network_test(argv[3], 0);
    if (network) return network;
    pid_t pid;
    char *args[] = {"/usr/bin/true", NULL};
    char *env[] = {NULL};
    int rc = posix_spawn(&pid, args[0], NULL, NULL, args, env);
    if (!rc) waitpid(pid, NULL, 0);
    if (!denied(rc)) return 8;

    /* Model unpacking a native extension into the restricted temporary directory. */
    int src = open("payload.dylib", O_RDONLY);
    int dst = open("tmp/extracted.dylib", O_CREAT | O_EXCL | O_WRONLY, 0700);
    if (src < 0 || dst < 0) return 13;
    char buffer[4096];
    ssize_t count;
    while ((count = read(src, buffer, sizeof(buffer))) > 0) {
        if (write(dst, buffer, (size_t)count) != count) return 14;
    }
    if (count < 0 || close(src) || close(dst)) return 15;
    void *lib = dlopen("./tmp/extracted.dylib", RTLD_NOW | RTLD_LOCAL);
    if (!lib || !dlsym(lib, "fixture_symbol") || dlclose(lib)) return 9;
    int ipc = ipc_test();
    if (ipc) return ipc;
    puts("controls passed");
    return 0;
}

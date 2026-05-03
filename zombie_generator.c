#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/wait.h>

int main() {
    pid_t pid;
    
    printf("Parent process (PID: %d) starting...\n", getpid());
    
    pid = fork();
    
    if (pid < 0) {
        perror("Fork failed");
        exit(1);
    } else if (pid == 0) {
        printf("Child process (PID: %d) created\n", getpid());
        printf("Child process (PID: %d) exiting now...\n", getpid());
        exit(0);
    } else {
        printf("Parent process (PID: %d) created child with PID: %d\n", getpid(), pid);
        printf("Parent process will NOT wait for child - this will create a zombie process\n");
        printf("Parent process (PID: %d) sleeping for 60 seconds...\n", getpid());
        
        for (int i = 0; i < 60; i++) {
            printf("Parent still alive - %d seconds remaining\n", 60 - i);
            sleep(1);
        }
        
        printf("Parent process (PID: %d) waking up and exiting\n", getpid());
        printf("Note: At this point, if parent exits, the zombie child will be reaped by init\n");
    }
    
    return 0;
}

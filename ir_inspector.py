#include <stdlib.h>
#include <stdio.h>

int *bad_return(void) {
    int local = 7;
    return &local;
}

int compute(int n) {
    int x;
    int arr[3];
    int *p = malloc(sizeof(int));
    *p = n;
    free(p);
    printf("%d\n", *p);
    free(p);
    if (x = n) {
        return arr[4] / 0;
        x = 3;
    }
    return x;
}

#include <stdlib.h>

int compute(int n) {
    int x = 0;
    int arr[3] = {1, 2, 3};
    int *p = malloc(sizeof(int));
    if (p == NULL) {
        return -1;
    }
    *p = n;
    x = arr[1] + *p;
    free(p);
    return x;
}

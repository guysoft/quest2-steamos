// Host-side replay: feed q2motion_capture rows on stdin, emit world rates.
#include <stdio.h>
#include "frame.h"

int main(void)
{
    struct frame_detector d = {0};
    long long stamp, read_time;
    int flags, count = 0;
    double q[4], p[3], rate[3];
    while (scanf("%lld%lld%d", &stamp, &read_time, &flags) == 3) {
        if (scanf("%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf", &q[1], &q[2], &q[3], &q[0],
                  p, p+1, p+2, rate, rate+1, rate+2) != 10) return 2;
        int before = d.frame;
        detect_frame(&d, stamp, q, rate);
        if (before != d.frame)
            fprintf(stderr, "%s at row %d\n", d.frame == 1 ? "HEAD" : "WORLD", count+1);
        if (d.frame >= 0) world_rate(q, rate);
        printf("%lld %lld %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n",
               stamp, read_time, flags, q[1], q[2], q[3], q[0],
               p[0], p[1], p[2], rate[0], rate[1], rate[2]);
        ++count;
    }
    return !feof(stdin) || !d.frame;
}

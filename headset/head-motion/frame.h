// Backport of upstream desk-420 (a8c22af): identify the angular velocity
// convention from successive orientations. Quaternions are w,x,y,z.
struct frame_detector {
    double prev[4], world_score, head_score;
    long long stamp;
    int samples, frame;  // 0 undecided, 1 head, -1 world
};

static void detect_frame(struct frame_detector *d, long long stamp,
                         const double q[4], const double rate[3])
{
    if (d->frame || stamp <= d->stamp) return;
    double x = rate[0], y = rate[1], z = rate[2];
    if (d->stamp && stamp - d->stamp < 50000000 && x*x + y*y + z*z > 0.09) {
        const double *p = d->prev;
        // Vector parts of q*inverse(p) and inverse(p)*q differ only
        // in the sign of the cross product. Allow q and -q.
        double sign = p[0]*q[0]+p[1]*q[1]+p[2]*q[2]+p[3]*q[3] < 0 ? -1 : 1;
        double common = p[0]*(x*q[1]+y*q[2]+z*q[3]) - q[0]*(x*p[1]+y*p[2]+z*p[3]);
        double cross = x*(p[2]*q[3]-p[3]*q[2]) + y*(p[3]*q[1]-p[1]*q[3])
                     + z*(p[1]*q[2]-p[2]*q[1]);
        d->world_score += sign*(common+cross);
        d->head_score += sign*(common-cross);
        if (++d->samples >= 200) {
            // A pure turn around a shared axis cannot distinguish the frames.
            if (d->head_score > 0 && d->head_score > 1.01*d->world_score) d->frame = 1;
            if (d->world_score > 0 && d->world_score > 1.01*d->head_score) d->frame = -1;
            if (!d->frame) {
                d->samples = 0;
                d->world_score = d->head_score = 0;
            }
        }
    }
    for (int i = 0; i < 4; ++i) d->prev[i] = q[i];
    d->stamp = stamp;
}

static void world_rate(const double q[4], double rate[3])
{
    double w = q[0], x = q[1], y = q[2], z = q[3];
    double tx = 2*(y*rate[2]-z*rate[1]), ty = 2*(z*rate[0]-x*rate[2]);
    double tz = 2*(x*rate[1]-y*rate[0]);
    rate[0] += w*tx + y*tz - z*ty;
    rate[1] += w*ty + z*tx - x*tz;
    rate[2] += w*tz + x*ty - y*tx;
}

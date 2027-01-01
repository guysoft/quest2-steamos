shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;

uniform vec2 offset_m;
uniform float separation_m;
uniform float magnification = 1.0;
uniform float radial;

void vertex() {
    // Godot multiview uses a common view and per-eye projection.
    // UV.x flags the horizon: keep its orientation but discard all translation.
    vec3 ray = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz - EYE_OFFSET;
    if (UV.x > 0.5) {
        ray = mat3(MODELVIEW_MATRIX) * VERTEX;
    } else {
        ray -= vec3((VIEW_INDEX == 0 ? -0.5 : 0.5) * separation_m,
                    offset_m.y, -offset_m.x);
    }
    vec2 slope = ray.xy / max(0.03, -ray.z);
    ray.xy *= magnification * (1.0 + radial * min(dot(slope, slope), 2.0));
    POSITION = PROJECTION_MATRIX * vec4(ray + EYE_OFFSET, 1.0);
}

void fragment() {
    ALBEDO = COLOR.rgb;
}

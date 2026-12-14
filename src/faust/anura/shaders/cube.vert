#version 450

layout(push_constant) uniform CubePushConstants {
    float time;
    float aspect;
} pushData;

layout(location = 0) out vec3 faceColor;

const vec3 positions[36] = vec3[](
    // Front (+Z)
    vec3(-1.0, -1.0,  1.0), vec3( 1.0, -1.0,  1.0), vec3( 1.0,  1.0,  1.0),
    vec3(-1.0, -1.0,  1.0), vec3( 1.0,  1.0,  1.0), vec3(-1.0,  1.0,  1.0),
    // Back (-Z)
    vec3( 1.0, -1.0, -1.0), vec3(-1.0, -1.0, -1.0), vec3(-1.0,  1.0, -1.0),
    vec3( 1.0, -1.0, -1.0), vec3(-1.0,  1.0, -1.0), vec3( 1.0,  1.0, -1.0),
    // Right (+X)
    vec3( 1.0, -1.0,  1.0), vec3( 1.0, -1.0, -1.0), vec3( 1.0,  1.0, -1.0),
    vec3( 1.0, -1.0,  1.0), vec3( 1.0,  1.0, -1.0), vec3( 1.0,  1.0,  1.0),
    // Left (-X)
    vec3(-1.0, -1.0, -1.0), vec3(-1.0, -1.0,  1.0), vec3(-1.0,  1.0,  1.0),
    vec3(-1.0, -1.0, -1.0), vec3(-1.0,  1.0,  1.0), vec3(-1.0,  1.0, -1.0),
    // Top (+Y)
    vec3(-1.0,  1.0,  1.0), vec3( 1.0,  1.0,  1.0), vec3( 1.0,  1.0, -1.0),
    vec3(-1.0,  1.0,  1.0), vec3( 1.0,  1.0, -1.0), vec3(-1.0,  1.0, -1.0),
    // Bottom (-Y)
    vec3(-1.0, -1.0, -1.0), vec3( 1.0, -1.0, -1.0), vec3( 1.0, -1.0,  1.0),
    vec3(-1.0, -1.0, -1.0), vec3( 1.0, -1.0,  1.0), vec3(-1.0, -1.0,  1.0)
);

const vec3 colors[6] = vec3[](
    vec3(0.96, 0.33, 0.30),
    vec3(0.93, 0.65, 0.26),
    vec3(0.30, 0.72, 0.57),
    vec3(0.29, 0.57, 0.91),
    vec3(0.66, 0.43, 0.85),
    vec3(0.90, 0.43, 0.66)
);

void main() {
    float angleY = pushData.time * 0.65;
    float angleX = pushData.time * 0.38;

    float cy = cos(angleY);
    float sy = sin(angleY);
    float cx = cos(angleX);
    float sx = sin(angleX);

    vec3 p = positions[gl_VertexIndex];

    // Rotate around X, then Y.
    p = vec3(p.x, cx * p.y - sx * p.z, sx * p.y + cx * p.z);
    p = vec3(cy * p.x + sy * p.z, p.y, -sy * p.x + cy * p.z);

    // A fixed camera looking down -Z.
    p.z -= 4.2;
    float depth = -p.z;

    // Vulkan clip-space depth is 0..1. The Y term is inverted for Vulkan.
    const float nearPlane = 0.1;
    const float farPlane = 100.0;
    const float focalLength = 2.1445069; // 1 / tan(25 degrees)
    float clipZ = (farPlane / (farPlane - nearPlane)) * depth
                - (farPlane * nearPlane / (farPlane - nearPlane));

    gl_Position = vec4(
        p.x * focalLength / pushData.aspect,
        -p.y * focalLength,
        clipZ,
        depth
    );
    faceColor = colors[gl_VertexIndex / 6];
}

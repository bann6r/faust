#version 450

layout(push_constant) uniform ScenePushConstants {
    vec4 cameraPositionYaw;
    vec4 cameraPitchAspectTime;
    vec4 projection;
} scene;

layout(location = 0) out vec3 faceColor;
layout(location = 1) out vec3 worldPosition;
layout(location = 2) flat out int isGround;

const vec3 positions[42] = vec3[](
    // Cube: six faces, two triangles per face.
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
    vec3(-1.0, -1.0, -1.0), vec3( 1.0, -1.0,  1.0), vec3(-1.0, -1.0,  1.0),

    // Ground plane: a 20 x 20 quad on the XZ plane at Y = 0.
    vec3(-10.0, 0.0, -10.0), vec3( 10.0, 0.0, -10.0), vec3( 10.0, 0.0,  10.0),
    vec3(-10.0, 0.0, -10.0), vec3( 10.0, 0.0,  10.0), vec3(-10.0, 0.0,  10.0)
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
    int vertexIndex = gl_VertexIndex;
    vec3 world = positions[vertexIndex];

    if (vertexIndex < 36) {
        // Spin around world Y so the cube keeps resting on the plane.
        float angle = scene.cameraPitchAspectTime.z * 0.55;
        float c = cos(angle);
        float s = sin(angle);
        world = vec3(c * world.x + s * world.z, world.y + 1.0,
                     -s * world.x + c * world.z);
        faceColor = colors[vertexIndex / 6];
        isGround = 0;
    } else {
        faceColor = vec3(0.14, 0.19, 0.22);
        isGround = 1;
    }

    worldPosition = world;

    float yaw = scene.cameraPositionYaw.w;
    float pitch = scene.cameraPitchAspectTime.x;
    float aspect = scene.cameraPitchAspectTime.y;
    vec3 cameraPosition = scene.cameraPositionYaw.xyz;

    vec3 forward = normalize(vec3(
        cos(pitch) * cos(yaw),
        sin(pitch),
        cos(pitch) * sin(yaw)
    ));
    vec3 right = normalize(cross(forward, vec3(0.0, 1.0, 0.0)));
    vec3 up = cross(right, forward);

    vec3 relative = world - cameraPosition;
    float viewX = dot(relative, right);
    float viewY = dot(relative, up);
    // Forward points from the camera into the scene, so visible points have positive depth.
    float depth = dot(relative, forward);

    float nearPlane = scene.projection.x;
    float farPlane = scene.projection.y;
    float focalLength = scene.projection.z;
    float clipZ = (farPlane / (farPlane - nearPlane)) * depth
                - (farPlane * nearPlane / (farPlane - nearPlane));

    // Vulkan's clip-space Y axis is inverted relative to the usual camera view.
    gl_Position = vec4(
        viewX * focalLength / aspect,
        -viewY * focalLength,
        clipZ,
        depth
    );
}

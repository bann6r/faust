#version 450

layout(push_constant) uniform ScenePushConstants {
    vec4 cameraPositionYaw;
    vec4 cameraPitchAspectTime; // .z was elapsed_time; rotation now comes from the model matrix.
    vec4 projection;
    mat4 model;
} scene; // 112 bytes total; must match PUSH_CONSTANT_SIZE in cube.py.

layout(location = 0) in vec3 inPosition;
layout(location = 1) in vec3 inColor;
layout(location = 2) in float inIsGround;
layout(location = 3) in vec3 inNormal;

layout(location = 0) out vec3 faceColor;
layout(location = 1) out vec3 worldPosition;
layout(location = 2) flat out int isGround;
layout(location = 3) out vec3 worldNormal;

void main() {
    vec3 world = (scene.model * vec4(inPosition, 1.0)).xyz;
    faceColor = inColor;
    isGround = inIsGround > 0.5 ? 1 : 0;
    worldPosition = world;
    // Model transforms are translation-only for now; apply mat3(scene.model) when rotation arrives.
    worldNormal = inNormal;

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

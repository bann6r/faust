#version 450

layout(location = 0) in vec3 faceColor;
layout(location = 1) in vec3 worldPosition;
layout(location = 2) flat in int isGround;
layout(location = 3) in vec3 worldNormal;
layout(location = 0) out vec4 outColor;

void main() {
    vec3 lightDir = normalize(vec3(0.5, 1.0, 0.3));
    float diffuse = max(dot(normalize(worldNormal), lightDir), 0.0);
    float lighting = 0.25 + 0.75 * diffuse;

    if (isGround == 1) {
        vec2 coordinates = worldPosition.xz;
        vec2 derivative = max(fwidth(coordinates), vec2(0.0001));
        vec2 gridDistance = abs(fract(coordinates - 0.5) - 0.5) / derivative;
        float gridLine = 1.0 - min(min(gridDistance.x, gridDistance.y), 1.0);
        vec3 ground = vec3(0.105, 0.135, 0.155);
        vec3 grid = vec3(0.24, 0.29, 0.31);
        outColor = vec4(mix(ground, grid, gridLine * 0.55) * lighting, 1.0);
    } else {
        outColor = vec4(faceColor * lighting, 1.0);
    }
}

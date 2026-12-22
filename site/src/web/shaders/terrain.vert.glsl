out vec3 vWorld;
out vec2 vUv;

void main() {
  vWorld = position;
  vUv = uv;
  gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0);
}

import ctypes
import glfw
import numpy as np
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader

# ─────────────────────────────────────────────
#  GLSL SHADERS
# ─────────────────────────────────────────────

VERTEX_SHADER = """
#version 330 core

layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aColor;

out vec3 fragColor;

uniform mat4 transform;

void main()
{
    gl_Position = transform * vec4(aPos, 1.0);
    fragColor = aColor;
}
"""

FRAGMENT_SHADER = """
#version 330 core

in vec3 fragColor;
out vec4 outColor;

void main()
{
    outColor = vec4(fragColor, 1.0);
}
"""

# ─────────────────────────────────────────────
#  SCENE GEOMETRY  (a simple house: body + roof)
# ─────────────────────────────────────────────
#
#  Each vertex: X, Y, Z,  R, G, B
#
vertices = np.array([
    # ── House body (a square) ──
    -0.4, -0.4,  0.0,   0.9, 0.7, 0.4,   # bottom-left   (warm beige)
     0.4, -0.4,  0.0,   0.9, 0.7, 0.4,   # bottom-right
     0.4,  0.1,  0.0,   0.9, 0.7, 0.4,   # top-right
    -0.4,  0.1,  0.0,   0.9, 0.7, 0.4,   # top-left

    # ── Door (small rectangle) ──
    -0.1, -0.4,  0.0,   0.5, 0.3, 0.1,
     0.1, -0.4,  0.0,   0.5, 0.3, 0.1,
     0.1, -0.1,  0.0,   0.5, 0.3, 0.1,
    -0.1, -0.1,  0.0,   0.5, 0.3, 0.1,

    # ── Roof (a triangle) ──
    -0.5,  0.1,  0.0,   0.8, 0.2, 0.2,   # left base     (brick red)
     0.5,  0.1,  0.0,   0.8, 0.2, 0.2,   # right base
     0.0,  0.55, 0.0,   0.95, 0.4, 0.4,  # apex (lighter red)

    # ── Sun (small triangle fan – 6 triangles → 6 outer verts + center) ──
    #  center
     0.72,  0.65, 0.0,   1.0, 0.9, 0.0,
    # outer ring (approx circle)
     0.72,  0.78, 0.0,   1.0, 1.0, 0.3,
     0.83,  0.70, 0.0,   1.0, 1.0, 0.3,
     0.81,  0.57, 0.0,   1.0, 1.0, 0.3,
     0.63,  0.52, 0.0,   1.0, 1.0, 0.3,
     0.61,  0.70, 0.0,   1.0, 1.0, 0.3,
     0.72,  0.78, 0.0,   1.0, 1.0, 0.3,   # close the fan
], dtype=np.float32)

# Index buffer
indices = np.array([
    # house body
    0, 1, 2,
    2, 3, 0,
    # door
    4, 5, 6,
    6, 7, 4,
    # roof
    8, 9, 10,
    # sun (fan)
    11, 12, 13,
    11, 13, 14,
    11, 14, 15,
    11, 15, 16,
    11, 16, 17,
    11, 17, 12,   # wrap back
], dtype=np.uint32)


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────

def main():
    # 1. Init GLFW
    if not glfw.init():
        raise RuntimeError("Failed to initialise GLFW")

    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, GL_TRUE)   # macOS

    window = glfw.create_window(800, 600, "CG Project – House Scene", None, None)
    if not window:
        glfw.terminate()
        raise RuntimeError("Failed to create GLFW window")

    glfw.make_context_current(window)
    glClearColor(0.53, 0.81, 0.98, 1.0)   # sky blue background

    # 2. Compile shaders
    shader = compileProgram(
        compileShader(VERTEX_SHADER,   GL_VERTEX_SHADER),
        compileShader(FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
    )

    # 3. Create VAO / VBO / EBO
    VAO = glGenVertexArrays(1)
    VBO = glGenBuffers(1)
    EBO = glGenBuffers(1)

    glBindVertexArray(VAO)

    # VBO
    glBindBuffer(GL_ARRAY_BUFFER, VBO)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)

    # EBO (Index Buffer)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, EBO)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)

    stride = 6 * vertices.itemsize   # 3 floats pos + 3 floats colour

    # position  → location 0
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)

    # colour    → location 1
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(3 * vertices.itemsize))
    glEnableVertexAttribArray(1)

    glBindVertexArray(0)

    # 4. Uniform location
    transform_loc = glGetUniformLocation(shader, "transform")

    # 5. Render loop
    angle = 0.0
    while not glfw.window_should_close(window):
        glfw.poll_events()
        glClear(GL_COLOR_BUFFER_BIT)

        glUseProgram(shader)

        # ── Dynamic transformation: gentle swing ──
        angle += 0.5
        rad = np.radians(angle)

        # Build a Z-rotation matrix
        c, s = np.cos(rad * 0.3), np.sin(rad * 0.3)   # slow rotation
        swing = 0.05 * np.sin(rad)                      # gentle translation swing

        # Column-major 4×4
        transform = np.array([
            [c,  -s,  0.0, swing],
            [s,   c,  0.0, 0.0 ],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=np.float32)

        glUniformMatrix4fv(transform_loc, 1, GL_TRUE, transform)

        glBindVertexArray(VAO)
        glDrawElements(GL_TRIANGLES, len(indices), GL_UNSIGNED_INT, None)
        glBindVertexArray(0)

        glfw.swap_buffers(window)

    # 6. Cleanup
    glDeleteVertexArrays(1, [VAO])
    glDeleteBuffers(1, [VBO])
    glDeleteBuffers(1, [EBO])
    glDeleteProgram(shader)
    glfw.terminate()


if __name__ == "__main__":
    main()

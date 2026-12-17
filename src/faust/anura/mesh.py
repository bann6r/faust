"""Reusable indexed mesh resources for Anura."""

from __future__ import annotations

import struct
from typing import Any

from .buffer import Buffer


VERTEX_STRIDE = 10 * 4
INDEX_SIZE = 4


class Mesh:
    """Own one vertex buffer and one uint32 index buffer."""

    def __init__(
        self,
        backend: Any,
        vertex_data: bytes,
        index_data: bytes,
    ) -> None:
        if not vertex_data or len(vertex_data) % VERTEX_STRIDE:
            raise ValueError(
                f"Vertex data must be non-empty and use a {VERTEX_STRIDE}-byte stride."
            )
        if not index_data or len(index_data) % INDEX_SIZE:
            raise ValueError("Index data must be non-empty uint32 values.")

        self.vertex_buffer: Buffer | None = None
        self.index_buffer: Buffer | None = None
        self.vertex_count = len(vertex_data) // VERTEX_STRIDE
        self.index_count = len(index_data) // INDEX_SIZE

        for (index,) in struct.iter_unpack("<I", index_data):
            if index >= self.vertex_count:
                raise ValueError(
                    f"Mesh index {index} is outside its {self.vertex_count} vertices."
                )

        vk = backend._vk
        try:
            self.vertex_buffer = Buffer.create(
                backend,
                vertex_data,
                vk.VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,
            )
            self.index_buffer = Buffer.create(
                backend,
                index_data,
                vk.VK_BUFFER_USAGE_INDEX_BUFFER_BIT,
            )
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        """Destroy both GPU buffers owned by this mesh."""
        if self.index_buffer is not None:
            self.index_buffer.close()
            self.index_buffer = None
        if self.vertex_buffer is not None:
            self.vertex_buffer.close()
            self.vertex_buffer = None

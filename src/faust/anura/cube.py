"""A small cube-and-ground scene renderer for Anura."""

from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from dataclasses import dataclass
from math import radians, tan
from typing import Any

from .camera import Camera
from .mesh import Mesh, VERTEX_STRIDE


PUSH_CONSTANT_SIZE = 112  # 48 bytes of camera data + 64 bytes for a model matrix.


@dataclass(frozen=True)
class RenderItem:
    """One draw of a reusable mesh with a model transform."""

    mesh: Mesh
    model_matrix: tuple[float, ...]


def _identity_matrix() -> tuple[float, ...]:
    """Return a 4x4 identity matrix in column-major order."""
    return (
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    )


def _translation_matrix(x: float, y: float, z: float) -> tuple[float, ...]:
    """Return a column-major 4x4 translation matrix."""
    return (
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        x, y, z, 1.0,
    )


def _pack_vertices(
    vertices: list[
        tuple[
            tuple[float, float, float],
            tuple[float, float, float],
            float,
            tuple[float, float, float],
        ]
    ],
) -> bytes:
    """Pack position, color, ground flag, and normal into the 40-byte vertex format."""
    return b"".join(
        struct.pack("<10f", *position, *color, is_ground, *normal)
        for position, color, is_ground, normal in vertices
    )


def _pack_indices(indices: list[int]) -> bytes:
    """Pack indices as little-endian unsigned 32-bit integers."""
    return struct.pack(f"<{len(indices)}I", *indices)


def _create_cube_mesh(backend: Any) -> Mesh:
    """Create the six-colored cube using 24 face-local vertices and 36 indices."""
    faces = (
        (
            (
                (-1.0, -1.0, 1.0), (1.0, -1.0, 1.0),
                (1.0, 1.0, 1.0), (-1.0, 1.0, 1.0),
            ),
            (0.96, 0.33, 0.30),
            (0.0, 0.0, 1.0),
        ),
        (
            (
                (1.0, -1.0, -1.0), (-1.0, -1.0, -1.0),
                (-1.0, 1.0, -1.0), (1.0, 1.0, -1.0),
            ),
            (0.93, 0.65, 0.26),
            (0.0, 0.0, -1.0),
        ),
        (
            (
                (1.0, -1.0, 1.0), (1.0, -1.0, -1.0),
                (1.0, 1.0, -1.0), (1.0, 1.0, 1.0),
            ),
            (0.30, 0.72, 0.57),
            (1.0, 0.0, 0.0),
        ),
        (
            (
                (-1.0, -1.0, -1.0), (-1.0, -1.0, 1.0),
                (-1.0, 1.0, 1.0), (-1.0, 1.0, -1.0),
            ),
            (0.29, 0.57, 0.91),
            (-1.0, 0.0, 0.0),
        ),
        (
            (
                (-1.0, 1.0, 1.0), (1.0, 1.0, 1.0),
                (1.0, 1.0, -1.0), (-1.0, 1.0, -1.0),
            ),
            (0.66, 0.43, 0.85),
            (0.0, 1.0, 0.0),
        ),
        (
            (
                (-1.0, -1.0, -1.0), (1.0, -1.0, -1.0),
                (1.0, -1.0, 1.0), (-1.0, -1.0, 1.0),
            ),
            (0.90, 0.43, 0.66),
            (0.0, -1.0, 0.0),
        ),
    )

    vertices = []
    indices = []
    for face_vertices, color, normal in faces:
        first_vertex = len(vertices)
        vertices.extend(
            (position, color, 0.0, normal)
            for position in face_vertices
        )
        indices.extend(
            (
                first_vertex,
                first_vertex + 1,
                first_vertex + 2,
                first_vertex,
                first_vertex + 2,
                first_vertex + 3,
            )
        )

    return Mesh(backend, _pack_vertices(vertices), _pack_indices(indices))


def _create_ground_mesh(backend: Any) -> Mesh:
    """Create the 20-by-20 ground quad with indexed triangles."""
    color = (0.14, 0.19, 0.22)
    normal = (0.0, 1.0, 0.0)
    positions = (
        (-10.0, 0.0, -10.0),
        (10.0, 0.0, -10.0),
        (10.0, 0.0, 10.0),
        (-10.0, 0.0, 10.0),
    )
    vertices = [(position, color, 1.0, normal) for position in positions]
    return Mesh(
        backend,
        _pack_vertices(vertices),
        _pack_indices([0, 1, 2, 0, 2, 3]),
    )


class CubeRenderer:
    """Render reusable cube and ground meshes into Anura's swapchain."""

    def __init__(self, backend: Any, camera: Camera | None = None) -> None:
        self.backend = backend
        self.vk = backend._vk
        self.device = backend.device
        self.extent = backend.extent
        self.camera = camera if camera is not None else Camera()
        self.meshes: list[Mesh] = []
        self.items: list[RenderItem] = []

        self.image_views: list[Any] = []
        self.depth_image = None
        self.depth_memory = None
        self.depth_view = None
        self.render_pass = None
        self.framebuffers: list[Any] = []
        self.pipeline_layout = None
        self.pipeline = None

        try:
            cube_mesh = _create_cube_mesh(backend)
            self.meshes.append(cube_mesh)
            ground_mesh = _create_ground_mesh(backend)
            self.meshes.append(ground_mesh)
            self.items = [
                RenderItem(
                    mesh=cube_mesh,
                    model_matrix=_translation_matrix(0.0, 1.0, 0.0),
                ),
                RenderItem(
                    mesh=cube_mesh,
                    model_matrix=_translation_matrix(3.0, 1.0, 0.0),
                ),
                RenderItem(
                    mesh=ground_mesh,
                    model_matrix=_identity_matrix(),
                ),
            ]

            self._create_swapchain_image_views()
            self._create_depth_resources()
            self._create_render_pass()
            self._create_framebuffers()
            self._create_pipeline()
        except Exception:
            self.close()
            raise

    def _create_swapchain_image_views(self) -> None:
        vk = self.vk
        for image in self.backend.swapchain_images:
            create_info = vk.VkImageViewCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,
                image=image,
                viewType=vk.VK_IMAGE_VIEW_TYPE_2D,
                format=self.backend.surface_format.format,
                components=vk.VkComponentMapping(
                    r=vk.VK_COMPONENT_SWIZZLE_IDENTITY,
                    g=vk.VK_COMPONENT_SWIZZLE_IDENTITY,
                    b=vk.VK_COMPONENT_SWIZZLE_IDENTITY,
                    a=vk.VK_COMPONENT_SWIZZLE_IDENTITY,
                ),
                subresourceRange=vk.VkImageSubresourceRange(
                    aspectMask=vk.VK_IMAGE_ASPECT_COLOR_BIT,
                    baseMipLevel=0,
                    levelCount=1,
                    baseArrayLayer=0,
                    layerCount=1,
                ),
            )
            self.image_views.append(vk.vkCreateImageView(self.device, create_info, None))

    def _find_memory_type(self, type_filter: int, properties: int) -> int:
        memory = self.vk.vkGetPhysicalDeviceMemoryProperties(
            self.backend.physical_device
        )
        for index in range(memory.memoryTypeCount):
            supported = bool(type_filter & (1 << index))
            flags = memory.memoryTypes[index].propertyFlags
            if supported and (flags & properties) == properties:
                return index
        raise RuntimeError(
            "Anura could not find a compatible Vulkan memory type for the depth buffer."
        )

    def _create_depth_resources(self) -> None:
        vk = self.vk
        depth_candidates = (
            vk.VK_FORMAT_D32_SFLOAT,
            vk.VK_FORMAT_D32_SFLOAT_S8_UINT,
            vk.VK_FORMAT_D24_UNORM_S8_UINT,
        )
        self.depth_format = None
        for candidate in depth_candidates:
            props = vk.vkGetPhysicalDeviceFormatProperties(
                self.backend.physical_device, candidate
            )
            if props.optimalTilingFeatures & vk.VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT:
                self.depth_format = candidate
                break

        if self.depth_format is None:
            raise RuntimeError("The selected GPU has no supported depth attachment format.")

        image_info = vk.VkImageCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,
            imageType=vk.VK_IMAGE_TYPE_2D,
            format=self.depth_format,
            extent=vk.VkExtent3D(
                width=self.extent.width,
                height=self.extent.height,
                depth=1,
            ),
            mipLevels=1,
            arrayLayers=1,
            samples=vk.VK_SAMPLE_COUNT_1_BIT,
            tiling=vk.VK_IMAGE_TILING_OPTIMAL,
            usage=vk.VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT,
            sharingMode=vk.VK_SHARING_MODE_EXCLUSIVE,
            initialLayout=vk.VK_IMAGE_LAYOUT_UNDEFINED,
        )
        self.depth_image = vk.vkCreateImage(self.device, image_info, None)
        requirements = vk.vkGetImageMemoryRequirements(self.device, self.depth_image)

        allocation_info = vk.VkMemoryAllocateInfo(
            sType=vk.VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
            allocationSize=requirements.size,
            memoryTypeIndex=self._find_memory_type(
                requirements.memoryTypeBits,
                vk.VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,
            ),
        )
        self.depth_memory = vk.vkAllocateMemory(self.device, allocation_info, None)
        vk.vkBindImageMemory(self.device, self.depth_image, self.depth_memory, 0)

        view_info = vk.VkImageViewCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,
            image=self.depth_image,
            viewType=vk.VK_IMAGE_VIEW_TYPE_2D,
            format=self.depth_format,
            components=vk.VkComponentMapping(
                r=vk.VK_COMPONENT_SWIZZLE_IDENTITY,
                g=vk.VK_COMPONENT_SWIZZLE_IDENTITY,
                b=vk.VK_COMPONENT_SWIZZLE_IDENTITY,
                a=vk.VK_COMPONENT_SWIZZLE_IDENTITY,
            ),
            subresourceRange=vk.VkImageSubresourceRange(
                aspectMask=vk.VK_IMAGE_ASPECT_DEPTH_BIT,
                baseMipLevel=0,
                levelCount=1,
                baseArrayLayer=0,
                layerCount=1,
            ),
        )
        self.depth_view = vk.vkCreateImageView(self.device, view_info, None)

    def _create_render_pass(self) -> None:
        vk = self.vk
        attachments = [
            vk.VkAttachmentDescription(
                format=self.backend.surface_format.format,
                samples=vk.VK_SAMPLE_COUNT_1_BIT,
                loadOp=vk.VK_ATTACHMENT_LOAD_OP_CLEAR,
                storeOp=vk.VK_ATTACHMENT_STORE_OP_STORE,
                stencilLoadOp=vk.VK_ATTACHMENT_LOAD_OP_DONT_CARE,
                stencilStoreOp=vk.VK_ATTACHMENT_STORE_OP_DONT_CARE,
                initialLayout=vk.VK_IMAGE_LAYOUT_UNDEFINED,
                finalLayout=vk.VK_IMAGE_LAYOUT_PRESENT_SRC_KHR,
            ),
            vk.VkAttachmentDescription(
                format=self.depth_format,
                samples=vk.VK_SAMPLE_COUNT_1_BIT,
                loadOp=vk.VK_ATTACHMENT_LOAD_OP_CLEAR,
                storeOp=vk.VK_ATTACHMENT_STORE_OP_DONT_CARE,
                stencilLoadOp=vk.VK_ATTACHMENT_LOAD_OP_DONT_CARE,
                stencilStoreOp=vk.VK_ATTACHMENT_STORE_OP_DONT_CARE,
                initialLayout=vk.VK_IMAGE_LAYOUT_UNDEFINED,
                finalLayout=vk.VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,
            ),
        ]
        color_ref = vk.VkAttachmentReference(
            attachment=0,
            layout=vk.VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
        )
        depth_ref = vk.VkAttachmentReference(
            attachment=1,
            layout=vk.VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL,
        )
        subpass = vk.VkSubpassDescription(
            pipelineBindPoint=vk.VK_PIPELINE_BIND_POINT_GRAPHICS,
            colorAttachmentCount=1,
            pColorAttachments=[color_ref],
            pDepthStencilAttachment=depth_ref,
        )
        dependency = vk.VkSubpassDependency(
            srcSubpass=vk.VK_SUBPASS_EXTERNAL,
            dstSubpass=0,
            srcStageMask=(
                vk.VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT
                | vk.VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT
            ),
            dstStageMask=(
                vk.VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT
                | vk.VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT
            ),
            srcAccessMask=0,
            dstAccessMask=(
                vk.VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT
                | vk.VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT
            ),
            dependencyFlags=0,
        )
        create_info = vk.VkRenderPassCreateInfo(
            sType=vk.VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,
            attachmentCount=len(attachments),
            pAttachments=attachments,
            subpassCount=1,
            pSubpasses=[subpass],
            dependencyCount=1,
            pDependencies=[dependency],
        )
        self.render_pass = vk.vkCreateRenderPass(self.device, create_info, None)

    def _create_framebuffers(self) -> None:
        vk = self.vk
        for image_view in self.image_views:
            create_info = vk.VkFramebufferCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,
                renderPass=self.render_pass,
                attachmentCount=2,
                pAttachments=[image_view, self.depth_view],
                width=self.extent.width,
                height=self.extent.height,
                layers=1,
            )
            self.framebuffers.append(
                vk.vkCreateFramebuffer(self.device, create_info, None)
            )

    def _compile_shader(self, source_name: str, output_dir: Path) -> bytes:
        compiler = shutil.which("glslc")
        if compiler is None:
            raise RuntimeError(
                "Anura needs glslc to compile its cube shaders. On Arch Linux, "
                "install it with: sudo pacman -S shaderc"
            )

        source = Path(__file__).parent / "shaders" / source_name
        output = output_dir / f"{source_name}.spv"
        result = subprocess.run(
            [
                compiler,
                "--target-env=vulkan1.0",
                str(source),
                "-o",
                str(output),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(
                f"Could not compile {source_name} with glslc:\n{detail}"
            )
        try:
            return output.read_bytes()
        except OSError as error:
            raise RuntimeError(f"Could not read compiled shader {output}: {error}") from error

    def _create_pipeline(self) -> None:
        vk = self.vk
        with tempfile.TemporaryDirectory(prefix="faust-shaders-") as directory:
            shader_dir = Path(directory)
            vertex_code = self._compile_shader("cube.vert", shader_dir)
            fragment_code = self._compile_shader("cube.frag", shader_dir)

        vertex_module = None
        fragment_module = None
        try:
            vertex_module = vk.vkCreateShaderModule(
                self.device,
                vk.VkShaderModuleCreateInfo(
                    sType=vk.VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
                    codeSize=len(vertex_code),
                    pCode=vertex_code,
                ),
                None,
            )
            fragment_module = vk.vkCreateShaderModule(
                self.device,
                vk.VkShaderModuleCreateInfo(
                    sType=vk.VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
                    codeSize=len(fragment_code),
                    pCode=fragment_code,
                ),
                None,
            )

            push_range = vk.VkPushConstantRange(
                stageFlags=vk.VK_SHADER_STAGE_VERTEX_BIT,
                offset=0,
                size=PUSH_CONSTANT_SIZE,
            )
            layout_info = vk.VkPipelineLayoutCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
                setLayoutCount=0,
                pSetLayouts=None,
                pushConstantRangeCount=1,
                pPushConstantRanges=[push_range],
            )
            self.pipeline_layout = vk.vkCreatePipelineLayout(
                self.device, layout_info, None
            )

            stages = [
                vk.VkPipelineShaderStageCreateInfo(
                    sType=vk.VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,
                    stage=vk.VK_SHADER_STAGE_VERTEX_BIT,
                    module=vertex_module,
                    pName="main",
                ),
                vk.VkPipelineShaderStageCreateInfo(
                    sType=vk.VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,
                    stage=vk.VK_SHADER_STAGE_FRAGMENT_BIT,
                    module=fragment_module,
                    pName="main",
                ),
            ]
            vertex_binding = vk.VkVertexInputBindingDescription(
                binding=0,
                stride=VERTEX_STRIDE,
                inputRate=vk.VK_VERTEX_INPUT_RATE_VERTEX,
            )
            vertex_attributes = [
                vk.VkVertexInputAttributeDescription(
                    location=0,
                    binding=0,
                    format=vk.VK_FORMAT_R32G32B32_SFLOAT,
                    offset=0,
                ),
                vk.VkVertexInputAttributeDescription(
                    location=1,
                    binding=0,
                    format=vk.VK_FORMAT_R32G32B32_SFLOAT,
                    offset=12,
                ),
                vk.VkVertexInputAttributeDescription(
                    location=2,
                    binding=0,
                    format=vk.VK_FORMAT_R32_SFLOAT,
                    offset=24,
                ),
                vk.VkVertexInputAttributeDescription(
                    location=3,
                    binding=0,
                    format=vk.VK_FORMAT_R32G32B32_SFLOAT,
                    offset=28,
                ),
            ]
            vertex_input = vk.VkPipelineVertexInputStateCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO,
                vertexBindingDescriptionCount=1,
                pVertexBindingDescriptions=[vertex_binding],
                vertexAttributeDescriptionCount=len(vertex_attributes),
                pVertexAttributeDescriptions=vertex_attributes,
            )
            input_assembly = vk.VkPipelineInputAssemblyStateCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
                topology=vk.VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST,
                primitiveRestartEnable=vk.VK_FALSE,
            )
            viewport_state = vk.VkPipelineViewportStateCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,
                viewportCount=1,
                pViewports=None,
                scissorCount=1,
                pScissors=None,
            )
            dynamic_states = [
                vk.VK_DYNAMIC_STATE_VIEWPORT,
                vk.VK_DYNAMIC_STATE_SCISSOR,
            ]
            dynamic_state_info = vk.VkPipelineDynamicStateCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO,
                dynamicStateCount=len(dynamic_states),
                pDynamicStates=dynamic_states,
            )
            rasterization = vk.VkPipelineRasterizationStateCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,
                depthClampEnable=vk.VK_FALSE,
                rasterizerDiscardEnable=vk.VK_FALSE,
                polygonMode=vk.VK_POLYGON_MODE_FILL,
                cullMode=vk.VK_CULL_MODE_NONE,
                frontFace=vk.VK_FRONT_FACE_COUNTER_CLOCKWISE,
                depthBiasEnable=vk.VK_FALSE,
                lineWidth=1.0,
            )
            multisampling = vk.VkPipelineMultisampleStateCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,
                rasterizationSamples=vk.VK_SAMPLE_COUNT_1_BIT,
                sampleShadingEnable=vk.VK_FALSE,
            )
            depth_state = vk.VkPipelineDepthStencilStateCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO,
                depthTestEnable=vk.VK_TRUE,
                depthWriteEnable=vk.VK_TRUE,
                depthCompareOp=vk.VK_COMPARE_OP_LESS,
                depthBoundsTestEnable=vk.VK_FALSE,
                stencilTestEnable=vk.VK_FALSE,
                minDepthBounds=0.0,
                maxDepthBounds=1.0,
            )
            blend_attachment = vk.VkPipelineColorBlendAttachmentState(
                blendEnable=vk.VK_FALSE,
                srcColorBlendFactor=vk.VK_BLEND_FACTOR_ONE,
                dstColorBlendFactor=vk.VK_BLEND_FACTOR_ZERO,
                colorBlendOp=vk.VK_BLEND_OP_ADD,
                srcAlphaBlendFactor=vk.VK_BLEND_FACTOR_ONE,
                dstAlphaBlendFactor=vk.VK_BLEND_FACTOR_ZERO,
                alphaBlendOp=vk.VK_BLEND_OP_ADD,
                colorWriteMask=(
                    vk.VK_COLOR_COMPONENT_R_BIT
                    | vk.VK_COLOR_COMPONENT_G_BIT
                    | vk.VK_COLOR_COMPONENT_B_BIT
                    | vk.VK_COLOR_COMPONENT_A_BIT
                ),
            )
            blend_state = vk.VkPipelineColorBlendStateCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,
                logicOpEnable=vk.VK_FALSE,
                attachmentCount=1,
                pAttachments=[blend_attachment],
                blendConstants=[0.0, 0.0, 0.0, 0.0],
            )
            pipeline_info = vk.VkGraphicsPipelineCreateInfo(
                sType=vk.VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,
                stageCount=len(stages),
                pStages=stages,
                pVertexInputState=vertex_input,
                pInputAssemblyState=input_assembly,
                pViewportState=viewport_state,
                pRasterizationState=rasterization,
                pMultisampleState=multisampling,
                pDepthStencilState=depth_state,
                pColorBlendState=blend_state,
                pDynamicState=dynamic_state_info,
                layout=self.pipeline_layout,
                renderPass=self.render_pass,
                subpass=0,
                basePipelineHandle=vk.VK_NULL_HANDLE,
                basePipelineIndex=-1,
            )
            self.pipeline = vk.vkCreateGraphicsPipelines(
                self.device,
                vk.VK_NULL_HANDLE,
                1,
                [pipeline_info],
                None,
            )[0]
        finally:
            if vertex_module is not None:
                vk.vkDestroyShaderModule(self.device, vertex_module, None)
            if fragment_module is not None:
                vk.vkDestroyShaderModule(self.device, fragment_module, None)

    def recreate_swapchain(self) -> None:
        """Rebuild swapchain-dependent resources after a framebuffer resize."""
        vk = self.vk
        vk.vkDeviceWaitIdle(self.device)
        old_surface_format = self.backend.surface_format.format
        old_depth_format = self.depth_format

        for framebuffer in reversed(self.framebuffers):
            vk.vkDestroyFramebuffer(self.device, framebuffer, None)
        self.framebuffers.clear()

        for image_view in reversed(self.image_views):
            vk.vkDestroyImageView(self.device, image_view, None)
        self.image_views.clear()

        if self.depth_view is not None:
            vk.vkDestroyImageView(self.device, self.depth_view, None)
            self.depth_view = None
        if self.depth_image is not None:
            vk.vkDestroyImage(self.device, self.depth_image, None)
            self.depth_image = None
        if self.depth_memory is not None:
            vk.vkFreeMemory(self.device, self.depth_memory, None)
            self.depth_memory = None

        self.backend.recreate_swapchain()
        self.extent = self.backend.extent
        self._create_swapchain_image_views()
        self._create_depth_resources()

        formats_changed = (
            self.backend.surface_format.format != old_surface_format
            or self.depth_format != old_depth_format
        )
        if formats_changed:
            if self.pipeline is not None:
                vk.vkDestroyPipeline(self.device, self.pipeline, None)
                self.pipeline = None
            if self.pipeline_layout is not None:
                vk.vkDestroyPipelineLayout(self.device, self.pipeline_layout, None)
                self.pipeline_layout = None
            if self.render_pass is not None:
                vk.vkDestroyRenderPass(self.device, self.render_pass, None)
                self.render_pass = None
            self._create_render_pass()
            self._create_pipeline()

        self._create_framebuffers()

    def render_frame(self, elapsed_time: float) -> None:
        """Draw the cube and ground plane from the active camera, then present."""
        vk = self.vk
        image_index = self.backend._acquire_next_image(
            self.device,
            self.backend.swapchain,
            vk.UINT64_MAX,
            self.backend.image_available,
            vk.VK_NULL_HANDLE,
        )

        command = self.backend.command_buffer
        vk.vkResetCommandBuffer(command, 0)
        vk.vkBeginCommandBuffer(
            command,
            vk.VkCommandBufferBeginInfo(
                sType=vk.VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
                flags=vk.VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT,
            ),
        )

        clear_values = [
            vk.VkClearValue(
                color=vk.VkClearColorValue(float32=[0.035, 0.045, 0.065, 1.0])
            ),
            vk.VkClearValue(
                depthStencil=vk.VkClearDepthStencilValue(depth=1.0, stencil=0)
            ),
        ]
        render_begin = vk.VkRenderPassBeginInfo(
            sType=vk.VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,
            renderPass=self.render_pass,
            framebuffer=self.framebuffers[image_index],
            renderArea=vk.VkRect2D(
                offset=vk.VkOffset2D(x=0, y=0),
                extent=self.extent,
            ),
            clearValueCount=len(clear_values),
            pClearValues=clear_values,
        )
        vk.vkCmdBeginRenderPass(
            command, render_begin, vk.VK_SUBPASS_CONTENTS_INLINE
        )
        vk.vkCmdBindPipeline(
            command,
            vk.VK_PIPELINE_BIND_POINT_GRAPHICS,
            self.pipeline,
        )

        vk.vkCmdSetViewport(
            command,
            0,
            1,
            [
                vk.VkViewport(
                    x=0.0,
                    y=0.0,
                    width=float(self.extent.width),
                    height=float(self.extent.height),
                    minDepth=0.0,
                    maxDepth=1.0,
                )
            ],
        )
        vk.vkCmdSetScissor(
            command,
            0,
            1,
            [
                vk.VkRect2D(
                    offset=vk.VkOffset2D(x=0, y=0),
                    extent=self.extent,
                )
            ],
        )

        aspect = float(self.extent.width) / float(self.extent.height)
        camera_x, camera_y, camera_z = self.camera.position
        camera_data = [
            camera_x,
            camera_y,
            camera_z,
            radians(self.camera.yaw_degrees),
            radians(self.camera.pitch_degrees),
            aspect,
            float(elapsed_time),
            0.0,
            self.camera.near_clip,
            self.camera.far_clip,
            1.0 / tan(radians(self.camera.field_of_view) * 0.5),
            0.0,
        ]
        for item in self.items:
            push_data = vk.ffi.new(
                "float[28]",
                [*camera_data, *item.model_matrix],
            )
            vk.vkCmdPushConstants(
                command,
                self.pipeline_layout,
                vk.VK_SHADER_STAGE_VERTEX_BIT,
                0,
                PUSH_CONSTANT_SIZE,
                push_data,
            )
            vk.vkCmdBindVertexBuffers(
                command,
                0,
                1,
                [item.mesh.vertex_buffer.handle],
                [0],
            )
            vk.vkCmdBindIndexBuffer(
                command,
                item.mesh.index_buffer.handle,
                0,
                vk.VK_INDEX_TYPE_UINT32,
            )
            vk.vkCmdDrawIndexed(
                command,
                item.mesh.index_count,
                1,
                0,
                0,
                0,
            )

        vk.vkCmdEndRenderPass(command)
        vk.vkEndCommandBuffer(command)

        submit_info = vk.VkSubmitInfo(
            sType=vk.VK_STRUCTURE_TYPE_SUBMIT_INFO,
            waitSemaphoreCount=1,
            pWaitSemaphores=[self.backend.image_available],
            pWaitDstStageMask=[vk.VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT],
            commandBufferCount=1,
            pCommandBuffers=[command],
            signalSemaphoreCount=1,
            pSignalSemaphores=[self.backend.render_finished],
        )
        vk.vkQueueSubmit(
            self.backend.graphics_queue,
            1,
            [submit_info],
            vk.VK_NULL_HANDLE,
        )

        present_info = vk.VkPresentInfoKHR(
            sType=vk.VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,
            waitSemaphoreCount=1,
            pWaitSemaphores=[self.backend.render_finished],
            swapchainCount=1,
            pSwapchains=[self.backend.swapchain],
            pImageIndices=[image_index],
            pResults=None,
        )
        self.backend._queue_present(self.backend.present_queue, present_info)
        # One frame in flight keeps the first implementation simple and safe.
        vk.vkQueueWaitIdle(self.backend.present_queue)

    def close(self) -> None:
        """Destroy cube pipeline resources before the backend is closed."""
        if self.device is None:
            return

        vk = self.vk
        try:
            vk.vkDeviceWaitIdle(self.device)
        except Exception:
            pass

        for mesh in reversed(self.meshes):
            mesh.close()
        self.meshes.clear()
        self.items.clear()

        for framebuffer in reversed(self.framebuffers):
            vk.vkDestroyFramebuffer(self.device, framebuffer, None)
        self.framebuffers.clear()

        if self.pipeline is not None:
            vk.vkDestroyPipeline(self.device, self.pipeline, None)
            self.pipeline = None
        if self.pipeline_layout is not None:
            vk.vkDestroyPipelineLayout(self.device, self.pipeline_layout, None)
            self.pipeline_layout = None
        if self.render_pass is not None:
            vk.vkDestroyRenderPass(self.device, self.render_pass, None)
            self.render_pass = None

        for image_view in reversed(self.image_views):
            vk.vkDestroyImageView(self.device, image_view, None)
        self.image_views.clear()

        if self.depth_view is not None:
            vk.vkDestroyImageView(self.device, self.depth_view, None)
            self.depth_view = None
        if self.depth_image is not None:
            vk.vkDestroyImage(self.device, self.depth_image, None)
            self.depth_image = None
        if self.depth_memory is not None:
            vk.vkFreeMemory(self.device, self.depth_memory, None)
            self.depth_memory = None

    def __enter__(self) -> CubeRenderer:
        if self.pipeline is None:
            raise RuntimeError("Anura's cube pipeline was not initialized.")
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

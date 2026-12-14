# Faust Project System — Design Draft

**Status:** Proposal / not implemented  
**Scope:** Project creation, opening, levels, models, Fauscript scripts, and 3D asset importing.

This document records the current direction for Faust's project workflow. It is a design draft, not a claim that these systems already exist.

## 1. Core principles

- Faust owns its project, level, model, object, and resource systems.
- A project is a directory with a `project.fstproj` descriptor.
- Projects are editable folders, not opaque archives.
- The editor workflow may take inspiration from Godot's project manager and Roblox Studio's Explorer / object hierarchy.
- **A 3D file must not automatically become one flattened mesh.** Preserve separable content whenever the source format and importer expose it.
- Faust's custom programming language is **Fauscript**. Its external source files use the `.fsc` extension.

## 2. Project layout

Proposed example:

```text
MyGame/
├── project.fstproj
├── levels/
│   ├── MainMenu/
│   │   └── MainMenu.fstlvl
│   └── World/
│       └── World.fstlvl
├── assets/
│   ├── models/
│   ├── textures/
│   ├── materials/
│   └── audio/
└── .faust/
    └── cache/
```

The exact folder names can remain user-editable. Faust should not require every project to use every suggested folder.

## 3. Project descriptor: `project.fstproj`

The `.fstproj` file is the project descriptor, similar in purpose to a Godot project file. It lives at the project root and contains project identity and settings; it does not package all project content into one file.

Initial format proposal: UTF-8 JSON with a version field.

```json
{
  "format_version": 1,
  "project": {
    "name": "MyGame"
  },
  "application": {
    "title": "My Game",
    "width": 1280,
    "height": 720
  },
  "startup": {
    "level": ""
  },
  "rendering": {
    "renderer": "Anura"
  }
}
```

The schema is provisional. The loader must validate it and show actionable errors for missing, malformed, or unsupported project files.

## 4. Project manager and lifecycle

The intended workflow:

1. Launch Faust into a project manager (final launch behavior is still to be decided).
2. Create a project by choosing a name and directory; Faust creates the descriptor and starter folders.
3. Open an existing project by selecting its `.fstproj` file or project directory.
4. Import a project by locating its `.fstproj` file; importing should register/open the project, not flatten or rewrite its contents.
5. Show recently opened projects, with missing paths handled gracefully.

Opening a project should validate the descriptor, determine the project root, initialize a project context, and then open the editor.

## 5. Levels, not scenes

Faust's editable/playable environment unit is called a **Level**. Do not call these scenes in the user-facing editor or project format.

The level file extension is **`.fstlvl`**.

A level stores a hierarchy of objects and references to resources. It should support nested objects and models, transforms, properties, and script attachments. A level may reference reusable models rather than copying their source data into every level.

## 6. Objects and models

The hierarchy should feel familiar to Roblox Studio's Explorer:

- **Object:** an individual entity/node in a level.
- **Model:** a reusable, nestable collection of objects; it can contain other models and script attachments.
- **Level:** the root editable environment containing objects and models.
- **Resource / asset:** external content such as mesh data, textures, materials, and audio.

A model should be saveable independently and reusable in multiple levels. Its hierarchy and child relationships should be preserved when instantiated.

Proposed model extension: `.fstmodel`. This is a proposal, not a finalized serialization format.

## 7. Fauscript and script attachments

Faust's custom programming language is named **Fauscript**. External Fauscript source files use the **`.fsc`** extension.

Scripts should not be forced into one global `scripts/` directory. A Fauscript script may be:
- attached to an object;
- attached to a model;
- attached to a level; or
- stored as a separate `.fsc` file and referenced by one of those owners.

The editor should make script ownership visible in the hierarchy / inspector. A script may be stored externally as a `.fsc` file or embedded as script source within a model/level file when appropriate. Embedded source is still Fauscript; `.fsc` is the external source-file extension.

The language syntax, runtime, module/import system, and exact serialization of embedded scripts remain separate design decisions.

## 8. 3D asset importing: preserve separable content

**Important requirement:** importing a 3D file must not blindly combine the entire file into one mesh.

When the source format and importer expose separate objects, nodes, or mesh primitives, Faust should import them as separate, individually addressable objects / mesh resources while preserving their source hierarchy.

For example, a file containing a robot with a body, head, arms, and legs should not automatically become one indivisible mesh if those parts are separate in the source.

Importer expectations:

- Preserve node / object hierarchy and parent-child relationships.
- Preserve local transforms.
- Preserve separate mesh primitives or objects where the format exposes them.
- Preserve material assignments and texture references where supported.
- Preserve names from the source file when possible.
- Allow a node with no mesh (for example, an organizational or transform node) to remain in the hierarchy.
- Avoid destructive flattening or automatic mesh merging by default.
- If a format genuinely contains only one mesh, importing one mesh is correct.
- Any future merge / flatten operation should be an explicit user choice, not the default import behavior.

The importer should distinguish the source asset from the imported representation. Faust may cache processed data under `.faust/cache/`, but should not silently modify the original source file.

## 9. Editor implications

The editor should expose the level hierarchy in an Explorer-like panel. Users should be able to expand models, inspect individual objects, see attached Fauscript scripts, and select individual imported meshes when the source format supports that separation.

Selecting an object should show its properties and transform in the Inspector. Selecting a mesh-bearing object should expose its mesh and material references without hiding the rest of the model hierarchy.

## 10. Proposed implementation boundaries

Keep these responsibilities separate:

- **Project Manager:** create, import, open, recent-project list.
- **Project System:** descriptor parsing, schema validation, project root, settings, path resolution.
- **Level System:** load/save `.fstlvl` level hierarchy.
- **Object / Model System:** hierarchy, reusable model instances, ownership.
- **Fauscript System:** language source files, script attachments, and eventual runtime.
- **Asset Importers:** parse supported formats and preserve separable source content.
- **Asset Database / Cache:** track imported resources and generated cache data.

Anura remains the rendering subsystem. It consumes mesh, material, and other resource data; it should not own project-file parsing or the editor's project lifecycle.

## 11. Open design decisions

These should be settled before the file formats and user interface are treated as stable:

- Should the project manager always appear at launch, or only when no project is already selected?
- Should `.fstlvl` and model files use JSON, a binary format, or a versioned hybrid?
- Which 3D formats are in the first importer milestone?
- How should embedded Fauscript source be serialized, and how should external `.fsc` references be resolved?
- Should importing create editable native model data immediately, or keep a source-file link plus generated imported resources?
- What syntax, runtime, and module system should Fauscript use?

## 12. First useful milestone

A minimal vertical slice should prove the workflow end-to-end:

1. Create a project and write `project.fstproj`.
2. Close Faust and reopen that project.
3. Create and save a level as `.fstlvl`.
4. Attach a Fauscript script or reference an external `.fsc` file.
5. Import a multi-part 3D asset and inspect its hierarchy.
6. Select an individual imported mesh/object in the hierarchy.
7. Save, close, and reopen the level without losing hierarchy or references.

Only after this workflow is reliable should the project system be considered ready for broader editor features.

well cover more about fauscript later in fauscript-draft.md

# faust project system — design draft

**status:** proposal / not implemented  
**scope:** project creation, opening, levels, models, fauscript scripts, and 3d asset importing.

this document records the current direction for faust's project workflow. it is a design draft, not a claim that these systems already exist.

## 1. core principles

- faust owns its project, level, model, object, and resource systems.
- a project is a directory with a `project.fstproj` descriptor.
- projects are editable folders, not opaque archives.
- the editor workflow may take inspiration from godot's project manager and roblox studio's explorer / object hierarchy.
- **a 3d file must not automatically become one flattened mesh.** preserve separable content whenever the source format and importer expose it.
- faust's custom programming language is **fauscript**. its external source files use the `.fsc` extension.

## 2. project layout

proposed example:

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

the exact folder names can remain user-editable. faust should not require every project to use every suggested folder.

## 3. project descriptor: `project.fstproj`

the `.fstproj` file is the project descriptor, similar in purpose to a godot project file. it lives at the project root and contains project identity and settings; it does not package all project content into one file.

initial format proposal: utf-8 json with a version field.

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

the schema is provisional. the loader must validate it and show actionable errors for missing, malformed, or unsupported project files.

## 4. project manager and lifecycle

the intended workflow:

1. launch faust into a project manager (final launch behavior is still to be decided).
2. create a project by choosing a name and directory; faust creates the descriptor and starter folders.
3. open an existing project by selecting its `.fstproj` file or project directory.
4. import a project by locating its `.fstproj` file; importing should register/open the project, not flatten or rewrite its contents.
5. show recently opened projects, with missing paths handled gracefully.

opening a project should validate the descriptor, determine the project root, initialize a project context, and then open the editor.

## 5. levels, not scenes

faust's editable/playable environment unit is called a **level**. do not call these scenes in the user-facing editor or project format.

the level file extension is **`.fstlvl`**.

a level stores a hierarchy of objects and references to resources. it should support nested objects and models, transforms, properties, and script attachments. a level may reference reusable models rather than copying their source data into every level.

## 6. objects and models

the hierarchy should feel familiar to roblox studio's explorer:

- **object:** an individual entity/node in a level.
- **model:** a reusable, nestable collection of objects; it can contain other models and script attachments.
- **level:** the root editable environment containing objects and models.
- **resource / asset:** external content such as mesh data, textures, materials, and audio.

a model should be saveable independently and reusable in multiple levels. its hierarchy and child relationships should be preserved when instantiated.

proposed model extension: `.fstmodel`. this is a proposal, not a finalized serialization format.

## 7. fauscript and script attachments

faust's custom programming language is named **fauscript**. external fauscript source files use the **`.fsc`** extension.

scripts should not be forced into one global `scripts/` directory. a fauscript script may be:
- attached to an object;
- attached to a model;
- attached to a level; or
- stored as a separate `.fsc` file and referenced by one of those owners.

the editor should make script ownership visible in the hierarchy / inspector. a script may be stored externally as a `.fsc` file or embedded as script source within a model/level file when appropriate. embedded source is still fauscript; `.fsc` is the external source-file extension.

the language syntax, runtime, module/import system, and exact serialization of embedded scripts remain separate design decisions.

## 8. 3d asset importing: preserve separable content

**important requirement:** importing a 3d file must not blindly combine the entire file into one mesh.

when the source format and importer expose separate objects, nodes, or mesh primitives, faust should import them as separate, individually addressable objects / mesh resources while preserving their source hierarchy.

for example, a file containing a robot with a body, head, arms, and legs should not automatically become one indivisible mesh if those parts are separate in the source.

importer expectations:

- preserve node / object hierarchy and parent-child relationships.
- preserve local transforms.
- preserve separate mesh primitives or objects where the format exposes them.
- preserve material assignments and texture references where supported.
- preserve names from the source file when possible.
- allow a node with no mesh (for example, an organizational or transform node) to remain in the hierarchy.
- avoid destructive flattening or automatic mesh merging by default.
- if a format genuinely contains only one mesh, importing one mesh is correct.
- any future merge / flatten operation should be an explicit user choice, not the default import behavior.

the importer should distinguish the source asset from the imported representation. faust may cache processed data under `.faust/cache/`, but should not silently modify the original source file.

## 9. editor implications

the editor should expose the level hierarchy in an explorer-like panel. users should be able to expand models, inspect individual objects, see attached fauscript scripts, and select individual imported meshes when the source format supports that separation.

selecting an object should show its properties and transform in the inspector. selecting a mesh-bearing object should expose its mesh and material references without hiding the rest of the model hierarchy.

## 10. proposed implementation boundaries

keep these responsibilities separate:

- **project manager:** create, import, open, recent-project list.
- **project system:** descriptor parsing, schema validation, project root, settings, path resolution.
- **level system:** load/save `.fstlvl` level hierarchy.
- **object / model system:** hierarchy, reusable model instances, ownership.
- **fauscript system:** language source files, script attachments, and eventual runtime.
- **asset importers:** parse supported formats and preserve separable source content.
- **asset database / cache:** track imported resources and generated cache data.

anura remains the rendering subsystem. it consumes mesh, material, and other resource data; it should not own project-file parsing or the editor's project lifecycle.

## 11. open design decisions

these should be settled before the file formats and user interface are treated as stable:

- should the project manager always appear at launch, or only when no project is already selected?
- should `.fstlvl` and model files use json, a binary format, or a versioned hybrid?
- which 3d formats are in the first importer milestone?
- how should embedded fauscript source be serialized, and how should external `.fsc` references be resolved?
- should importing create editable native model data immediately, or keep a source-file link plus generated imported resources?
- what syntax, runtime, and module system should fauscript use?

## 12. first useful milestone

a minimal vertical slice should prove the workflow end-to-end:

1. create a project and write `project.fstproj`.
2. close faust and reopen that project.
3. create and save a level as `.fstlvl`.
4. attach a fauscript script or reference an external `.fsc` file.
5. import a multi-part 3d asset and inspect its hierarchy.
6. select an individual imported mesh/object in the hierarchy.
7. save, close, and reopen the level without losing hierarchy or references.

only after this workflow is reliable should the project system be considered ready for broader editor features.

well cover more about fauscript later in fauscript-draft.md

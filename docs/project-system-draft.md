# faust project system — design draft

**status:** proposal / not implemented  
**scope:** project structure, levels, model resources, source resolution, fauscript, and 3d asset importing.

this document records the current direction for faust's project workflow. it is a design draft, not a claim that these systems already exist. exact file grammars are still being designed.

## 1. core principles

- faust owns its project, level, model, object, and resource systems.
- projects are ordinary, editable directories, not opaque archives.
- project, level, and model files must be human-readable UTF-8 text using faust's own syntax, not opaque binary data or generic JSON/YAML.
- **every model has a source.** that source may be a built-in faust resource or an external asset.
- a 3d file must not automatically become one flattened mesh. preserve separable content whenever the source format and importer expose it.
- faust's custom programming language is **fauscript**. its external source files use the **.fsc** extension.
- anura is the rendering subsystem; it does not parse project, level, or model files.

## 2. project layout

the first small test project is intentionally simple:

~~~text
test/
├── CubeMesh1.fsm
├── CubeMesh2.fsm
└── main.fsl
~~~

the two .fsm files represent two model resources, each sourcing the built-in faust cube mesh. main.fsl is the level that uses those model resources.

this is a test fixture, not a required layout for every real project. projects should be able to grow naturally: users can add folders and organize their own assets rather than being forced to create predefined assets/, models/, or configs/ directories.

a fuller project may also contain:

- **project.fsp:** project identity and project-level settings.
- **game.conf:** game configuration, including gameplay-related settings such as Lightning and Animations.
- **.fsl files:** levels.
- **.fsm files:** model definitions.
- **.fsc files:** external fauscript source.
- source assets such as FBX, GLB, textures, and audio.

the project descriptor and gameplay configuration have different jobs: .fsp describes the project, while game.conf holds game configuration. the exact placement and syntax of these files still need to be settled.

## 3. project descriptor: project.fsp

the .fsp file is the project descriptor, similar in purpose to a godot project file. it describes project identity and project-level settings; it does not package all project content into one file.

the format must be human-readable UTF-8 and use faust's own text syntax. the exact grammar, keys, comments, quoting rules, and versioning have not been finalized. do not implement a JSON or YAML schema as a substitute for that design.

the loader should eventually validate the descriptor and provide actionable errors for missing, malformed, or unsupported project files.

## 4. project manager and lifecycle

the intended workflow:

1. launch faust into a project manager (final launch behavior is still to be decided).
2. create a project by choosing a name and directory.
3. open an existing project by selecting its project descriptor or project directory.
4. import a project by locating its descriptor; importing should register/open the project, not flatten or rewrite its contents.
5. show recently opened projects, with missing paths handled gracefully.

opening a project should validate its descriptor, determine the project root, initialize a project context, and then open the editor.

## 5. levels

faust's editable/playable environment unit is called a **level**. do not call these scenes in the user-facing editor or project format.

the level file extension is **.fsl**.

a level stores its object hierarchy and references to model resources such as .fsm files. it will also need to represent transforms, properties, nested objects, and script attachments. the exact .fsl syntax and serialization structure are not designed yet.

the initial test uses main.fsl with two model resources, CubeMesh1.fsm and CubeMesh2.fsm.

## 6. objects and models

the hierarchy should feel familiar to roblox studio's explorer:

- **object:** an individual entity in a level.
- **model:** a model resource that can be used by objects in a level and may contain multiple separated parts.
- **level:** the root editable environment containing objects and model references.
- **source asset:** the original content from which a model is obtained, such as an FBX file or a built-in faust resource.

a cube is a model too. built-in primitives should not be treated as a different category from imported models merely because faust supplies their geometry.

### .fsm model resources and their sources

an .fsm file defines a model resource and tells faust where that model comes from. every .fsm has a source, but the way the source is declared depends on whether the model is built into faust or imported from an external file.

illustrative source values:

built-in faust resource:

~~~ini
SOURCE=faust:CubeMesh
~~~

external asset:

~~~ini
SOURCE="/diddyblud.fbx"
~~~

these examples show the intended distinction, not a finalized grammar. external paths should be resolved relative to the project unless the format later defines another explicit path form.

a built-in source such as faust:CubeMesh asks faust to provide its built-in cube mesh. there is no separate cube asset file that the project must carry around.

an external source points to an asset file. the .fsm may describe how faust interprets that source, including which separated part of an FBX belongs to the model and the position of that part within the model. it should preserve the source's separable structure instead of assuming the whole FBX is one indivisible mesh.

the original external source is a dependency. if the referenced FBX is deleted or cannot be found, the .fsm still exists but faust cannot load/render that model. faust should report the missing source dependency clearly; it should not silently substitute empty geometry. source resolution and validation belong to faust, before renderable resources are handed to anura.

a model should be reusable in multiple levels. its part hierarchy and internal relationships should be preserved when used. the transform of the model instance in a level is separate from the positions of parts described inside the model.

## 7. fauscript and script attachments

faust's custom programming language is named **fauscript**. external fauscript source files use the **.fsc** extension.

scripts should not be forced into one global scripts/ directory. a fauscript script may be:

- attached to an object;
- attached to a model;
- attached to a level; or
- stored as a separate .fsc file and referenced by one of those owners.

the editor should make script ownership visible in the hierarchy / inspector. a script may be stored externally as a .fsc file or embedded as script source within a model/level file when appropriate. embedded source is still fauscript; .fsc is the external source-file extension.

the language syntax, runtime, module/import system, and exact serialization of embedded scripts remain separate design decisions.

## 8. 3d asset importing: preserve separable content

**important requirement:** importing a 3d file must not blindly combine the entire file into one mesh.

when the source format and importer expose separate objects, nodes, or mesh primitives, faust should import them as separate, individually addressable parts while preserving their source hierarchy.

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

the importer should distinguish the source asset from the model definition that references/interprets it. processed data may be cached by Faust in its own application/binary data location, outside the project directory. the exact cache location and lifecycle are not decided yet. caching must not silently modify the original source file. the .fsm must retain a usable reference to its source; deleting the original external asset breaks that dependency.

## 9. editor implications

the editor should expose the level hierarchy in an explorer-like panel. users should be able to expand models, inspect individual parts, see attached fauscript scripts, and select individual imported meshes when the source format supports that separation.

selecting an object should show its properties and transform in the inspector. selecting a mesh-bearing object should expose its mesh and material references without hiding the rest of the model hierarchy.

## 10. implementation boundaries

keep these responsibilities separate:

- **project manager:** create, import, open, recent-project list.
- **project system:** descriptor parsing, schema validation, project root, settings, path resolution, and resource source validation.
- **level system:** load/save .fsl level hierarchy and model references.
- **object / model system:** object hierarchy, model definitions, model instances, and ownership.
- **fauscript system:** language source files, script attachments, and eventual runtime.
- **asset importers:** parse supported formats and preserve separable source content.
- **asset database / cache:** track imported resources and generated cache data.
- **anura:** consume resolved mesh/material/rendering resources; it does not parse project or model files.

unknown built-in source identifiers (for example, an invalid faust:... resource name) should be rejected and reported by faust. anura should never receive an unresolved source identifier.

## 11. open design decisions

these should be settled before the file formats and user interface are treated as stable:

- the exact custom text grammar shared by .fsp, .fsl, and .fsm.
- the complete set of built-in faust: resource identifiers.
- how .fsm describes separated source parts and their local positions.
- how project-relative paths, missing dependencies, and source changes are handled.
- whether the project manager always appears at launch or only when no project is selected.
- which 3d formats are supported by the first importer milestone.
- how embedded fauscript source is serialized and how external .fsc references are resolved.
- the exact location and syntax of game.conf relative to project.fsp.

## 12. first useful milestone

a small first test should prove the basic project/model/level relationship:

1. load the test/ directory.
2. read CubeMesh1.fsm and CubeMesh2.fsm.
3. resolve both faust:CubeMesh sources through faust's built-in resource system.
4. read main.fsl and resolve its references to those model resources.
5. pass resolved mesh data to anura for rendering.
6. report malformed files, unknown built-in sources, and missing external source files as faust errors.

this first test does not require the full project manager, editor Explorer integration, FBX importer, or final file grammar. it should establish the ownership boundaries and prove that the resource chain works before the broader project workflow is built.

we'll cover more about fauscript later in fauscript-draft.md.

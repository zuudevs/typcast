"""Bazel rules for the release artifacts of the Typcast packages.

The two SDK packages are published as a wheel, a source distribution, and an
npm package. The rules of this file build the three artifacts from the sources
of the packages and from their manifests, so that the build graph declares
every file of every artifact.

The builder of the artifacts is `//tools/packaging:build_package`. It uses
the standard library only, so the build needs no third-party backend and no
network access. The artifacts are deterministic: the member order, the member
metadata, and the compression are fixed, so two builds of the same sources
produce the same bytes.

The rules write a directory that holds the artifact, because the name of an
artifact carries the version of the package, and the version is known when the
artifact is written and not when the build graph is loaded.
"""

_BUILDER = Label("//tools/packaging:build_package")

_TOOLCHAIN = Label("@rules_python//python:toolchain_type")

def _package_name(source_prefix, output_prefix, short_path):
    """Returns the path of a file inside the package.

    The `source_prefix` is the path of the sources relative to the root of the
    workspace, and the `output_prefix` is the path that the files take in the
    package.
    """
    if not source_prefix:
        fail("'source_prefix' must not be empty.")

    prefix = source_prefix + "/"
    if not short_path.startswith(prefix):
        fail("{} is not below the prefix {}".format(short_path, source_prefix))

    remainder = short_path[len(prefix):]
    if output_prefix:
        return output_prefix + "/" + remainder
    return remainder

def _optional_file(file):
    """Returns the file when the attribute names one."""
    if not file:
        return None
    return file

def _source_files(targets):
    """Returns the files of the sources of a package.

    The files of a target are the files of its default output. A target that
    compiles TypeScript also publishes its type declarations in the output
    group `types`, and the declarations travel with the package.
    """
    files = []
    for target in targets:
        files.extend(target[DefaultInfo].files.to_list())
        if OutputGroupInfo in target and "types" in target[OutputGroupInfo]:
            files.extend(target[OutputGroupInfo].types.to_list())
    return files

def _typcast_package_impl(ctx):
    output = ctx.actions.declare_directory(ctx.attr.output_dir)
    sources = _source_files(ctx.attr.sources)

    args = ctx.actions.args()
    args.add(ctx.attr.command)
    args.add("--manifest", ctx.file.manifest.path)
    for source in sources:
        args.add(
            "--source",
            "{}={}".format(
                _package_name(
                    ctx.attr.source_prefix,
                    ctx.attr.output_prefix,
                    source.short_path,
                ),
                source.path,
            ),
        )
    if ctx.file.license:
        args.add("--license", "LICENSE={}".format(ctx.file.license.path))
    if ctx.file.readme:
        args.add("--readme", ctx.file.readme.path)
    args.add("--output", output.path)

    inputs = list(sources)
    inputs.append(ctx.file.manifest)
    for optional in (_optional_file(ctx.file.license), _optional_file(ctx.file.readme)):
        if optional:
            inputs.append(optional)

    ctx.actions.run(
        executable = ctx.executable._builder,
        tools = [ctx.attr._builder[DefaultInfo].files_to_run],
        inputs = depset(direct = inputs),
        outputs = [output],
        arguments = [args],
        mnemonic = "TypcastPackage",
        progress_message = "Building the package %{label}",
    )

    return [
        DefaultInfo(
            files = depset([output]),
        ),
    ]

def _package_attrs(command):
    """Returns the attributes that every package rule needs."""
    return {
        "command": attr.string(
            default = command,
            values = ["wheel", "sdist", "npm"],
        ),
        "sources": attr.label_list(
            allow_files = True,
            mandatory = True,
        ),
        "source_prefix": attr.string(
            mandatory = True,
            doc = "The path of the sources relative to the root of the workspace.",
        ),
        "output_prefix": attr.string(
            default = "",
            doc = "The path that the files take in the package.",
        ),
        "manifest": attr.label(
            allow_single_file = True,
            mandatory = True,
        ),
        "license": attr.label(
            allow_single_file = True,
            mandatory = True,
        ),
        "readme": attr.label(
            allow_single_file = True,
            mandatory = True,
        ),
        "output_dir": attr.string(
            mandatory = True,
            doc = "The directory that holds the artifact.",
        ),
        "_builder": attr.label(
            default = _BUILDER,
            executable = True,
            cfg = "exec",
        ),
    }

typcast_wheel = rule(
    implementation = _typcast_package_impl,
    attrs = _package_attrs("wheel"),
    doc = "Builds the wheel of the Python SDK. The sources are the files of the package, and the names of the files in the wheel start at the package directory.",
    toolchains = [_TOOLCHAIN],
)

typcast_sdist = rule(
    implementation = _typcast_package_impl,
    attrs = _package_attrs("sdist"),
    doc = "Builds the source distribution of the Python SDK. The sources are the files of the package, and the names of the files in the distribution keep the layout of the repository.",
    toolchains = [_TOOLCHAIN],
)

typcast_npm_package = rule(
    implementation = _typcast_package_impl,
    attrs = _package_attrs("npm"),
    doc = "Builds the package of the TypeScript SDK. The sources are the compiled files of the SDK, and the names of the files in the package start at the directory of the compiled code.",
    toolchains = [_TOOLCHAIN],
)

#!/usr/bin/env python3
"""Build the Oktium plugin packages and the public repository archive."""

import json
import shutil
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
SHARED = ROOT / "shared"
TARGETS = {
    "claude": ("Claude Code", ".claude-plugin"),
    "codex": ("Codex", ".codex-plugin"),
}
SETUP_SCOPES = [
    "onboarding:read",
    "onboarding:complete-setup",
    "onboarding:add-branches",
    "onboarding:issue-face2-widgets",
]


def build_package(name, output):
    client, manifest_dir = TARGETS[name]
    target = ROOT / "targets" / name
    for folder in ("assets", "skills"):
        shutil.copytree(SHARED / folder, output / folder)
    shutil.copytree(target / manifest_dir, output / manifest_dir)

    skill = output / "skills" / "oktium-account" / "SKILL.md"
    skill_copy = json.loads((target / "skill-copy.json").read_text(encoding="utf-8"))
    skill.write_text(
        Template(skill.read_text(encoding="utf-8")).substitute(skill_copy),
        encoding="utf-8",
    )

    mcp = json.loads((SHARED / ".mcp.json").read_text(encoding="utf-8"))
    server = mcp["mcpServers"]["oktium"]
    if name == "codex":
        openai = json.loads((target / "openai-mcp.json").read_text(encoding="utf-8"))
        server["extensions"] = {"com.openai": openai}
    else:
        server["oauth"] = {"scopes": " ".join(SETUP_SCOPES)}
        shutil.copyfile(target / "LICENSE", output / "LICENSE")
    (output / ".mcp.json").write_text(json.dumps(mcp, indent=2) + "\n", encoding="utf-8")

    manifest = json.loads((output / manifest_dir / "plugin.json").read_text(encoding="utf-8"))
    intro = (SHARED / "README.md").read_text(encoding="utf-8")
    intro = intro.replace("@CLIENT@", client).replace("@PLUGIN_NAME@", manifest.get("displayName", "Oktium"))
    readme_tail = (target / "readme-tail.md").read_text(encoding="utf-8")
    (output / "README.md").write_text(f"{intro.rstrip()}\n\n{readme_tail}", encoding="utf-8")


def write_zip(output, sources):
    with ZipFile(output, "w") as archive:
        for root, relative_paths in sources:
            for relative_path in relative_paths:
                source = root / relative_path
                files = sorted(source.rglob("*")) if source.is_dir() else [source]
                for file in files:
                    if not file.is_file() or file.name == ".DS_Store":
                        continue
                    entry = ZipInfo(file.relative_to(root).as_posix())
                    entry.external_attr = (file.stat().st_mode & 0xFFFF) << 16
                    archive.writestr(entry, file.read_bytes(), compress_type=ZIP_DEFLATED)


def main():
    with TemporaryDirectory(prefix=".build-", dir=ROOT) as temp:
        staging = Path(temp)
        packages = staging / "packages"
        for name in TARGETS:
            build_package(name, packages / name)

        dist = staging / "dist"
        dist.mkdir()
        write_zip(dist / "oktium-codex.zip", [(packages / "codex", ["."])])
        write_zip(
            dist / "oktium-agent-plugins.zip",
            [
                (ROOT, [".agents/plugins/marketplace.json", ".gitignore", "README.md", "build.py", "shared", "targets"]),
                (staging, ["packages/claude"]),
            ],
        )

        for source in (packages / "claude", packages / "codex", dist / "oktium-codex.zip", dist / "oktium-agent-plugins.zip"):
            output = ROOT / source.relative_to(staging)
            output.parent.mkdir(exist_ok=True)
            if source.is_dir() and output.exists():
                shutil.rmtree(output)
            source.replace(output)

    print("Built packages/claude and packages/codex")
    print("Created dist/oktium-agent-plugins.zip and dist/oktium-codex.zip")


if __name__ == "__main__":
    main()

import re
from pathlib import Path


class SkillManager:

    def __init__(self, skills_dir: str = "src/app/memory/skills"):
        self.skills_dir = Path(skills_dir).resolve()
        self.registry: dict[str, dict] = {}
        self.discover_skills()

    def discover_skills(self):
        """Scans folders and parses ONLY YAML frontmatter (name & description)."""
        self.registry.clear()
        if not self.skills_dir.exists():
            return

        for skill_file in self.skills_dir.glob("*/skill.md"):
            content = skill_file.read_text(encoding="utf-8")
            match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", content, re.DOTALL)
            if not match:
                continue

            frontmatter, _ = match.groups()
            meta = {}
            for line in frontmatter.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip("\"'")

            name = meta.get("name", skill_file.parent.name)
            self.registry[name] = {
                "name": name,
                "description": meta.get("description", "No description provided."),
                "path": skill_file,
                "root": skill_file.parent,
            }

    def get_skills_prompt(self) -> str:
        """Generates the lightweight catalog to inject into your LLM's system prompt."""
        if not self.registry:
            return ""

        lines = [
            "You have access to the following specialized Skills.",
            "When a user request matches a skill's description, call `load_skill(skill_name)` BEFORE answering:\n",
        ]
        for skill in self.registry.values():
            lines.append(f"- **{skill['name']}**: {skill['description']}")
        return "\n".join(lines)

    def get_skill(self, skill_name: str) -> str:
        """Function to load full instructions on demand."""
        skill = self.registry.get(skill_name)
        if not skill:
            return f"Error: Skill '{skill_name}' not found."

        content = skill["path"].read_text(encoding="utf-8")
        # Strip YAML frontmatter and return the actionable Markdown body
        body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", content, count=1, flags=re.DOTALL)
        return f"=== SKILL LOADED: {skill_name} ===\n{body.strip()}"

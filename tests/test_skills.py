from __future__ import annotations

from pathlib import Path
import unittest


class SkillTests(unittest.TestCase):
    def test_agent_skill_copies_are_identical(self) -> None:
        root = Path(__file__).resolve().parents[1]
        paths = [
            root / "skills" / "us-crowding-radar" / "SKILL.md",
            root / ".agents" / "skills" / "us-crowding-radar" / "SKILL.md",
            root / ".claude" / "skills" / "us-crowding-radar" / "SKILL.md",
        ]
        contents = [path.read_text(encoding="utf-8") for path in paths]
        self.assertEqual(len(set(contents)), 1)
        self.assertTrue(contents[0].startswith("---\nname: us-crowding-radar"))


if __name__ == "__main__":
    unittest.main()

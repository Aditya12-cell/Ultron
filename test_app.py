import unittest

from app import build_system_prompt


class SystemPromptTests(unittest.TestCase):
    def test_includes_profile_name_and_context(self):
        prompt = build_system_prompt(
            {"name": "Ada", "context": "I am building a robotics project."}
        )
        self.assertIn("Ada", prompt)
        self.assertIn("robotics project", prompt)

    def test_sanitizes_missing_profile(self):
        prompt = build_system_prompt({})
        self.assertIn("personal AI assistant", prompt)

    def test_limits_profile_context(self):
        prompt = build_system_prompt({"context": "x" * 5000})
        self.assertLessEqual(len(prompt), 1600)


if __name__ == "__main__":
    unittest.main()

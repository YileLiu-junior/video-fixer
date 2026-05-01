import unittest

from app.runtime_check import assert_runtime_env, build_runtime_health


class RuntimeCheckTest(unittest.TestCase):
    def test_runtime_health_marks_expected_env_by_executable_path(self):
        health = build_runtime_health(
            expected_env="llm-pytorch310",
            executable=r"E:\NewApplication\CodeToRun\condaEnv\llm-pytorch310\python.exe",
            conda_default_env="",
        )

        self.assertEqual(health["expected_env"], "llm-pytorch310")
        self.assertTrue(health["is_expected_env"])
        self.assertTrue(
            health["python_executable"].endswith("llm-pytorch310\\python.exe")
        )

    def test_runtime_check_raises_for_wrong_environment(self):
        with self.assertRaisesRegex(RuntimeError, "Wrong Python environment"):
            assert_runtime_env(
                expected_env="llm-pytorch310",
                executable=r"E:\NewApplication\CodeToRun\condaEnv\py312\python.exe",
                conda_default_env="py312",
            )


if __name__ == "__main__":
    unittest.main()

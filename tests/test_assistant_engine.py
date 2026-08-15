"""Regression tests for Sentinel's natural-language task planning."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.services.assistant_engine import AssistantEngine
from backend.services.file_operations import FileOperations
from backend.services.terminal_runner import TerminalRunner


class AssistantEngineTests(unittest.TestCase):
    def test_plans_nested_folders_on_requested_drive(self) -> None:
        plan = AssistantEngine.plan(
            "create a folder in my d drive and name it movies and inside "
            "the movie folder also create 4 more folders and name them "
            "hollywood bollywood tollywood and chinese"
        )

        self.assertTrue(plan.can_execute)
        self.assertEqual(len(plan.actions), 5)
        self.assertEqual(plan.actions[0].parameters["path"], "D:\\movies")
        self.assertEqual(
            plan.actions[-1].parameters["path"],
            "D:\\movies\\chinese",
        )

    def test_requires_an_allowlisted_application(self) -> None:
        plan = AssistantEngine.plan("open notepad")

        self.assertTrue(plan.can_execute)
        self.assertEqual(plan.actions[0].action_type, "launch_application")
        self.assertEqual(plan.actions[0].parameters["name"], "Notepad")

    def test_rejects_shell_chaining_in_diagnostic_commands(self) -> None:
        result = TerminalRunner.run("dir & whoami")

        self.assertFalse(result["success"])
        self.assertIn("Shell operators", str(result["error"]))

    def test_plans_destructive_file_action_with_confirmation(self) -> None:
        plan = AssistantEngine.plan('delete "D:\\Demo\\old.txt"')

        self.assertTrue(plan.can_execute)
        self.assertEqual(plan.actions[0].action_type, "recycle_delete")
        self.assertTrue(plan.actions[0].requires_confirmation)

    def test_plans_desktop_and_power_actions_with_confirmation(self) -> None:
        screenshot = AssistantEngine.plan("take a screenshot")
        restart = AssistantEngine.plan("restart computer")

        self.assertEqual(screenshot.actions[0].action_type, "take_screenshot")
        self.assertTrue(screenshot.actions[0].requires_confirmation)
        self.assertEqual(restart.actions[0].action_type, "power_action")
        self.assertTrue(restart.actions[0].requires_confirmation)

    def test_plans_file_workflow_and_admin_operations(self) -> None:
        copy_plan = AssistantEngine.plan(
            'copy "D:\\Demo\\source.txt" to "D:\\Demo\\destination.txt"'
        )
        startup_plan = AssistantEngine.plan(
            'add startup "Sentinel Demo" "C:\\Demo\\app.exe"'
        )
        service_plan = AssistantEngine.plan("start service spooler")
        package_plan = AssistantEngine.plan("install pip package requests")

        self.assertEqual(copy_plan.actions[0].action_type, "copy_path")
        self.assertEqual(startup_plan.actions[0].action_type, "add_startup_entry")
        self.assertEqual(service_plan.actions[0].action_type, "service_action")
        self.assertEqual(package_plan.actions[0].action_type, "pip_package")
        self.assertTrue(all(plan.actions[0].requires_confirmation for plan in (
            copy_plan,
            startup_plan,
            service_plan,
            package_plan,
        )))

    def test_file_operations_work_in_a_temporary_directory(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "source.txt"
            source.write_text("Sentinel", encoding="utf-8")

            copied = root / "copied.txt"
            copy_result = FileOperations.copy(source, copied)
            self.assertTrue(copy_result["success"])
            self.assertEqual(copied.read_text(encoding="utf-8"), "Sentinel")

            renamed = FileOperations.rename(copied, "renamed.txt")
            self.assertTrue(renamed["success"])
            self.assertTrue((root / "renamed.txt").exists())

            archive = root / "archive.zip"
            zip_result = FileOperations.zip_path(root / "renamed.txt", archive)
            self.assertTrue(zip_result["success"])

            extracted = root / "extracted"
            extract_result = FileOperations.extract_zip(archive, extracted)
            self.assertTrue(extract_result["success"])
            self.assertTrue((extracted / "renamed.txt").exists())

            delete_result = FileOperations.permanent_delete(root / "renamed.txt")
            self.assertTrue(delete_result["success"])
            self.assertFalse((root / "renamed.txt").exists())


if __name__ == "__main__":
    unittest.main()

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.check_sync import compose_ok


class CheckSync(unittest.TestCase):
    def test_compose_uses_docker_found_outside_system_path(self):
        with tempfile.TemporaryDirectory() as directory:
            run_dir = Path(directory)
            bin_dir = run_dir / "custom-bin"
            bin_dir.mkdir()
            docker = bin_dir / "docker"
            docker.write_text(
                '#!/bin/sh\n'
                'printf "%s\\n" "$@" "$COMPOSE_TEST_VALUE" "${PARENT_ONLY-unset}" > "$3/compose-call"\n'
            )
            docker.chmod(0o755)
            with patch.dict(os.environ, {"PATH": str(bin_dir), "PARENT_ONLY": "parent-value"}):
                problem = compose_ok(run_dir, ["compose.yaml"], [("COMPOSE_TEST_VALUE", "[[TEST_VALUE]]")])

            self.assertIsNone(problem)
            self.assertEqual(
                (run_dir / "compose-call").read_text().splitlines(),
                ["compose", "--project-directory", str(run_dir), "-f", str(run_dir / "compose.yaml"),
                 "config", "-q", "placeholder", "unset"],
            )

# test_app.py - unit tests run by Jenkins (bonus).
import subprocess
import sys

import app


def test_main_prints_greeting(capsys):
    app.main()
    assert capsys.readouterr().out == "Hello, Jenkins!\n"


def test_script_runs_from_command_line():
    result = subprocess.run(
        [sys.executable, "app.py"], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "Hello, Jenkins!"

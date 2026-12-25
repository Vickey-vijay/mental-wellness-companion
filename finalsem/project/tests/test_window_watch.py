"""The window watcher finds the run window as an ancestor, and does nothing unless run.bat asks for it."""
import os

import window_watch as ww


def test_finds_the_nearest_cmd_ancestor():
    table = {10: (5, "python.exe"), 5: (3, "python.exe"), 3: (1, "cmd.exe"), 1: (0, "explorer.exe")}
    assert ww.find_window_process(10, table) == 3


def test_no_cmd_ancestor_gives_none():
    table = {10: (5, "python.exe"), 5: (1, "explorer.exe"), 1: (0, "winlogon.exe")}
    assert ww.find_window_process(10, table) is None


def test_a_loop_in_the_table_does_not_hang():
    table = {10: (5, "python.exe"), 5: (10, "python.exe")}
    assert ww.find_window_process(10, table) is None


def test_does_nothing_without_the_switch(monkeypatch):
    monkeypatch.delenv("STOP_WITH_WINDOW", raising=False)
    called = []
    monkeypatch.setattr(ww, "_processes", lambda: called.append(1) or {})
    ww.start_if_enabled()
    assert called == []


def test_the_real_process_table_contains_this_process():
    if os.name != "nt":
        return
    assert os.getpid() in ww._processes()

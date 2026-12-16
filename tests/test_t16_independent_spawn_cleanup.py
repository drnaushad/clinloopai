"""Spawn start failure must close owned IPC even before worker begins."""
from unittest.mock import Mock
import pytest
from src.clinloop_engine import long_document as document


def test_spawn_start_failure_closes_both_pipe_ends_and_unstarted_process(monkeypatch):
    parent=Mock();child=Mock();process=Mock()
    process.start.side_effect=OSError('SYNTHETIC spawn resource failure')
    process.is_alive.return_value=False
    context=Mock();context.Pipe.return_value=(parent,child);context.Process.return_value=process
    monkeypatch.setattr(document.multiprocessing,'get_context',lambda method:context)
    with pytest.raises(OSError):document._invoke(lambda chunk:None,{'text':'SYNTHETIC'},1)
    parent.close.assert_called_once()
    child.close.assert_called_once()
    process.close.assert_called_once()

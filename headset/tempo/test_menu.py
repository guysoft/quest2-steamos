from unittest.mock import Mock

from menu import ROOT, handle_click


def test_double_click_and_relaunch():
    launch = Mock()
    game = handle_click(None, launch)
    game.poll.return_value = None
    assert handle_click(game, launch) is game
    launch.assert_called_once_with([str(ROOT / "play")], cwd=ROOT)
    game.poll.return_value = 0
    handle_click(game, launch)
    assert launch.call_count == 2

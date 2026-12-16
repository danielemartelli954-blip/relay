__version__ = "0.4.0"


def main() -> None:
    """The `relay` command. Agent hooks run on every prompt in every project, so a hook outside any Relay project
    returns before importing the rest of Relay (about half a second of start-up on a typical machine)."""
    import sys
    if sys.argv[1:2] == ["hook"] and not _in_a_project():
        if not sys.stdin.isatty():
            sys.stdin.read()  # the agent sends its payload; read it so the writer never blocks
        return
    from .cli import run
    run()


def _in_a_project() -> bool:
    """The same search as engine.find_root, without importing it: .relay/state.db here or above, up to the top of
    the git repository or the home folder."""
    from pathlib import Path
    folder = Path.cwd().resolve()
    for candidate in (folder, *folder.parents):
        if (candidate / ".relay" / "state.db").is_file():
            return True
        if (candidate / ".git").exists() or candidate == Path.home():
            return False
    return False

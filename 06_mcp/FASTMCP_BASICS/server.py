import random
import stat
from pathlib import Path

from fastmcp import FastMCP

mcp = FastMCP("Desk File")

DESKTOP_DIR = Path.home() / "Desktop"


@mcp.tool
def list_desktop_files(include_hidden: bool = False) -> dict[str, object]:
    """List names and types of items directly on the Desktop, without reading contents."""
    items = []
    for path in sorted(DESKTOP_DIR.iterdir(), key=lambda item: item.name.casefold()):
        if not include_hidden and path.name.startswith("."):
            continue

        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            item_type = "symlink"
        elif stat.S_ISDIR(mode):
            item_type = "folder"
        elif stat.S_ISREG(mode):
            item_type = "file"
        else:
            item_type = "other"

        items.append({"name": path.name, "type": item_type})

    return {"directory": "Desktop", "items": items}


@mcp.tool
def roll_dice(sides: int = 6) -> int:
    """Roll a die with the given number of sides."""
    if sides < 1:
        raise ValueError("sides must be at least 1")
    return random.randint(1, sides)


@mcp.tool
def add_numbers(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


if __name__ == "__main__":
    mcp.run()
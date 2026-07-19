"""Main CLI entry point."""

import argparse
import sys

from jasmine_cli.commands.execute import execute_instruction
from jasmine_cli.commands.history import show_history


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser.

    Returns:
        The configured ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="jasmine-cli",
        description="A command-line tool to execute natural language instructions using AI.",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="jasmine-cli 1.0.0",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Execute command (default)
    execute_parser = subparsers.add_parser(
        "execute",
        help="Execute a natural language instruction (default)",
    )
    execute_parser.add_argument(
        "instruction",
        type=str,
        nargs="+",
        help="The natural language instruction to execute",
    )

    # History command
    subparsers.add_parser(
        "history",
        help="Show command execution history",
    )

    # Support raw instructions without 'execute' subcommand
    parser.add_argument(
        "instruction",
        type=str,
        nargs="*",
        help="The natural language instruction (shorthand for execute)",
    )

    return parser


def main() -> int:
    """Main entry point for the CLI.

    Returns:
        Exit code.
    """
    parser = create_parser()
    args = parser.parse_args()

    # Handle history command
    if args.command == "history":
        return show_history()

    # Handle execute command
    if args.command == "execute":
        instruction = " ".join(args.instruction)
        return execute_instruction(instruction)

    # Handle shorthand (no subcommand)
    if args.instruction:
        instruction = " ".join(args.instruction)
        return execute_instruction(instruction)

    # No command provided
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

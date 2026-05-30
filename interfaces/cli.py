import sys

import click

from core.converter import convert
from core.formats import validate_conversion


@click.group()
def cli():
    pass


@cli.command()
@click.argument("input_file", type=click.Path(exists=False))
@click.argument("output_format")
@click.option("--output", "-o", default=None, help="Destination file path")
def convert_cmd(input_file, output_format, output):
    """Convert INPUT_FILE to OUTPUT_FORMAT."""
    import os

    if not os.path.isfile(input_file):
        click.echo(f"Error: file not found: {input_file}", err=True)
        sys.exit(1)

    try:
        validate_conversion(input_file.rsplit(".", 1)[-1], output_format)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    try:
        result = convert(input_file, output_format, output)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if isinstance(result, list):
        click.echo("Converted pages:")
        for path in result:
            click.echo(f"  {path}")
    else:
        click.echo(result)


cli.add_command(convert_cmd, name="convert")

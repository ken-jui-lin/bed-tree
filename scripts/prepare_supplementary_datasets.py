"""Prepare the IMDb and Swiss-Prot inputs used by the supplementary benchmark."""

import argparse
import gzip
from itertools import groupby
from pathlib import Path

from prepare_datasets import clean, read_tsv, stats, write_shuffled


def prepare_movies(source, output_dir):
    header, rows = read_tsv(source)
    type_index = header.index("titleType")
    title_index = header.index("primaryTitle")
    titles = set()
    for row in rows:
        if len(row) > max(type_index, title_index) and row[type_index] == "movie":
            title = clean(row[title_index])
            if title and title != "\\N":
                titles.add(title)
    if not titles:
        raise ValueError("The IMDb input contained no movie titles")
    output = output_dir / "imdb_movies.txt"
    stats(output.name, write_shuffled(sorted(titles), output, 5))


def prepare_actors(source, output_dir):
    header, rows = read_tsv(source)
    name_index = header.index("primaryName")
    profession_index = header.index("primaryProfession")
    names = set()
    for row in rows:
        if len(row) <= max(name_index, profession_index):
            continue
        professions = row[profession_index].split(",")
        if "actor" in professions or "actress" in professions:
            name = clean(row[name_index])
            if name and name != "\\N":
                names.add(name)
    if not names:
        raise ValueError("The IMDb input contained no actor or actress names")
    output = output_dir / "imdb_actors.txt"
    stats(output.name, write_shuffled(sorted(names), output, 4))


def prepare_swissprot(source, output_dir):
    sequences = set()
    with gzip.open(source, "rt", encoding="ascii", errors="replace") as file:
        for is_header, lines in groupby(file, key=lambda line: line.startswith(">")):
            if not is_header:
                sequence = "".join(line.strip() for line in lines)
                if sequence and len(sequence) <= 2000:
                    sequences.add(sequence)
    if not sequences:
        raise ValueError("The Swiss-Prot input contained no FASTA sequences")
    output = output_dir / "uniprot_protein.txt"
    stats(output.name, write_shuffled(sorted(sequences), output, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--imdb", type=Path, help="IMDb title.basics.tsv.gz")
    parser.add_argument("--imdb-names", type=Path, help="IMDb name.basics.tsv.gz")
    parser.add_argument("--uniprot", type=Path, help="Swiss-Prot FASTA gzip file")
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    if args.imdb is None and args.imdb_names is None and args.uniprot is None:
        parser.error("provide at least one of --imdb, --imdb-names, and --uniprot")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.imdb is not None:
        prepare_movies(args.imdb, args.output_dir)
    if args.imdb_names is not None:
        prepare_actors(args.imdb_names, args.output_dir)
    if args.uniprot is not None:
        prepare_swissprot(args.uniprot, args.output_dir)


if __name__ == "__main__":
    main()

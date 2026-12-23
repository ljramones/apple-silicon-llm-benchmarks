"""Rebuild the ANE-1 prompt from the pinned GNU Bash Info manual."""
import argparse
from hashlib import sha256
from pathlib import Path

INFO_SHA256 = "e64164b06027fad39355387b7c51c96a15610333b10c86c6d4ffe3e2f0f53670"
CHAPTER_PREFIX_BYTES = 66953
PROMPT_SHA256 = "1b3b1cfc2a3b4f13a1933a92b37f7950c8d685f5f02b89538d44701edbd27f4e"


def make_prompt(info_file):
    source = info_file.read_bytes()
    if sha256(source).hexdigest() != INFO_SHA256:
        raise ValueError("The Info file differs from the pinned Bash 5.3 manual.")

    sections = []
    for node in source.decode("utf-8").split("\x1f\n"):
        header, _, body = node.partition("\n")
        if ",  Node: Shell Builtin Commands," in header:
            break
        if sections or ",  Node: Basic Shell Features," in header:
            sections.append(body.partition("\n* Menu:\n")[0].strip())

    chapter = "\n\n".join(sections).encode("utf-8")
    instruction = Path(__file__).with_name("instruction.txt").read_bytes().strip()
    prompt = instruction + b"\n\n" + chapter[:CHAPTER_PREFIX_BYTES]
    if sha256(prompt).hexdigest() != PROMPT_SHA256:
        raise ValueError("The reconstructed prompt differs from the benchmark input.")
    return prompt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("info_file", type=Path)
    parser.add_argument("output", type=Path, help="new UTF-8 prompt file to create")
    args = parser.parse_args()
    prompt = make_prompt(args.info_file)
    with args.output.open("xb") as output:
        output.write(prompt)

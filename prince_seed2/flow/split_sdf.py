#!/usr/bin/env python3
# Description: Split the nextpnr SDF into the two annotations the layered model needs
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys


def strip_sexpr(text, keyword):
    out = []
    i = 0
    n = len(text)
    tag = "(" + keyword
    removed = 0
    while i < n:
        j = text.find(tag, i)
        if j < 0:
            out.append(text[i:])
            break
        k = j + len(tag)
        if k < n and (text[k].isalnum() or text[k] == "_"):
            out.append(text[i:k])
            i = k
            continue
        out.append(text[i:j])
        # walk to the matching close paren
        depth = 0
        while j < n:
            if text[j] == "(":
                depth += 1
            elif text[j] == ")":
                depth -= 1
                if depth == 0:
                    j += 1
                    break
            j += 1
        removed += 1
        i = j
    return "".join(out), removed


def main():
    if len(sys.argv) != 3:
        sys.exit('Split the nextpnr SDF into the two annotations the layered model needs')
    src = open(sys.argv[1]).read()
    n_io = src.count("(IOPATH")
    n_ic = src.count("(INTERCONNECT")
    out, removed = strip_sexpr(src, "INTERCONNECT")
    open(sys.argv[2], "w").write(out)
    print("input : %s  IOPATH=%d  INTERCONNECT=%d" % (sys.argv[1], n_io, n_ic))
    print("output: %s  IOPATH=%d  INTERCONNECT=%d  (removed %d)"
          % (sys.argv[2], out.count("(IOPATH"), out.count("(INTERCONNECT"), removed))
    if out.count("(IOPATH") != n_io:
        sys.exit("ERROR: IOPATH entries were lost during the strip")


if __name__ == "__main__":
    main()

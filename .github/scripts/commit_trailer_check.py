import argparse
import os
import re
import subprocess
import sys


AI_MEASURED = ("anthropic", "claude")

AI_VENDORS = ("openai", "chatgpt", "copilot", "gemini", "codex", "devin", "aider", "gpt-")

PERSON_NAMES = ("claude", "devin")
PRODUCT_WORDS = (
    "opus",
    "sonnet",
    "haiku",
    "fable",
    "mythos",
    "instant",
    "code",
    "ai",
    "agent",
    "assistant",
    "bot",
    "cli",
    "desktop",
    "cowork",
    "model",
    "integration",
)
TOOL_KEY_WORDS = ("generated", "created", "written", "built", "made", "assisted")
TOOL_ADDRESS_MARKS = ("[bot]", "noreply@", "no-reply@", "devin-ai", "claude-code")


ATTRIBUTION_KEY_SUFFIXES = ("-by", "-with")
ATTRIBUTION_KEYS = ("author", "co-author", "coauthor", "cc", "co-authors", "coauthors")

ATTRIBUTION_PHRASE_WORDS = (
    "generated",
    "created",
    "written",
    "built",
    "made",
    "authored",
    "co-authored",
    "coauthored",
    "assisted",
)
ATTRIBUTION_PHRASE_PREPOSITIONS = ("with", "by")


def trailer_key(line):
    return line.partition(":")[0].strip().lower()


def is_attribution(line):
    key = trailer_key(line)
    return key.endswith(ATTRIBUTION_KEY_SUFFIXES) or key in ATTRIBUTION_KEYS


def trailer_value(line):
    _key, _sep, value = line.partition(":")
    return value.strip().lower()


_NOT_A_NAME_RE = re.compile(r"[]0-9()[{}@,;:/\\&+*_|#!?=]")


def is_person(line, name):
    key = trailer_key(_LEAD_RE.sub("", line, count=1))
    if key.endswith("-with") or key.startswith(TOOL_KEY_WORDS):
        return False
    who, _sep, rest = line.partition(":")[2].partition("<")
    address, _sep, after = rest.lower().partition(">")
    if name in after or any(mark in address for mark in TOOL_ADDRESS_MARKS):
        return False
    if _NOT_A_NAME_RE.search(who) or who.lower().count(name) != 1:
        return False
    words = [w for w in re.split(r"[ \t-]+", who) if w]
    low = [w.lower() for w in words]
    if name not in low or any(w in PRODUCT_WORDS for w in low):
        return False
    return any(w.lower() != name and not re.match(r"[a-z.']", w) for w in words)


def signals(line):
    value = trailer_value(line)
    return [s for s in (*AI_MEASURED, *AI_VENDORS) if s in value and not (s in PERSON_NAMES and is_person(line, s))]


def trailer_findings(trailers):
    found = []
    for line in trailers:
        if ":" not in line:
            continue
        if not is_attribution(line):
            continue
        hits = signals(line)
        if hits:
            found.append((line, trailer_value(line), hits))
    return found


LINE_MARKERS = "#>+-*"
_LEAD_RE = re.compile(r"^[ \t" + re.escape(LINE_MARKERS) + r"]*")

TRAILER_KEY_TOKEN_RE = re.compile(r"^[A-Za-z][A-Za-z0-9-]*$")


def attribution_line(line):
    text = _LEAD_RE.sub("", line.rstrip("\r"), count=1)
    key, sep, _rest = text.partition(":")
    if not sep or not TRAILER_KEY_TOKEN_RE.match(key.strip(" \t")):
        return None
    if not is_attribution(text):
        return None
    hits = signals(text)
    return (line.strip(), trailer_value(text), hits) if hits else None


_PHRASE_RE = re.compile(
    r"\b(?:%s)[ \t]+(?:%s)\b"
    % (
        "|".join(re.escape(w) for w in ATTRIBUTION_PHRASE_WORDS),
        "|".join(re.escape(p) for p in ATTRIBUTION_PHRASE_PREPOSITIONS),
    ),
    re.IGNORECASE | re.ASCII,
)

SENTENCE_WINDOW = 3

SENTENCE_OPENERS = "([{<\"'`" + chr(0x201C) + chr(0x2018)

_FILE_NAME_RE = re.compile(r"\.[A-Za-z]")


def _vendor_word(word):
    word = word.lstrip(SENTENCE_OPENERS)
    if "/" in word or "\\" in word or _FILE_NAME_RE.search(word):
        return None
    low = word.lower()
    for sig in (*AI_MEASURED, *AI_VENDORS):
        if not low.startswith(sig):
            continue
        after = low[len(sig) : len(sig) + 1]
        if sig[-1].isalpha() and after and "a" <= after <= "z":
            continue
        return sig
    return None


def sentence_finding(line):
    text = line.rstrip("\r")
    value = None
    hits = []
    for m in _PHRASE_RE.finditer(text):
        rest = text[m.end() :]
        words = [w for w in re.split(r"[ \t]+", rest) if w][:SENTENCE_WINDOW]
        for word in words:
            sig = _vendor_word(word)
            if sig is None:
                continue
            if value is None:
                value = rest.strip().lower()
            if sig not in hits:
                hits.append(sig)
    return (line.strip(), value, hits) if hits else None


def _finding_key(line):
    text = _LEAD_RE.sub("", line, count=1)
    return trailer_key(text), trailer_value(text)


def message_findings(trailers, message):
    found = list(trailer_findings(trailers))
    keys = [_finding_key(f[0]) for f in found]
    for raw in (message or "").split("\n"):
        hit = attribution_line(raw) or sentence_finding(raw)
        if hit is None:
            continue
        key, value = _finding_key(hit[0])
        if any(k == key and v.startswith(value) for k, v in keys):
            continue
        found.append(hit)
        keys.append((key, value))
    return found


LOG_ARGS = ("-z", "--format=%H%n%s%n%(trailers:unfold,only)%x00%B")
RECORD_SEPARATOR = "\x00"

INTERPRET_TRAILERS = ("interpret-trailers", "--parse", "--unfold", "--no-divider")


class RangeError(Exception):
    pass


def parse_log(payload):
    chunks = payload.split(RECORD_SEPARATOR)
    if chunks and not chunks[-1].strip():
        chunks.pop()
    if len(chunks) % 2:
        raise RangeError(
            "git log handed %d chunk(s), which do not pair as a header and a message per commit" % len(chunks)
        )
    commits = []
    for i in range(0, len(chunks), 2):
        header, message = chunks[i], chunks[i + 1]
        sha, sep, rest = header.lstrip("\n").partition("\n")
        if not sep or not sha.strip():
            raise RangeError("git log handed a commit header with no SHA line: %r" % header[:80])
        subject, _sep, trailers = rest.partition("\n")
        commits.append((sha.strip(), subject, [ln for ln in trailers.split("\n") if ln.strip()], message))
    return commits


def message_trailers(message):
    try:
        proc = subprocess.run(
            ["git", *INTERPRET_TRAILERS],
            input=(message or "").encode("utf-8"),
            capture_output=True,
            timeout=60,
        )
    except FileNotFoundError as exc:
        raise RangeError("git is not on PATH (%s)" % exc) from exc
    except subprocess.TimeoutExpired as exc:
        raise RangeError("git interpret-trailers timed out after 60s") from exc
    if proc.returncode != 0:
        raise RangeError(
            "git interpret-trailers exited %d: %s" % (proc.returncode, proc.stderr.decode("utf-8", "replace").strip())
        )
    text = proc.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    return [ln for ln in text.split("\n") if ln.strip()]


def ai_attribution_lines(message):
    return message_findings(message_trailers(message), message)


def _git(repo, *argv):
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *argv],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
    except FileNotFoundError as exc:
        raise RangeError("git is not on PATH (%s)" % exc) from exc
    except subprocess.TimeoutExpired as exc:
        raise RangeError("git timed out after 300s: git %s" % " ".join(argv)) from exc
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def _is_zero(sha):
    return bool(sha) and set(sha) == {"0"}


def _resolve(repo, sha, what):
    rc, out, _err = _git(repo, "rev-parse", "--verify", "--quiet", sha + "^{commit}")
    if rc != 0 or not out.strip():
        raise RangeError(
            "the %s SHA %s is not a commit in this clone -- a shallow checkout, a SHA from another "
            "repository, or a force push whose old tip is on no branch any more" % (what, sha)
        )
    return out.strip()


def _branch_of(ref):
    if ref.startswith("refs/heads/"):
        return ref[len("refs/heads/") :]
    if ref.startswith("refs/"):
        return None
    return ref or None


def range_revisions(repo, base, head, ref="", remote="origin", forced=False, default_branch=""):
    rc, _out, err = _git(repo, "rev-parse", "--git-dir")
    if rc != 0:
        raise RangeError("not a git repository: %s (%s)" % (os.path.abspath(str(repo)), err.strip()))
    if not head or _is_zero(head):
        raise RangeError("the head SHA is %r -- a range has to end at a commit" % head)
    head_full = _resolve(repo, head, "head")
    if not base:
        raise RangeError("no base SHA was given -- pass the push's before SHA or the pull request's base SHA")
    if _is_zero(base):
        return _branch_revisions(
            repo, head_full, ref, remote, default_branch, "the base SHA is all zeros, which names a new branch"
        )
    try:
        base_full = _resolve(repo, base, "base")
    except RangeError:
        if not forced:
            raise
        if default_branch and _branch_of(ref) == default_branch:
            raise RangeError(
                "a FORCED push of the default branch %s replaced %s with %s, and no clone holds the old tip, so "
                "what the push removed and what it brought cannot be told apart. This check reads the whole "
                "history of a default branch only on the push that creates it. Compare the old and the new tip "
                "by hand, and re-run this job once the old tip is fetched or the push is reverted"
                % (default_branch, base, head_full)
            ) from None
        return _branch_revisions(
            repo,
            head_full,
            ref,
            remote,
            default_branch,
            "the push was forced and its old tip %s is on no branch of this clone" % base,
        )
    return ["%s..%s" % (base_full, head_full)], "%s..%s" % (base_full, head_full)


def _branch_revisions(repo, head_full, ref, remote, default_branch, why):
    if not ref:
        raise RangeError(
            "%s, and no --ref says which branch was pushed -- without it a push of the default branch "
            "cannot be told from a new branch" % why
        )
    if not default_branch:
        raise RangeError(
            "%s, and no --default-branch names the remote's default branch, the one a new branch is read "
            "against -- the workflow passes github.event.repository.default_branch" % why
        )
    if _branch_of(ref) == default_branch:
        whole = "%s, read as the default branch %s being created (%s): every commit reachable from %s" % (
            ref,
            default_branch,
            why,
            head_full,
        )
        return [head_full], whole
    default_ref = "refs/remotes/%s/%s" % (remote, default_branch)
    rc, out, _err = _git(repo, "rev-parse", "--verify", "--quiet", default_ref + "^{commit}")
    if rc != 0 or not out.strip():
        raise RangeError(
            "%s, and %s, the default branch a new branch is read against, is not in this clone -- check out "
            "with fetch-depth 0" % (why, default_ref)
        )
    desc = "%s, read as a new branch (%s): commits reachable from %s and not from %s" % (
        ref,
        why,
        head_full,
        default_ref,
    )
    return [head_full, "--not", default_ref], desc


def read_range(repo, base, head, ref="", remote="origin", forced=False, default_branch=""):
    revisions, desc = range_revisions(repo, base, head, ref, remote, forced, default_branch)
    rc, payload, err = _git(repo, "log", *LOG_ARGS, *revisions)
    if rc != 0:
        raise RangeError("git log failed over %s: %s" % (desc, err.strip()))
    return parse_log(payload), desc


def _author(repo, sha):
    rc, out, _err = _git(repo, "log", "-1", "--format=%an <%ae>", sha)
    return out.strip() if rc == 0 and out.strip() else "(author unreadable)"


def _ascii(text):
    return str(text).encode("ascii", "backslashreplace").decode("ascii")


def _parser():
    parser = argparse.ArgumentParser(
        prog="commit_trailer_check.py",
        description=(
            "Fail when any commit in a range carries an AI co-author trailer, as git itself reads "
            "the commit's trailers. Exit 0 = none, 1 = at least one, 2 = the range could not be read."
        ),
    )
    parser.add_argument("--repo", default=".", help="the clone to read (default: the current directory)")
    parser.add_argument(
        "--base", required=True, help="the push's before SHA, or the pull request's base SHA; all zeros = new branch"
    )
    parser.add_argument("--head", required=True, help="the push's after SHA, or the pull request's head SHA")
    parser.add_argument(
        "--ref", default="", help="the pushed ref (refs/heads/<branch>); required when --base is all zeros"
    )
    parser.add_argument(
        "--forced",
        default="",
        help="the push's forced flag as GitHub renders it, true or false; with true, a --base no clone "
        "holds is read as a new branch instead of failing, unless the push was of --default-branch",
    )
    parser.add_argument(
        "--default-branch",
        default="",
        help="the remote's default branch, github.event.repository.default_branch; a new branch reads its "
        "head minus <remote>/<default-branch>. Required when --base is all zeros or a forced --base is unknown",
    )
    parser.add_argument(
        "--remote", default="origin", help="the remote whose default branch a new branch is read against"
    )
    return parser


def run(argv=None):
    args = _parser().parse_args(argv)
    repo = args.repo
    out = ["commit-trailer-check: %s" % _ascii(os.path.abspath(repo))]
    try:
        forced = args.forced.strip().lower() == "true"
        commits, desc = read_range(
            repo,
            args.base.strip(),
            args.head.strip(),
            args.ref.strip(),
            args.remote,
            forced,
            args.default_branch.strip(),
        )
        findings = []
        for sha, _subject, trailers, message in commits:
            hits = message_findings(trailers, message)
            if hits:
                findings.append((sha, _author(repo, sha), hits))
    except RangeError as exc:
        out.append("UNREADABLE -- %s" % _ascii(exc))
        out.append("  No commit message was judged, so this is exit 2 and not a pass.")
        print("\n".join(out))
        return 2
    except Exception as exc:
        out.append("UNREADABLE -- unexpected %s: %s" % (type(exc).__name__, _ascii(exc)))
        out.append("  No commit message was judged, so this is exit 2 and not a pass.")
        print("\n".join(out))
        return 2

    out.append("range: %s" % _ascii(desc))
    out.append("%d commit(s) in range" % len(commits))
    if findings:
        for sha, author, hits in findings:
            out.append("AI TRAILER  %s  %s" % (sha, _ascii(author)))
            for line, _value, sig in hits:
                out.append("    %s    [signal: %s]" % (_ascii(line.strip()), ",".join(sig)))
        out.append("FAIL -- %d of %d commit(s) in range carry an AI co-author trailer." % (len(findings), len(commits)))
        out.append("  This repository accepts no trailer that names an AI tool as an author. Reword each")
        out.append("  message above before the branch is merged. A commit already on a shared branch is")
        out.append("  history, and rewriting it is the repository owner's decision, not this check's.")
        print("\n".join(out))
        return 1
    if not commits:
        out.append("PASS (nothing asserted) -- 0 commit(s) in range, so no commit message was judged.")
    else:
        out.append("PASS -- none of the %d commit(s) in range carries an AI co-author trailer." % len(commits))
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(run())
